"""Mock TCP server tests for ClamAV INSTREAM media scanner adapter & BFF wiring."""

from __future__ import annotations

import socket
import socketserver
import struct
import threading
import time
from typing import Any

import pytest

from erasyntech_bff.app import create_bff_app
from erasyntech_bff.asset_storage import (
    AssetStorageValidationError,
    validate_object_key,
)
from erasyntech_bff.media_scanner import (
    ClamAVInstreamScanner,
    ClamAVScannerConfig,
    MediaScannerConnectionError,
    MediaScannerPayloadTooLargeError,
    MediaScannerProtocolError,
    MediaScannerTimeoutError,
    build_clamd_scanner_fn_from_env,
)
from erasyntech_control.cms import CmsError

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


def _read_exact(conn: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = conn.recv(n - len(buf))
        if not chunk:
            raise EOFError("Unexpected EOF reading INSTREAM frame")
        buf.extend(chunk)
    return bytes(buf)


def _run_mock_clamd_server(
    handler_fn,
) -> tuple[socketserver.ThreadingTCPServer, int, threading.Thread]:
    class _Handler(socketserver.BaseRequestHandler):
        def handle(self) -> None:
            handler_fn(self.request)

    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _Handler)
    server.daemon_threads = True
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port, thread


def _read_instream_payload(conn: socket.socket) -> bytes:
    cmd = bytearray()
    while True:
        b = conn.recv(1)
        if not b:
            raise EOFError("EOF before command terminator")
        if b == b"\x00":
            break
        cmd.extend(b)
    assert bytes(cmd) == b"zINSTREAM"

    received = bytearray()
    while True:
        size_hdr = _read_exact(conn, 4)
        (chunk_len,) = struct.unpack("!I", size_hdr)
        if chunk_len == 0:
            break
        received.extend(_read_exact(conn, chunk_len))
    return bytes(received)


def test_instream_clean_multi_chunk_returns_clean() -> None:
    captured: list[bytes] = []

    def _handler(conn: socket.socket) -> None:
        captured.append(_read_instream_payload(conn))
        conn.sendall(b"stream: OK\x00")

    server, port, thread = _run_mock_clamd_server(_handler)
    try:
        scanner = ClamAVInstreamScanner(
            ClamAVScannerConfig(host="127.0.0.1", port=port, chunk_size=16)
        )
        result = scanner(PNG_BYTES, "image/png")
        assert result == "CLEAN"
        assert captured == [PNG_BYTES]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_instream_infected_found_returns_rejected() -> None:
    def _handler(conn: socket.socket) -> None:
        _read_instream_payload(conn)
        conn.sendall(b"stream: Eicar-Test-Signature FOUND\x00")

    server, port, thread = _run_mock_clamd_server(_handler)
    try:
        scanner = ClamAVInstreamScanner(ClamAVScannerConfig(host="127.0.0.1", port=port))
        assert scanner(PNG_BYTES, "image/png") == "REJECTED"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_instream_timeout_raises_explicit_timeout_error() -> None:
    release = threading.Event()

    def _handler(conn: socket.socket) -> None:
        _read_instream_payload(conn)
        release.wait(timeout=1.5)

    server, port, thread = _run_mock_clamd_server(_handler)
    try:
        scanner = ClamAVInstreamScanner(
            ClamAVScannerConfig(
                host="127.0.0.1",
                port=port,
                connect_timeout_seconds=0.5,
                read_timeout_seconds=0.15,
            )
        )
        with pytest.raises(MediaScannerTimeoutError):
            scanner(PNG_BYTES, "image/png")
    finally:
        release.set()
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_instream_connection_failure_raises_connection_error() -> None:
    # Bind an ephemeral port and immediately close it so connection fails deterministically.
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.bind(("127.0.0.1", 0))
    closed_port = probe.getsockname()[1]
    probe.close()

    scanner = ClamAVInstreamScanner(
        ClamAVScannerConfig(
            host="127.0.0.1",
            port=closed_port,
            connect_timeout_seconds=5.0,
            read_timeout_seconds=1.0,
        )
    )
    with pytest.raises(MediaScannerConnectionError):
        scanner(PNG_BYTES, "image/png")


