"""M2-1.5 Physical Asset Reporting & Export Engine (CSV / XLSX).

Keeps reporting queries, aggregation, and export serialization strictly separate
from Tryton write/workflow logic. Uses python-sql for PostgreSQL/SQLite
compatibility and avoids N+1 query patterns.
"""

from __future__ import annotations

import csv
from datetime import date, datetime, timezone
from decimal import Decimal
import io
from typing import Any
from xml.sax.saxutils import escape as xml_escape
import zipfile

from sql import Literal, Null, Table
from sql.aggregate import Count, Sum
from sql.conditionals import Case
from sql.operators import ILike

MAX_PAGE_LIMIT = 200
MAX_EXPORT_ROWS = 5000
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_cell_value(value: Any) -> str:
    """Neutralize spreadsheet formula injection and normalize cell text."""
    if value is None:
        return ""
    text = str(value)
    if text and (text[0] in _FORMULA_PREFIXES or text.lstrip()[:1] in _FORMULA_PREFIXES):
        return f"'{text}"
    return text


def _iso(val: Any) -> str | None:
    if val is None:
        return None
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    return str(val)


def _dec_str(val: Any) -> str:
    if val is None:
        return "0.00"
    if isinstance(val, Decimal):
        return f"{val:.2f}"
    return f"{Decimal(str(val)):.2f}"


def _col_letter(idx: int) -> str:
    """1-based column index to Excel column letter (A, B, ..., Z, AA, ...)."""
    result = []
    n = idx
    while n > 0:
        n, rem = divmod(n - 1, 26)
        result.append(chr(65 + rem))
    return "".join(reversed(result))


