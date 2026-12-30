"""Zero-dependency ISO/IEC 18004 QR Code (Byte mode, ECC-M, Versions 1-4) & Label PDF generator.

Encodes strictly normalized asset codes (never URLs, secrets, or tokens).
Produces crisp vector SVG QR codes and printable A4 PDF 1.4 label sheets using stdlib only.
"""

from __future__ import annotations

import re
from typing import Any
from xml.sax.saxutils import escape as xml_escape

# Safe normalized asset code pattern: letters, digits, hyphen, underscore, dot, slash (no whitespace/schemes)
_ASSET_CODE_RE = re.compile(r"^[A-Z0-9][A-Z0-9._-]{0,61}$")

# ECC Level M parameters for QR Versions 1..4
# (size, data_codewords, ec_codewords_per_block, alignment_centers)
_VERSION_SPECS: dict[int, tuple[int, int, int, tuple[int, ...]]] = {
    1: (21, 16, 10, ()),
    2: (25, 28, 16, (6, 18)),
    3: (29, 44, 26, (6, 22)),
    4: (33, 64, 18, (6, 26)),  # 2 blocks of (32 data, 18 ec)
}

# Format info bits (ECC=M (00), masks 0..7), precomputed with BCH(15,5) and XOR mask 0x5412
_FORMAT_INFO_M: dict[int, int] = {
    0: 0x5412,
    1: 0x5125,
    2: 0x5E7C,
    3: 0x5B4B,
    4: 0x45F9,
    5: 0x40CE,
    6: 0x4F97,
    7: 0x4AA0,
}


def normalize_asset_code_for_qr(asset_code: str) -> str:
    """Validate and normalize an asset code so only safe opaque codes are encoded."""
    if not isinstance(asset_code, str):
        raise ValueError("Asset code must be a string.")
    normalized = asset_code.strip().upper()
    if not normalized:
        raise ValueError("Asset code cannot be empty.")
    if "://" in normalized or "@" in normalized or "\n" in normalized or "\r" in normalized:
        raise ValueError("Asset code contains forbidden characters.")
    if not _ASSET_CODE_RE.match(normalized):
        raise ValueError(f"Asset code '{normalized}' is not valid for QR encoding.")
    return normalized


# --- GF(256) Reed-Solomon helpers (primitive polynomial 0x11d) ---
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator(degree: int) -> list[int]:
    poly = [1]
    for i in range(degree):
        new_poly = [0] * (len(poly) + 1)
        root = _GF_EXP[i]
        for j, coef in enumerate(poly):
            new_poly[j] ^= coef
            new_poly[j + 1] ^= _gf_mul(coef, root)
        poly = new_poly
    return poly


def _rs_remainder(data: list[int], ec_len: int) -> list[int]:
    gen = _rs_generator(ec_len)
    rem = list(data) + [0] * ec_len
    for i in range(len(data)):
        factor = rem[i]
        if factor != 0:
            for j in range(1, len(gen)):
                rem[i + j] ^= _gf_mul(gen[j], factor)
    return rem[len(data) :]


def _choose_version(byte_len: int) -> int:
    for ver in (1, 2, 3, 4):
        _, data_cw, _, _ = _VERSION_SPECS[ver]
        # 4 bits mode + 8 bits length + payload + up to 4 bits terminator
        max_bytes = data_cw - 2
        if byte_len <= max_bytes:
            return ver
    raise ValueError("Payload too long for QR Versions 1-4 (ECC-M).")