@pytest.mark.parametrize(
    "bad_response",
    [
        b"",
        b"stream: ok\x00",
        b"stream: UNKNOWN\x00",
        b"INSTREAM size limit exceeded. ERROR\x00",
        b"stream: OK\nstream: EXTRA\x00",
    ],
)
def test_instream_malformed_or_uncertain_response_raises_protocol_error(
    bad_response: bytes,
) -> None:
    def _handler(conn: socket.socket) -> None:
        _read_instream_payload(conn)
        if bad_response:
            conn.sendall(bad_response)

    server, port, thread = _run_mock_clamd_server(_handler)
    try:
        scanner = ClamAVInstreamScanner(ClamAVScannerConfig(host="127.0.0.1", port=port))
        with pytest.raises(MediaScannerProtocolError):
            scanner(PNG_BYTES, "image/png")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_instream_oversized_or_empty_payload_rejected_before_connect() -> None:
    scanner = ClamAVInstreamScanner(
        ClamAVScannerConfig(host="127.0.0.1", port=3310, max_bytes=32)
    )
    with pytest.raises(MediaScannerPayloadTooLargeError):
        scanner(b"", "image/png")
    with pytest.raises(MediaScannerPayloadTooLargeError):
        scanner(PNG_BYTES, "image/png")


class _StubControlPlane:
    def check_entitlement(self, tenant_id: Any, mod_id: str) -> bool:
        return True


class _StubTryton:
    pass


def test_bff_wiring_preserves_fail_closed_when_unconfigured_and_supports_di(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CMS_CLAMD_HOST", raising=False)
    monkeypatch.delenv("CMS_CLAMD_SOCKET", raising=False)
    monkeypatch.delenv("ERASYNTECH_CONTROL_DSN", raising=False)

    assert build_clamd_scanner_fn_from_env() is None

    app_unconfigured = create_bff_app(
        control_plane=_StubControlPlane(),  # type: ignore[arg-type]
        tryton=_StubTryton(),  # type: ignore[arg-type]
    )
    assert app_unconfigured.state.cms_service._scanner_fn is None
    with pytest.raises(CmsError, match="not configured"):
        app_unconfigured.state.cms_service.upload_and_scan_media(
            filename="q.png",
            declared_mime="image/png",
            payload=PNG_BYTES,
            alt_text_en="Q",
            actor_id="author1",
            actor_role="cms_author",
        )
    asset_id = next(iter(app_unconfigured.state.cms_service.media))
    assert app_unconfigured.state.cms_service.media[asset_id].scan_status == "QUARANTINED"

    # Inject mock TCP clamd server via media_scanner_fn DI
    def _handler(conn: socket.socket) -> None:
        _read_instream_payload(conn)
        conn.sendall(b"stream: OK\x00")

    server, port, thread = _run_mock_clamd_server(_handler)
    try:
        injected_scanner = ClamAVInstreamScanner(
            ClamAVScannerConfig(host="127.0.0.1", port=port)
        )
        app_with_di = create_bff_app(
            control_plane=_StubControlPlane(),  # type: ignore[arg-type]
            tryton=_StubTryton(),  # type: ignore[arg-type]
            media_scanner_fn=injected_scanner,
        )
        media = app_with_di.state.cms_service.upload_and_scan_media(
            filename="ok.png",
            declared_mime="image/png",
            payload=PNG_BYTES,
            alt_text_en="OK",
            actor_id="author1",
            actor_role="cms_author",
        )
        assert media["scan_status"] == "CLEAN"
        assert media["cdn_url"] is not None
        stored_key = app_with_di.state.cms_service.media[media["id"]].storage_key
        assert stored_key.startswith("cms-media/")
        assert (
            app_with_di.state.cms_service._storage_backend.get_bytes(stored_key)
            == PNG_BYTES
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_cms_media_storage_object_key_validation_stays_strict() -> None:
    valid_cms_key = (
        "cms-media/123e4567-e89b-42d3-a456-426614174000/hero-image.png"
    )
    valid_attachment_key = (
        "inqilab-attachments/123e4567-e89b-42d3-a456-426614174000/1/2/"
        + "a" * 32
        + ".pdf"
    )
    assert validate_object_key(valid_cms_key) == valid_cms_key
    assert validate_object_key(valid_attachment_key) == valid_attachment_key

    for invalid_key in (
        "cms-media/../hero.png",
        "cms-media/not-a-uuid/hero.png",
        "cms-media/123e4567-e89b-42d3-a456-426614174000/nested/hero.png",
        "cms-media/123e4567-e89b-42d3-a456-426614174000/bad name.png",
        "cms-media/123e4567-e89b-42d3-a456-426614174000/" + "a" * 121,
        "cms-media/123e4567-e89b-42d3-a456-426614174000/",
        "inqilab-attachments/../1/2/" + "a" * 32 + ".pdf",
        "other-prefix/123e4567-e89b-42d3-a456-426614174000/hero.png",
        "",
    ):
        with pytest.raises(AssetStorageValidationError):
            validate_object_key(invalid_key)