def render_csv(columns: list[str], rows: list[dict[str, Any]]) -> bytes:
    """Render report rows to UTF-8 CSV bytes with formula-injection protection."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([sanitize_cell_value(col) for col in columns])
    for row in rows:
        writer.writerow([sanitize_cell_value(row.get(col)) for col in columns])
    return buf.getvalue().encode("utf-8")


def render_xlsx(sheet_title: str, columns: list[str], rows: list[dict[str, Any]]) -> bytes:
    """Render report rows to a standards-compliant OOXML .xlsx package (stdlib only)."""
    safe_title = xml_escape((sheet_title or "Report")[:31])
    sheet_rows: list[str] = []

    def _row_xml(row_idx: int, values: list[Any]) -> str:
        cells: list[str] = []
        for col_idx, raw in enumerate(values, start=1):
            ref = f"{_col_letter(col_idx)}{row_idx}"
            if isinstance(raw, (int, float, Decimal)) and not isinstance(raw, bool):
                cells.append(f'<c r="{ref}" t="n"><v>{raw}</v></c>')
            else:
                safe_text = xml_escape(sanitize_cell_value(raw))
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{safe_text}</t></is></c>')
        return f'<row r="{row_idx}">{"".join(cells)}</row>'

    sheet_rows.append(_row_xml(1, columns))
    for r_idx, row in enumerate(rows, start=2):
        sheet_rows.append(_row_xml(r_idx, [row.get(col) for col in columns]))

    worksheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(sheet_rows)}</sheetData>'
        "</worksheet>"
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{safe_title}" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>"
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )

    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        zf.writestr("xl/worksheets/sheet1.xml", worksheet_xml)
    return out.getvalue()


def _exec(cursor: Any, query: Any) -> list[tuple[Any, ...]]:
    sql_str, params = tuple(query)
    cursor.execute(sql_str, params)
    return cursor.fetchall()


def _exec_one(cursor: Any, query: Any) -> tuple[Any, ...]:
    sql_str, params = tuple(query)
    cursor.execute(sql_str, params)
    return cursor.fetchone() or ()


def _clamp_pagination(offset: int, limit: int) -> tuple[int, int]:
    return max(0, offset), max(1, min(limit, MAX_PAGE_LIMIT))


def report_asset_register(
    cursor: Any,
    company_id: int,
    *,
    category_id: int | None = None,
    status: str | None = None,
    location_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    offset: int = 0,
    limit: int = 50,
) -> dict[str, Any]:
    safe_offset, safe_limit = _clamp_pagination(offset, limit)
    a = Table("inqilab_asset")
    c = Table("inqilab_asset_category")
    loc = Table("stock_location")
    prod = Table("product_product")
    tmpl = Table("product_template")

    where = a.company == company_id
    if category_id is not None:
        where &= a.category == category_id
    if status is not None:
        where &= a.status == status
    if location_id is not None:
        where &= a.location == location_id
    if date_from is not None:
        where &= a.purchase_date >= date_from
    if date_to is not None:
        where &= a.purchase_date <= date_to

    total = int(_exec_one(cursor, a.select(Count(a.id), where=where))[0] or 0)
    status_rows = _exec(cursor, a.select(a.status, Count(a.id), where=where, group_by=a.status))
    by_status = {str(st): int(cnt) for st, cnt in status_rows}

    joined = (
        a.join(c, condition=a.category == c.id)
        .join(loc, condition=a.location == loc.id)
        .join(prod, type_="LEFT", condition=a.product == prod.id)
        .join(tmpl, type_="LEFT", condition=prod.template == tmpl.id)
    )
    rows = _exec(
        cursor,
        joined.select(
            a.id,
            a.asset_code,
            a.name,
            c.id,
            c.code,
            c.name,
            tmpl.name,
            a.serial_number,
            a.brand,
            a.model_name,
            loc.id,
            loc.name,
            loc.type,
            a.purchase_reference,
            a.purchase_date,
            a.status,
            where=where,
            order_by=(a.asset_code.asc, a.id.asc),
            limit=safe_limit,
            offset=safe_offset,
        ),
    )
    items = [
        {
            "id": r[0],
            "asset_code": r[1],
            "name": r[2],
            "category_id": r[3],
            "category_code": r[4],
            "category_name": r[5],
            "product_name": r[6],
            "serial_number": r[7],
            "brand": r[8],
            "model_name": r[9],
            "location_id": r[10],
            "location_name": r[11],
            "location_type": r[12],
            "purchase_reference": r[13],
            "purchase_date": _iso(r[14]),
            "status": r[15],
        }
        for r in rows
    ]
    columns = [
        "id",
        "asset_code",
        "name",
        "category_code",
        "category_name",
        "product_name",
        "serial_number",
        "brand",
        "model_name",
        "location_name",
        "location_type",
        "purchase_reference",
        "purchase_date",
        "status",
    ]
    return {
        "report": "register",
        "total": total,
        "offset": safe_offset,
        "limit": safe_limit,
        "summary": {"total_assets": total, "by_status": by_status},
        "columns": columns,
        "items": items,
    }


def report_category_summary(
    cursor: Any,
    company_id: int,
    *,
    category_id: int | None = None,
    status: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    offset: int = 0,
    limit: int = 50,
) -> dict[str, Any]:
    safe_offset, safe_limit = _clamp_pagination(offset, limit)
    c = Table("inqilab_asset_category")
    a = Table("inqilab_asset")

    cat_where = c.company == company_id
    if category_id is not None:
        cat_where &= c.id == category_id

    join_cond = (a.category == c.id) & (a.company == company_id)
    if status is not None:
        join_cond &= a.status == status
    if date_from is not None:
        join_cond &= a.purchase_date >= date_from
    if date_to is not None:
        join_cond &= a.purchase_date <= date_to

    total = int(_exec_one(cursor, c.select(Count(c.id), where=cat_where))[0] or 0)
    joined = c.join(a, type_="LEFT", condition=join_cond)

    rows = _exec(
        cursor,
        joined.select(
            c.id,
            c.code,
            c.name,
            c.active,
            Count(a.id),
            Sum(Case((a.status == "registered", 1), else_=0)),
            Sum(Case((a.status == "active", 1), else_=0)),
            Sum(Case((a.status == "retired", 1), else_=0)),
            Sum(Case((a.status == "disposed", 1), else_=0)),
            where=cat_where,
            group_by=(c.id, c.code, c.name, c.active),
            order_by=(c.code.asc, c.id.asc),
            limit=safe_limit,
            offset=safe_offset,
        ),
    )
    items = [
        {
            "category_id": r[0],
            "category_code": r[1],
            "category_name": r[2],
            "active": bool(r[3]),
            "total_assets": int(r[4] or 0),
            "registered_count": int(r[5] or 0),
            "active_count": int(r[6] or 0),
            "retired_count": int(r[7] or 0),
            "disposed_count": int(r[8] or 0),
        }
        for r in rows
    ]
    total_assets = sum(i["total_assets"] for i in items)
    columns = [
        "category_id",
        "category_code",
        "category_name",
        "active",
        "total_assets",
        "registered_count",
        "active_count",
        "retired_count",
        "disposed_count",
    ]
    return {
        "report": "category-summary",
        "total": total,
        "offset": safe_offset,
        "limit": safe_limit,
        "summary": {"total_categories": total, "total_assets": total_assets},
        "columns": columns,
        "items": items,
    }


def report_assignments(
    cursor: Any,
    company_id: int,
    *,
    asset_id: int | None = None,
    category_id: int | None = None,
    employee_id: int | None = None,
    status: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    offset: int = 0,
    limit: int = 50,
) -> dict[str, Any]:
    safe_offset, safe_limit = _clamp_pagination(offset, limit)
    asgn = Table("inqilab_asset_assignment")
    a = Table("inqilab_asset")
    emp = Table("company_employee")
    p = Table("party_party")
    loc = Table("stock_location")

    where = asgn.company == company_id
    if asset_id is not None:
        where &= asgn.asset == asset_id
    if category_id is not None:
        where &= a.category == category_id
    if employee_id is not None:
        where &= asgn.employee == employee_id
    if status is not None:
        where &= asgn.state == status
    if date_from is not None:
        where &= asgn.effective_date >= date_from
    if date_to is not None:
        where &= asgn.effective_date <= date_to

    joined = (
        asgn.join(a, condition=asgn.asset == a.id)
        .join(emp, condition=asgn.employee == emp.id)
        .join(p, condition=emp.party == p.id)
        .join(loc, condition=asgn.location == loc.id)
    )
    total = int(_exec_one(cursor, joined.select(Count(asgn.id), where=where))[0] or 0)
    active_count = int(
        _exec_one(
            cursor,
            joined.select(Count(asgn.id), where=where & (asgn.state == "active")),
        )[0]
        or 0
    )

    rows = _exec(
        cursor,
        joined.select(
            asgn.id,
            a.id,
            a.asset_code,
            a.name,
            a.category,
            emp.id,
            p.name,
            loc.id,
            loc.name,
            asgn.effective_date,
            asgn.return_date,
            asgn.state,
            asgn.requested_by_subject,
            asgn.approved_by_subject,
            where=where,
            order_by=(asgn.effective_date.desc, asgn.id.desc),
            limit=safe_limit,
            offset=safe_offset,
        ),
    )
    items = [
        {
            "id": r[0],
            "asset_id": r[1],
            "asset_code": r[2],
            "asset_name": r[3],
            "category_id": r[4],
            "employee_id": r[5],
            "employee_name": r[6],
            "location_id": r[7],
            "location_name": r[8],
            "effective_date": _iso(r[9]),
            "return_date": _iso(r[10]),
            "state": r[11],
            "requested_by": r[12],
            "approved_by": r[13],
        }
        for r in rows
    ]
    columns = [
        "id",
        "asset_code",
        "asset_name",
        "employee_name",
        "location_name",
        "effective_date",
        "return_date",
        "state",
        "requested_by",
        "approved_by",
    ]
    return {
        "report": "assignments",
        "total": total,
        "offset": safe_offset,
        "limit": safe_limit,
        "summary": {"total_assignments": total, "active_assignments": active_count},
        "columns": columns,
        "items": items,
    }


def report_transfers(
    cursor: Any,
    company_id: int,
    *,
    asset_id: int | None = None,
    category_id: int | None = None,
    employee_id: int | None = None,
    status: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    offset: int = 0,
    limit: int = 50,
) -> dict[str, Any]:
    safe_offset, safe_limit = _clamp_pagination(offset, limit)
    tr = Table("inqilab_asset_transfer")
    a = Table("inqilab_asset")
    floc = Table("stock_location")
    tloc = Table("stock_location")
    femp = Table("company_employee")
    fp = Table("party_party")
    temp = Table("company_employee")
    tp = Table("party_party")

    where = tr.company == company_id
    if asset_id is not None:
        where &= tr.asset == asset_id
    if category_id is not None:
        where &= a.category == category_id
    if employee_id is not None:
        where &= (tr.from_employee == employee_id) | (tr.to_employee == employee_id)
    if status is not None:
        where &= tr.state == status
    if date_from is not None:
        where &= tr.effective_date >= date_from
    if date_to is not None:
        where &= tr.effective_date <= date_to

    joined = (
        tr.join(a, condition=tr.asset == a.id)
        .join(floc, condition=tr.from_location == floc.id)
        .join(tloc, type_="LEFT", condition=tr.to_location == tloc.id)
        .join(femp, type_="LEFT", condition=tr.from_employee == femp.id)
        .join(fp, type_="LEFT", condition=femp.party == fp.id)
        .join(temp, type_="LEFT", condition=tr.to_employee == temp.id)
        .join(tp, type_="LEFT", condition=temp.party == tp.id)
    )
    total = int(_exec_one(cursor, joined.select(Count(tr.id), where=where))[0] or 0)
    completed = int(
        _exec_one(
            cursor,
            joined.select(Count(tr.id), where=where & (tr.state == "completed")),
        )[0]
        or 0
    )

    rows = _exec(
        cursor,
        joined.select(
            tr.id,
            a.id,
            a.asset_code,
            a.name,
            tr.transfer_type,
            fp.name,
            tp.name,
            floc.name,
            tloc.name,
            tr.effective_date,
            tr.state,
            tr.reason,
            tr.requested_by_subject,
            tr.approved_by_subject,
            where=where,
            order_by=(tr.effective_date.desc, tr.id.desc),
            limit=safe_limit,
            offset=safe_offset,
        ),
    )
    items = [
        {
            "id": r[0],
            "asset_id": r[1],
            "asset_code": r[2],
            "asset_name": r[3],
            "transfer_type": r[4],
            "from_employee_name": r[5],
            "to_employee_name": r[6],
            "from_location_name": r[7],
            "to_location_name": r[8],
            "effective_date": _iso(r[9]),
            "state": r[10],
            "reason": r[11],
            "requested_by": r[12],
            "approved_by": r[13],
        }
        for r in rows
    ]
    columns = [
        "id",
        "asset_code",
        "asset_name",
        "transfer_type",
        "from_employee_name",
        "to_employee_name",
        "from_location_name",
        "to_location_name",
        "effective_date",
        "state",
        "reason",
        "requested_by",
        "approved_by",
    ]
    return {
        "report": "transfers",
        "total": total,
        "offset": safe_offset,
        "limit": safe_limit,
        "summary": {"total_transfers": total, "completed_transfers": completed},
        "columns": columns,
        "items": items,
    }


def report_maintenance_history(
    cursor: Any,
    company_id: int,
    *,
    asset_id: int | None = None,
    category_id: int | None = None,
    status: str | None = None,
    service_provider_id: int | None = None,
    technician_employee_id: int | None = None,
    technician_name: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    offset: int = 0,
    limit: int = 50,
) -> dict[str, Any]:
    safe_offset, safe_limit = _clamp_pagination(offset, limit)
    m = Table("inqilab_asset_maintenance")
    a = Table("inqilab_asset")
    loc = Table("stock_location")
    sp = Table("party_party")
    te = Table("company_employee")
    tp = Table("party_party")
    cur = Table("currency_currency")

    where = m.company == company_id
    if asset_id is not None:
        where &= m.asset == asset_id
    if category_id is not None:
        where &= a.category == category_id
    if status is not None:
        where &= m.state == status
    if service_provider_id is not None:
        where &= m.service_provider == service_provider_id
    if technician_employee_id is not None:
        where &= m.technician_employee == technician_employee_id
    if technician_name is not None and technician_name.strip():
        where &= ILike(m.technician_name, f"%{technician_name.strip()}%")
    if date_from is not None:
        where &= m.start_date >= date_from
    if date_to is not None:
        where &= m.start_date <= date_to

    joined = (
        m.join(a, condition=m.asset == a.id)
        .join(loc, condition=m.location == loc.id)
        .join(sp, type_="LEFT", condition=m.service_provider == sp.id)
        .join(te, type_="LEFT", condition=m.technician_employee == te.id)
        .join(tp, type_="LEFT", condition=te.party == tp.id)
        .join(cur, type_="LEFT", condition=m.currency == cur.id)
    )
    total = int(_exec_one(cursor, joined.select(Count(m.id), where=where))[0] or 0)
    completed = int(
        _exec_one(cursor, joined.select(Count(m.id), where=where & (m.state == "completed")))[0]
        or 0
    )
    in_progress = int(
        _exec_one(cursor, joined.select(Count(m.id), where=where & (m.state == "in_progress")))[0]
        or 0
    )

    rows = _exec(
        cursor,
        joined.select(
            m.id,
            a.id,
            a.asset_code,
            a.name,
            m.maintenance_type,
            m.title,
            sp.id,
            sp.name,
            te.id,
            tp.name,
            m.technician_name,
            loc.name,
            m.start_date,
            m.expected_completion_date,
            m.actual_completion_date,
            m.operational_cost,
            cur.code,
            m.state,
            where=where,
            order_by=(m.start_date.desc, m.id.desc),
            limit=safe_limit,
            offset=safe_offset,
        ),
    )
    items = [
        {
            "id": r[0],
            "asset_id": r[1],
            "asset_code": r[2],
            "asset_name": r[3],
            "maintenance_type": r[4],
            "title": r[5],
            "service_provider_id": r[6],
            "service_provider_name": r[7],
            "technician_employee_id": r[8],
            "technician_display": r[9] or r[10],
            "location_name": r[11],
            "start_date": _iso(r[12]),
            "expected_completion_date": _iso(r[13]),
            "actual_completion_date": _iso(r[14]),
            "operational_cost": str(r[15]) if r[15] is not None else None,
            "currency_code": r[16],
            "state": r[17],
        }
        for r in rows
    ]
    columns = [
        "id",
        "asset_code",
        "asset_name",
        "maintenance_type",
        "title",
        "service_provider_name",
        "technician_display",
        "location_name",
        "start_date",
        "expected_completion_date",
        "actual_completion_date",
        "operational_cost",
        "currency_code",
        "state",
    ]
    return {
        "report": "maintenance-history",
        "total": total,
        "offset": safe_offset,
        "limit": safe_limit,
        "summary": {
            "total_records": total,
            "completed_count": completed,
            "in_progress_count": in_progress,
        },
        "columns": columns,
        "items": items,
    }


def report_maintenance_cost_summary(
    cursor: Any,
    company_id: int,
    *,
    asset_id: int | None = None,
    category_id: int | None = None,
    status: str | None = None,
    service_provider_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    offset: int = 0,
    limit: int = 50,
) -> dict[str, Any]:
    """Operational cost summary grouped by currency, type, and category (never mixes currencies)."""
    safe_offset, safe_limit = _clamp_pagination(offset, limit)
    m = Table("inqilab_asset_maintenance")
    a = Table("inqilab_asset")
    c = Table("inqilab_asset_category")
    cur = Table("currency_currency")

    where = (m.company == company_id) & (m.operational_cost != Null)
    if status is not None:
        where &= m.state == status
    else:
        where &= (m.state != "rejected") & (m.state != "cancelled")
    if asset_id is not None:
        where &= m.asset == asset_id
    if category_id is not None:
        where &= a.category == category_id
    if service_provider_id is not None:
        where &= m.service_provider == service_provider_id
    if date_from is not None:
        where &= m.start_date >= date_from
    if date_to is not None:
        where &= m.start_date <= date_to

    joined = (
        m.join(a, condition=m.asset == a.id)
        .join(c, condition=a.category == c.id)
        .join(cur, type_="LEFT", condition=m.currency == cur.id)
    )
    grouped_rows = _exec(
        cursor,
        joined.select(
            cur.code,
            m.maintenance_type,
            c.id,
            c.code,
            c.name,
            Count(m.id),
            Sum(m.operational_cost),
            where=where,
            group_by=(cur.code, m.maintenance_type, c.id, c.code, c.name),
            order_by=(cur.code.asc, c.code.asc, m.maintenance_type.asc),
        ),
    )
    total_groups = len(grouped_rows)
    sliced = grouped_rows[safe_offset : safe_offset + safe_limit]
    items = [
        {
            "currency_code": r[0] or "UNSPECIFIED",
            "maintenance_type": r[1],
            "category_id": r[2],
            "category_code": r[3],
            "category_name": r[4],
            "record_count": int(r[5] or 0),
            "total_operational_cost": _dec_str(r[6]),
        }
        for r in sliced
    ]

    currency_totals: dict[str, Decimal] = {}
    for r in grouped_rows:
        code = r[0] or "UNSPECIFIED"
        currency_totals[code] = currency_totals.get(code, Decimal("0")) + Decimal(str(r[6] or 0))

    columns = [
        "currency_code",
        "maintenance_type",
        "category_code",
        "category_name",
        "record_count",
        "total_operational_cost",
    ]
    return {
        "report": "maintenance-cost-summary",
        "accounting_classification": "operational_tracking_only",
        "total": total_groups,
        "offset": safe_offset,
        "limit": safe_limit,
        "summary": {
            "totals_by_currency": [
                {"currency_code": k, "total_operational_cost": _dec_str(v)}
                for k, v in sorted(currency_totals.items())
            ]
        },
        "columns": columns,
        "items": items,
    }


def report_asset_availability(
    cursor: Any,
    company_id: int,
    *,
    category_id: int | None = None,
    status: str | None = None,
    employee_id: int | None = None,
    availability_status: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    offset: int = 0,
    limit: int = 50,
) -> dict[str, Any]:
    safe_offset, safe_limit = _clamp_pagination(offset, limit)
    a = Table("inqilab_asset")
    c = Table("inqilab_asset_category")
    loc = Table("stock_location")
    asgn = Table("inqilab_asset_assignment")
    emp = Table("company_employee")
    p = Table("party_party")
    maint = Table("inqilab_asset_maintenance")

    where = a.company == company_id
    if category_id is not None:
        where &= a.category == category_id
    if status is not None:
        where &= a.status == status
    if employee_id is not None:
        where &= asgn.employee == employee_id
    if date_from is not None:
        where &= a.purchase_date >= date_from
    if date_to is not None:
        where &= a.purchase_date <= date_to

    avail_expr = Case(
        ((a.status == "retired") | (a.status == "disposed"), Literal("unavailable")),
        (maint.id != Null, Literal("in_maintenance")),
        (asgn.id != Null, Literal("assigned")),
        else_=Literal("available"),
    )
    if availability_status is not None:
        where &= avail_expr == availability_status

    joined = (
        a.join(c, condition=a.category == c.id)
        .join(loc, condition=a.location == loc.id)
        .join(
            asgn,
            type_="LEFT",
            condition=(asgn.asset == a.id) & (asgn.state == "active"),
        )
        .join(emp, type_="LEFT", condition=asgn.employee == emp.id)
        .join(p, type_="LEFT", condition=emp.party == p.id)
        .join(
            maint,
            type_="LEFT",
            condition=(maint.asset == a.id)
            & (maint.state.in_(["approved", "in_progress"])),
        )
    )

    all_rows = _exec(
        cursor,
        joined.select(
            a.id,
            a.asset_code,
            a.name,
            c.code,
            c.name,
            loc.name,
            a.status,
            asgn.id,
            p.name,
            maint.id,
            maint.state,
            avail_expr,
            where=where,
            order_by=(a.asset_code.asc, a.id.asc),
        ),
    )
    total = len(all_rows)
    counts = {"available": 0, "assigned": 0, "in_maintenance": 0, "unavailable": 0}
    for r in all_rows:
        st = str(r[11])
        counts[st] = counts.get(st, 0) + 1

    sliced = all_rows[safe_offset : safe_offset + safe_limit]
    items = [
        {
            "asset_id": r[0],
            "asset_code": r[1],
            "asset_name": r[2],
            "category_code": r[3],
            "category_name": r[4],
            "location_name": r[5],
            "asset_status": r[6],
            "active_assignment_id": r[7],
            "assigned_employee_name": r[8],
            "active_maintenance_id": r[9],
            "maintenance_state": r[10],
            "availability_status": r[11],
        }
        for r in sliced
    ]
    columns = [
        "asset_id",
        "asset_code",
        "asset_name",
        "category_code",
        "category_name",
        "location_name",
        "asset_status",
        "assigned_employee_name",
        "maintenance_state",
        "availability_status",
    ]
    return {
        "report": "availability",
        "total": total,
        "offset": safe_offset,
        "limit": safe_limit,
        "summary": {
            "total_assets": total,
            "available_count": counts["available"],
            "assigned_count": counts["assigned"],
            "in_maintenance_count": counts["in_maintenance"],
            "unavailable_count": counts["unavailable"],
        },
        "columns": columns,
        "items": items,
    }


def _pdf_escape(text: str) -> str:
    """Escape text for PDF literal strings (Latin-1 safe)."""
    safe = text.encode("latin-1", errors="replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def render_pdf(
    title: str,
    columns: list[str],
    rows: list[dict[str, Any]],
    *,
    company_label: str | None = None,
) -> bytes:
    """Render report rows to a standards-compliant PDF 1.4 document (stdlib only).

    Landscape A4 (842x595pt), report title, UTC generation date, company label,
    formula-sanitized cell values, multi-page pagination, and 'Page N of M'.
    """
    page_w, page_h = 842, 595
    margin_x = 32
    y_start = 540
    line_h = 12
    lines_per_page = 38

    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    header_line = " | ".join(sanitize_cell_value(c) for c in columns)
    max_line_chars = 148

    data_lines: list[str] = []
    if not rows:
        data_lines.append("(No matching records)")
    else:
        for row in rows:
            line = " | ".join(sanitize_cell_value(row.get(c)) for c in columns)
            if len(line) > max_line_chars:
                line = line[: max_line_chars - 3] + "..."
            data_lines.append(line)

    pages_data: list[list[str]] = [
        data_lines[i : i + lines_per_page]
        for i in range(0, len(data_lines), lines_per_page)
    ] or [["(No matching records)"]]
    total_pages = len(pages_data)

    # Object layout: 1=Catalog, 2=Pages, 3=Font(Courier), then pairs (Page, Content)
    objects: dict[int, bytes] = {}
    font_obj_id = 3
    page_obj_ids: list[int] = []
    next_id = 4

    for p_idx, p_lines in enumerate(pages_data, start=1):
        p_id = next_id
        c_id = next_id + 1
        next_id += 2
        page_obj_ids.append(p_id)

        stream_parts = ["BT", f"/F1 11 Tf", f"{margin_x} {y_start} Td"]
        stream_parts.append(f"({_pdf_escape(title)}) Tj")
        stream_parts.append("0 -14 Td /F1 8 Tf")
        meta = f"Generated: {generated}" + (f"   |   Company: {company_label}" if company_label else "") + f"   |   Page {p_idx} of {total_pages}"
        stream_parts.append(f"({_pdf_escape(meta)}) Tj")
        stream_parts.append(f"0 -16 Td /F1 7 Tf")
        hdr = header_line[:max_line_chars]
        stream_parts.append(f"({_pdf_escape(hdr)}) Tj")
        stream_parts.append(f"0 -10 Td ({_pdf_escape('-' * min(len(hdr), max_line_chars))}) Tj")
        for ln in p_lines:
            stream_parts.append(f"0 -{line_h} Td ({_pdf_escape(ln)}) Tj")
        stream_parts.append("ET")
        stream_bytes = "\n".join(stream_parts).encode("latin-1", errors="replace")

        objects[c_id] = (
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        objects[p_id] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {page_w} {page_h}] "
            f"/Resources << /Font << /F1 {font_obj_id} 0 R >> >> "
            f"/Contents {c_id} 0 R >>"
        ).encode("ascii")

    objects[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    kids = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects[2] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_obj_ids)} >>".encode("ascii")
    objects[3] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>"

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: dict[int, int] = {}
    max_id = max(objects.keys())
    for obj_id in range(1, max_id + 1):
        offsets[obj_id] = len(out)
        out.extend(f"{obj_id} 0 obj\n".encode("ascii"))
        out.extend(objects[obj_id])
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {max_id + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for obj_id in range(1, max_id + 1):
        out.extend(f"{offsets[obj_id]:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer\n<< /Size {max_id + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


def report_location_summary(
    cursor: Any,
    company_id: int,
    *,
    location_id: int | None = None,
    status: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    offset: int = 0,
    limit: int = 50,
    **_: Any,
) -> dict[str, Any]:
    """Standalone location-wise asset summary (company-scoped, no GL/depreciation)."""
    safe_offset, safe_limit = _clamp_pagination(offset, limit)
    loc = Table("stock_location")
    a = Table("inqilab_asset")

    loc_where = loc.type.in_(["warehouse", "storage"])
    if location_id is not None:
        loc_where &= loc.id == location_id

    join_cond = (a.location == loc.id) & (a.company == company_id)
    if status is not None:
        join_cond &= a.status == status
    if date_from is not None:
        join_cond &= a.purchase_date >= date_from
    if date_to is not None:
        join_cond &= a.purchase_date <= date_to

    total = int(_exec_one(cursor, loc.select(Count(loc.id), where=loc_where))[0] or 0)
    joined = loc.join(a, type_="LEFT", condition=join_cond)

    rows = _exec(
        cursor,
        joined.select(
            loc.id,
            loc.name,
            Count(a.id),
            Sum(Case((a.status == "registered", 1), else_=0)),
            Sum(Case((a.status == "active", 1), else_=0)),
            Sum(Case((a.status == "retired", 1), else_=0)),
            Sum(Case((a.status == "disposed", 1), else_=0)),
            where=loc_where,
            group_by=[loc.id, loc.name],
            order_by=[loc.id.asc],
            offset=safe_offset,
            limit=safe_limit,
        ),
    )

    columns = [
        "location_id",
        "location_name",
        "total_assets",
        "registered_count",
        "active_count",
        "retired_count",
        "disposed_count",
    ]
    items = [
        {
            "location_id": int(r[0]),
            "location_name": r[1],
            "total_assets": int(r[2] or 0),
            "registered_count": int(r[3] or 0),
            "active_count": int(r[4] or 0),
            "retired_count": int(r[5] or 0),
            "disposed_count": int(r[6] or 0),
        }
        for r in rows
    ]
    total_assets_sum = sum(it["total_assets"] for it in items)
    return {
        "report": "location-summary",
        "total": total,
        "offset": safe_offset,
        "limit": safe_limit,
        "summary": {
            "total_locations": total,
            "total_assets": total_assets_sum,
        },
        "columns": columns,
        "items": items,
    }


REPORT_RUNNERS = {
    "register": report_asset_register,
    "category-summary": report_category_summary,
    "location-summary": report_location_summary,
    "assignments": report_assignments,
    "transfers": report_transfers,
    "maintenance-history": report_maintenance_history,
    "maintenance-cost-summary": report_maintenance_cost_summary,
    "availability": report_asset_availability,
}