def _encode_codewords(payload: bytes, version: int) -> list[int]:
    _, data_cw, ec_cw, _ = _VERSION_SPECS[version]
    bits: list[int] = []

    def push(val: int, count: int) -> None:
        for i in range(count - 1, -1, -1):
            bits.append((val >> i) & 1)

    push(0b0100, 4)  # Byte mode
    push(len(payload), 8)
    for b in payload:
        push(b, 8)
    total_data_bits = data_cw * 8
    push(0, min(4, total_data_bits - len(bits)))
    while len(bits) % 8 != 0:
        bits.append(0)
    data: list[int] = []
    for i in range(0, len(bits), 8):
        byte = 0
        for b in bits[i : i + 8]:
            byte = (byte << 1) | b
        data.append(byte)
    pad = (0xEC, 0x11)
    p_idx = 0
    while len(data) < data_cw:
        data.append(pad[p_idx % 2])
        p_idx += 1

    if version == 4:
        # 2 interleaved blocks of 32 data + 18 ec codewords
        b1, b2 = data[:32], data[32:64]
        e1, e2 = _rs_remainder(b1, ec_cw), _rs_remainder(b2, ec_cw)
        out: list[int] = []
        for i in range(32):
            out.append(b1[i])
            out.append(b2[i])
        for i in range(ec_cw):
            out.append(e1[i])
            out.append(e2[i])
        return out
    return data + _rs_remainder(data, ec_cw)


def _draw_finder(grid: list[list[int | None]], reserved: list[list[bool]], top: int, left: int) -> None:
    size = len(grid)
    for dr in range(-1, 8):
        for dc in range(-1, 8):
            r, c = top + dr, left + dc
            if not (0 <= r < size and 0 <= c < size):
                continue
            if 0 <= dr <= 6 and 0 <= dc <= 6:
                is_dark = (
                    dr in (0, 6)
                    or dc in (0, 6)
                    or (2 <= dr <= 4 and 2 <= dc <= 4)
                )
                grid[r][c] = 1 if is_dark else 0
            else:
                grid[r][c] = 0
            reserved[r][c] = True


def _draw_alignment(grid: list[list[int | None]], reserved: list[list[bool]], center_r: int, center_c: int) -> None:
    for dr in range(-2, 3):
        for dc in range(-2, 3):
            r, c = center_r + dr, center_c + dc
            if reserved[r][c]:
                continue
            is_dark = max(abs(dr), abs(dc)) in (0, 2)
            grid[r][c] = 1 if is_dark else 0
            reserved[r][c] = True


