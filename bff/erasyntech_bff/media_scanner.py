"""ClamAV clamd INSTREAM media scanner adapter (standard library only).

Security contract:
- Returns exact ``"CLEAN"`` only when ``clamd`` explicitly responds with ``OK``.
- Returns exact ``"REJECTED"`` when ``clamd`` reports ``FOUND``.
- Raises explicit exceptions on invalid/oversized payloads, connection errors,
  timeouts, or malformed/uncertain responses so ``CmsService`` fails closed.
- Returns ``None`` from ``build_clamd_scanner_fn_from_env()`` when no scanner
  host or socket is configured, preserving ``CmsService(scanner_fn=None)``
  quarantine fail-closed behaviour.
"""

from __future__ import annotations

import os
import socket
import struct
from dataclasses import dataclass
from typing import Callable

DEFAULT_CLAMD_PORT = 3310
DEFAULT_CONNECT_TIMEOUT_SECONDS = 3.0
DEFAULT_READ_TIMEOUT_SECONDS = 5.0
DEFAULT_MAX_SCAN_BYTES = 20 * 1024 * 1024  # 20 MiB (matches CmsService MAX_DOC_BYTES)
DEFAULT_CHUNK_SIZE = 65536  # 64 KiB
MAX_RESPONSE_BYTES = 4096


class MediaScannerError(RuntimeError):
    """Base exception for operational media scanner failures."""


class MediaScannerConnectionError(MediaScannerError, ConnectionError):
    """Raised when the scanner daemon cannot be reached or drops the stream."""


class MediaScannerTimeoutError(MediaScannerError, TimeoutError):
    """Raised when connecting to or reading from the scanner daemon times out."""


class MediaScannerProtocolError(MediaScannerError):
    """Raised when the scanner daemon returns an unexpected or malformed response."""


class MediaScannerPayloadTooLargeError(MediaScannerError, ValueError):
    """Raised when the media payload is empty or exceeds the scan byte limit."""


@dataclass(frozen=True)
class ClamAVScannerConfig:
    """Configuration for ClamAV ``clamd`` INSTREAM scanning."""

    host: str | None = None
    port: int = DEFAULT_CLAMD_PORT
    unix_socket: str | None = None
    connect_timeout_seconds: float = DEFAULT_CONNECT_TIMEOUT_SECONDS
    read_timeout_seconds: float = DEFAULT_READ_TIMEOUT_SECONDS
    max_bytes: int = DEFAULT_MAX_SCAN_BYTES
    chunk_size: int = DEFAULT_CHUNK_SIZE

    def __post_init__(self) -> None:
        if not self.host and not self.unix_socket:
            raise ValueError("Either host or unix_socket must be configured")
        if self.port <= 0 or self.port > 65535:
            raise ValueError("port must be between 1 and 65535")
        if self.connect_timeout_seconds <= 0:
            raise ValueError("connect_timeout_seconds must be positive")
        if self.read_timeout_seconds <= 0:
            raise ValueError("read_timeout_seconds must be positive")
        if self.max_bytes <= 0:
            raise ValueError("max_bytes must be positive")
        if self.chunk_size <= 0 or self.chunk_size > 1024 * 1024:
            raise ValueError("chunk_size must be between 1 and 1048576 bytes")


def _open_clamd_socket(config: ClamAVScannerConfig) -> socket.socket:
    try:
        if config.unix_socket:
            af_unix = getattr(socket, "AF_UNIX", None)
            if af_unix is None:
                raise MediaScannerConnectionError(
                    "Unix domain sockets are not supported on this platform"
                )
            sock = socket.socket(af_unix, socket.SOCK_STREAM)
            sock.settimeout(config.connect_timeout_seconds)
            sock.connect(config.unix_socket)
        else:
            assert config.host is not None
            sock = socket.create_connection(
                (config.host, config.port),
                timeout=config.connect_timeout_seconds,
            )
    except (socket.timeout, TimeoutError) as exc:
        raise MediaScannerTimeoutError("Timed out connecting to ClamAV daemon") from exc
    except OSError as exc:
        raise MediaScannerConnectionError(f"Failed to connect to ClamAV daemon: {exc}") from exc

    sock.settimeout(config.read_timeout_seconds)
    return sock


def _read_clamd_response(sock: socket.socket) -> str:
    chunks: list[bytes] = []
    total = 0
    while total < MAX_RESPONSE_BYTES:
        data = sock.recv(min(1024, MAX_RESPONSE_BYTES - total))
        if not data:
            break
        chunks.append(data)
        total += len(data)
        if b"\x00" in data or b"\n" in data:
            break

    raw = b"".join(chunks)
    if total >= MAX_RESPONSE_BYTES and b"\x00" not in raw and b"\n" not in raw:
        raise MediaScannerProtocolError("ClamAV response exceeded maximum allowed length")

    text = raw.split(b"\x00", 1)[0].decode("utf-8", errors="replace").strip()
    if not text:
        raise MediaScannerProtocolError("Empty response from ClamAV daemon")
    return text


def _map_clamd_response(response_text: str) -> str:
    """Strictly map clamd zINSTREAM response text to CLEAN or REJECTED."""
    if "\n" in response_text or "\r" in response_text:
        raise MediaScannerProtocolError(f"Malformed multi-line ClamAV response: {response_text!r}")

    if response_text == "stream: OK" or response_text.endswith(": OK"):
        return "CLEAN"

    if response_text.endswith(" FOUND") and ":" in response_text:
        return "REJECTED"

    raise MediaScannerProtocolError(f"Unexpected ClamAV response: {response_text!r}")


class ClamAVInstreamScanner:
    """Callable ``(payload, mime_type) -> str`` adapter for ClamAV ``clamd``."""

    def __init__(self, config: ClamAVScannerConfig) -> None:
        self.config = config

    def __call__(self, payload: bytes, _mime_type: str = "") -> str:
        if not isinstance(payload, (bytes, bytearray)):
            raise MediaScannerPayloadTooLargeError("Payload must be bytes")
        if len(payload) == 0 or len(payload) > self.config.max_bytes:
            raise MediaScannerPayloadTooLargeError(
                f"Payload size {len(payload)} bytes is outside allowed bounds (1..{self.config.max_bytes})"
            )

        sock = _open_clamd_socket(self.config)
        try:
            sock.sendall(b"zINSTREAM\x00")
            view = memoryview(payload)
            offset = 0
            total = len(payload)
            chunk_size = self.config.chunk_size
            while offset < total:
                end = min(offset + chunk_size, total)
                chunk = view[offset:end]
                sock.sendall(struct.pack("!I", len(chunk)))
                sock.sendall(chunk)
                offset = end
            sock.sendall(struct.pack("!I", 0))
            response_text = _read_clamd_response(sock)
        except (socket.timeout, TimeoutError) as exc:
            raise MediaScannerTimeoutError("ClamAV scan timed out") from exc
        except MediaScannerError:
            raise
        except OSError as exc:
            raise MediaScannerConnectionError(f"ClamAV stream I/O error: {exc}") from exc
        finally:
            try:
                sock.close()
            except OSError:
                pass

        return _map_clamd_response(response_text)


def build_clamd_scanner_fn_from_env() -> Callable[[bytes, str], str] | None:
    """Return a configured ClamAV scanner callable, or ``None`` if unconfigured."""
    unix_socket = os.environ.get("CMS_CLAMD_SOCKET", "").strip() or None
    host = os.environ.get("CMS_CLAMD_HOST", "").strip() or None
    if not unix_socket and not host:
        return None

    port_raw = os.environ.get("CMS_CLAMD_PORT", str(DEFAULT_CLAMD_PORT)).strip()
    default_timeout = os.environ.get("CMS_CLAMD_TIMEOUT_SECONDS", "").strip()
    connect_timeout_raw = (
        os.environ.get("CMS_CLAMD_CONNECT_TIMEOUT_SECONDS", "").strip()
        or default_timeout
        or str(DEFAULT_CONNECT_TIMEOUT_SECONDS)
    )
    read_timeout_raw = (
        os.environ.get("CMS_CLAMD_READ_TIMEOUT_SECONDS", "").strip()
        or default_timeout
        or str(DEFAULT_READ_TIMEOUT_SECONDS)
    )
    max_bytes_raw = os.environ.get("CMS_CLAMD_MAX_BYTES", str(DEFAULT_MAX_SCAN_BYTES)).strip()
    chunk_size_raw = os.environ.get("CMS_CLAMD_CHUNK_SIZE", str(DEFAULT_CHUNK_SIZE)).strip()

    config = ClamAVScannerConfig(
        host=host,
        port=int(port_raw),
        unix_socket=unix_socket,
        connect_timeout_seconds=float(connect_timeout_raw),
        read_timeout_seconds=float(read_timeout_raw),
        max_bytes=int(max_bytes_raw),
        chunk_size=int(chunk_size_raw),
    )
    return ClamAVInstreamScanner(config)