def _mask_bit(mask: int, r: int, c: int) -> bool:
    if mask == 0:
        return (r + c) % 2 == 0
    if mask == 1:
        return r % 2 == 0
    if mask == 2:
        return c % 3 == 0
    if mask == 3:
        return (r + c) % 3 == 0
    if mask == 4:
        return (r // 2 + c // 3) % 2 == 0
    if mask == 5:
        return (r * c) % 2 + (r * c) % 3 == 0
    if mask == 6:
        return ((r * c) % 2 + (r * c) % 3) % 2 == 0
    return ((r + c) % 2 + (r * c) % 3) % 2 == 0


def _place_format_info(grid: list[list[int | None]], size: int, mask: int) -> None:
    bits = _FORMAT_INFO_M[mask]
    # Top-left horizontal & vertical
    coords_a = [
        (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
        (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
    ]
    coords_b = [
        (size - 1, 8), (size - 2, 8), (size - 3, 8), (size - 4, 8),
        (size - 5, 8), (size - 6, 8), (size - 7, 8),
        (8, size - 8), (8, size - 7), (8, size - 6), (8, size - 5),
        (8, size - 4), (8, size - 3), (8, size - 2), (8, size - 1),
    ]
    for idx in range(15):
        val = (bits >> (14 - idx)) & 1
        ra, ca = coords_a[idx]
        rb, cb = coords_b[idx]
        grid[ra][ca] = val
        grid[rb][cb] = val


def _penalty(grid: list[list[int]]) -> int:
    size = len(grid)
    score = 0
    # Rule 1: runs of same color
    for r in range(size):
        run = 1
        for c in range(1, size):
            if grid[r][c] == grid[r][c - 1]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    for c in range(size):
        run = 1
        for r in range(1, size):
            if grid[r][c] == grid[r - 1][c]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    # Rule 2: 2x2 blocks
    for r in range(size - 1):
        for c in range(size - 1):
            v = grid[r][c]
            if grid[r][c + 1] == v and grid[r + 1][c] == v and grid[r + 1][c + 1] == v:
                score += 3
    return score


def build_qr_matrix(asset_code: str) -> list[list[int]]:
    """Build a binary QR matrix (1=dark, 0=light) for the normalized asset_code only."""
    normalized = normalize_asset_code_for_qr(asset_code)
    payload = normalized.encode("ascii")
    version = _choose_version(len(payload))
    size, _, _, align = _VERSION_SPECS[version]
    codewords = _encode_codewords(payload, version)
    stream: list[int] = []
    for cw in codewords:
        for i in range(7, -1, -1):
            stream.append((cw >> i) & 1)

    base: list[list[int | None]] = [[None] * size for _ in range(size)]
    reserved: list[list[bool]] = [[False] * size for _ in range(size)]

    _draw_finder(base, reserved, 0, 0)
    _draw_finder(base, reserved, 0, size - 7)
    _draw_finder(base, reserved, size - 7, 0)

    for i in range(8, size - 8):
        val = 1 if i % 2 == 0 else 0
        base[6][i] = val
        base[i][6] = val
        reserved[6][i] = True
        reserved[i][6] = True

    if align:
        for ar in align:
            for ac in align:
                if not reserved[ar][ac]:
                    _draw_alignment(base, reserved, ar, ac)

    # Dark module
    base[4 * version + 9][8] = 1
    reserved[4 * version + 9][8] = True

    # Reserve format info areas
    for i in range(9):
        if i != 6:
            reserved[8][i] = True
            reserved[i][8] = True
    for i in range(size - 8, size):
        reserved[8][i] = True
    for i in range(size - 7, size):
        reserved[i][8] = True

    # Zigzag data placement
    bit_idx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not reserved[r][c]:
                    bit = stream[bit_idx] if bit_idx < len(stream) else 0
                    base[r][c] = bit
                    bit_idx += 1
        col -= 2
        upward = not upward

    best_grid: list[list[int]] | None = None
    best_score = 10**9
    for mask in range(8):
        candidate: list[list[int | None]] = [list(row) for row in base]
        for r in range(size):
            for c in range(size):
                if not reserved[r][c] and candidate[r][c] is not None and _mask_bit(mask, r, c):
                    candidate[r][c] ^= 1
        _place_format_info(candidate, size, mask)
        final = [[int(v or 0) for v in row] for row in candidate]
        sc = _penalty(final)
        if sc < best_score:
            best_score = sc
            best_grid = final
    assert best_grid is not None
    return best_grid


def render_qr_svg(asset_code: str, *, module_px: int = 8, quiet: int = 4) -> str:
    """Render crisp SVG QR code containing strictly the normalized asset code."""
    normalized = normalize_asset_code_for_qr(asset_code)
    matrix = build_qr_matrix(normalized)
    size = len(matrix)
    dim = (size + quiet * 2) * module_px
    rects: list[str] = []
    for r, row in enumerate(matrix):
        for c, val in enumerate(row):
            if val:
                x = (c + quiet) * module_px
                y = (r + quiet) * module_px
                rects.append(f'<rect x="{x}" y="{y}" width="{module_px}" height="{module_px}"/>')
    label = xml_escape(normalized)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{dim}" height="{dim}" '
        f'viewBox="0 0 {dim} {dim}" role="img" aria-label="QR code for asset {label}">'
        f'<rect width="{dim}" height="{dim}" fill="#ffffff"/>'
        f'<g fill="#111827">{"".join(rects)}</g>'
        "</svg>"
    )


def _pdf_escape(text: str) -> str:
    cleaned = "".join(ch if 32 <= ord(ch) <= 126 else "?" for ch in text)
    return cleaned.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def render_qr_labels_pdf(assets: list[dict[str, Any]], *, company_name: str = "Inqilab Inventory") -> bytes:
    """Render printable A4 PDF 1.4 label sheet (2 columns x 5 rows per page) with QR, code & name."""
    if not assets:
        raise ValueError("At least one asset is required to generate QR labels.")

    page_w, page_h = 595, 842  # A4 portrait (pt)
    cols, rows_per_page = 2, 5
    margin_x, margin_y = 32, 36
    gap_x, gap_y = 18, 14
    card_w = (page_w - margin_x * 2 - gap_x * (cols - 1)) / cols
    card_h = (page_h - margin_y * 2 - gap_y * (rows_per_page - 1)) / rows_per_page
    per_page = cols * rows_per_page

    page_streams: list[bytes] = []
    for p_start in range(0, len(assets), per_page):
        chunk = assets[p_start : p_start + per_page]
        cmds: list[str] = []
        cmds.append("0.5 w")
        for idx, item in enumerate(chunk):
            r_idx, c_idx = divmod(idx, cols)
            x0 = margin_x + c_idx * (card_w + gap_x)
            y_top = page_h - margin_y - r_idx * (card_h + gap_y)
            y0 = y_top - card_h

            # Card border
            cmds.append("0.75 0.78 0.82 RG")
            cmds.append(f"{x0:.2f} {y0:.2f} {card_w:.2f} {card_h:.2f} re S")

            code = normalize_asset_code_for_qr(str(item["asset_code"]))
            name = str(item.get("name") or "")[:44]
            matrix = build_qr_matrix(code)
            m_size = len(matrix)
            quiet = 2
            qr_box = min(card_h - 24, 96)
            mod = qr_box / (m_size + quiet * 2)
            qr_x = x0 + 12
            qr_y_top = y_top - 12

            cmds.append("0.07 0.09 0.15 rg")
            for mr, mrow in enumerate(matrix):
                for mc, mval in enumerate(mrow):
                    if mval:
                        rx = qr_x + (mc + quiet) * mod
                        ry = qr_y_top - (mr + quiet + 1) * mod
                        cmds.append(f"{rx:.2f} {ry:.2f} {mod:.2f} {mod:.2f} re f")

            tx = qr_x + qr_box + 12
            cmds.append(f"BT /F1 7 Tf 0.42 0.45 0.50 rg {tx:.2f} {y_top - 28:.2f} Td ({_pdf_escape(company_name[:30])}) Tj ET")
            cmds.append(f"BT /F2 11 Tf 0.73 0.11 0.11 rg {tx:.2f} {y_top - 48:.2f} Td ({_pdf_escape(code)}) Tj ET")
            # Wrap asset name across 2 lines if long
            line1 = name[:22]
            line2 = name[22:44]
            cmds.append(f"BT /F1 9 Tf 0.07 0.09 0.15 rg {tx:.2f} {y_top - 68:.2f} Td ({_pdf_escape(line1)}) Tj ET")
            if line2:
                cmds.append(f"BT /F1 9 Tf 0.07 0.09 0.15 rg {tx:.2f} {y_top - 81:.2f} Td ({_pdf_escape(line2)}) Tj ET")
            cmds.append(f"BT /F1 7 Tf 0.42 0.45 0.50 rg {tx:.2f} {y0 + 16:.2f} Td (Scan code: {_pdf_escape(code)}) Tj ET")

        page_streams.append("\n".join(cmds).encode("latin-1"))

    # Assemble PDF objects
    objs: list[bytes] = []

    def add_obj(body: bytes) -> int:
        objs.append(body)
        return len(objs)

    catalog_id = add_obj(b"")  # placeholder 1
    pages_id = add_obj(b"")    # placeholder 2
    f1_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    f2_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

    page_ids: list[int] = []
    for stream in page_streams:
        content_id = add_obj(
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream"
        )
        page_id = add_obj(
            (
                f"<< /Type /Page /Parent {pages_id} 0 R "
                f"/MediaBox [0 0 {page_w} {page_h}] "
                f"/Resources << /Font << /F1 {f1_id} 0 R /F2 {f2_id} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode("ascii")
        )
        page_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objs[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("ascii")
    objs[pages_id - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = [0]
    for i, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out.extend(f"{i} 0 obj\n".encode("ascii"))
        out.extend(body)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        (
            f"trailer\n<< /Size {len(objs) + 1} /Root {catalog_id} 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(out)
