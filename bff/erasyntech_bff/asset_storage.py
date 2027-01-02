"""Provider-agnostic private object storage & attachment validation for M2-1.6."""

from __future__ import annotations

import hashlib
import os
from pathlib import PurePosixPath
import re
from typing import Mapping, Protocol, runtime_checkable
from uuid import UUID, uuid4

import httpx

DEFAULT_MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MiB
DEFAULT_SIGNED_URL_TTL_SECONDS = 60
MAX_SIGNED_URL_TTL_SECONDS = 300
DEFAULT_TEST_BUCKET = "inqilab-m2-0-filestore-test"

ALLOWED_EXTENSIONS_TO_MIME: dict[str, frozenset[str]] = {
    ".jpg": frozenset({"image/jpeg"}),
    ".jpeg": frozenset({"image/jpeg"}),
    ".png": frozenset({"image/png"}),
    ".webp": frozenset({"image/webp"}),
    ".pdf": frozenset({"application/pdf"}),
    ".txt": frozenset({"text/plain"}),
    ".csv": frozenset({"text/csv", "application/csv", "text/plain"}),
    ".xlsx": frozenset(
        {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
    ),
}

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._ -]+")
_OBJECT_KEY_RE = re.compile(
    r"^inqilab-attachments/[0-9a-f-]+/[0-9]+/[0-9]+/[0-9a-f]{32}\.[a-z0-9]+$"
)
_CMS_MEDIA_OBJECT_KEY_RE = re.compile(
    r"^cms-media/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/"
    r"[A-Za-z0-9._-]{1,120}$"
)


class AssetStorageError(RuntimeError):
    """Base operational storage backend failure."""


class AssetStorageValidationError(ValueError):
    """Client-visible validation error for unsafe/invalid attachment uploads."""


class AssetStorageNotFoundError(FileNotFoundError):
    """Raised when an object key does not exist in private storage."""


def validate_object_key(object_key: str) -> str:
    if not object_key or ".." in object_key or object_key.startswith("/"):
        raise AssetStorageValidationError("Invalid storage object key")
    if not (
        _OBJECT_KEY_RE.match(object_key)
        or _CMS_MEDIA_OBJECT_KEY_RE.match(object_key)
    ):
        raise AssetStorageValidationError("Malformed storage object key")
    return object_key


def sanitize_display_filename(raw_filename: str | None) -> tuple[str, str]:
    """Validate against path traversal and return (safe_display_name, lower_ext)."""
    if not raw_filename:
        raise AssetStorageValidationError("Filename is required")
    if "\x00" in raw_filename or "/" in raw_filename or "\\" in raw_filename or ".." in raw_filename:
        raise AssetStorageValidationError("Unsafe filename or path traversal rejected")
    name = raw_filename.strip()
    if not name or name in {".", ".."}:
        raise AssetStorageValidationError("Invalid filename")
    ext = PurePosixPath(name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS_TO_MIME:
        raise AssetStorageValidationError(f"Unsupported file extension '{ext or '<none>'}'")
    safe_name = _SAFE_FILENAME_RE.sub("_", name)[:180]
    return safe_name, ext


def validate_magic_bytes(ext: str, data: bytes) -> None:
    """Verify file signature matches the declared extension."""
    if ext in {".jpg", ".jpeg"}:
        if not data.startswith(b"\xff\xd8\xff"):
            raise AssetStorageValidationError("File signature does not match JPEG")
    elif ext == ".png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise AssetStorageValidationError("File signature does not match PNG")
    elif ext == ".webp":
        if not (len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
            raise AssetStorageValidationError("File signature does not match WEBP")
    elif ext == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise AssetStorageValidationError("File signature does not match PDF")
    elif ext == ".xlsx":
        if not data.startswith(b"PK\x03\x04"):
            raise AssetStorageValidationError("File signature does not match XLSX")
    elif ext in {".txt", ".csv"}:
        if b"\x00" in data:
            raise AssetStorageValidationError("Binary NUL byte not allowed in text/CSV file")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise AssetStorageValidationError("Text/CSV file must be valid UTF-8") from exc


def validate_and_prepare_upload(
    *,
    filename: str | None,
    content_type: str | None,
    data: bytes,
    max_upload_bytes: int = DEFAULT_MAX_UPLOAD_BYTES,
) -> tuple[str, str, str, str]:
    """Validate filename, MIME, size, and magic bytes; return (safe_name, mime, ext, sha256)."""
    safe_name, ext = sanitize_display_filename(filename)
    mime = (content_type or "").split(";", 1)[0].strip().lower()
    if mime not in ALLOWED_EXTENSIONS_TO_MIME[ext]:
        raise AssetStorageValidationError(
            f"MIME type '{mime or '<none>'}' is not permitted for '{ext}' files"
        )
    if not data:
        raise AssetStorageValidationError("Uploaded file cannot be empty")
    if len(data) > max_upload_bytes:
        raise AssetStorageValidationError(
            f"Uploaded file exceeds maximum allowed size ({max_upload_bytes} bytes)"
        )
    validate_magic_bytes(ext, data)
    sha256_hex = hashlib.sha256(data).hexdigest()
    return safe_name, mime, ext, sha256_hex


def generate_object_key(tenant_id: UUID | str, company_id: int, asset_id: int, ext: str) -> str:
    key = f"inqilab-attachments/{tenant_id}/{company_id}/{asset_id}/{uuid4().hex}{ext}"
    return validate_object_key(key)


@runtime_checkable
class AssetStorageBackend(Protocol):
    def verify_private_bucket(self) -> bool: ...

    def put_bytes(self, object_key: str, data: bytes, content_type: str) -> None: ...

    def get_bytes(self, object_key: str) -> bytes: ...

    def create_signed_download_url(
        self, object_key: str, *, expires_in: int = DEFAULT_SIGNED_URL_TTL_SECONDS
    ) -> str: ...

    def delete_object(self, object_key: str) -> None: ...


class InMemoryAssetStorageBackend:
    """In-memory private storage backend for isolated unit tests."""

    def __init__(self) -> None:
        self._objects: dict[str, tuple[bytes, str]] = {}
        self._signed_tokens: dict[str, tuple[str, int]] = {}

    def verify_private_bucket(self) -> bool:
        return True

    def put_bytes(self, object_key: str, data: bytes, content_type: str) -> None:
        validate_object_key(object_key)
        self._objects[object_key] = (bytes(data), content_type)

    def get_bytes(self, object_key: str) -> bytes:
        validate_object_key(object_key)
        entry = self._objects.get(object_key)
        if entry is None:
            raise AssetStorageNotFoundError(f"Object not found: {object_key}")
        return entry[0]

    def create_signed_download_url(
        self, object_key: str, *, expires_in: int = DEFAULT_SIGNED_URL_TTL_SECONDS
    ) -> str:
        validate_object_key(object_key)
        if object_key not in self._objects:
            raise AssetStorageNotFoundError(f"Object not found: {object_key}")
        ttl = max(1, min(int(expires_in), MAX_SIGNED_URL_TTL_SECONDS))
        token = uuid4().hex
        self._signed_tokens[token] = (object_key, ttl)
        return f"https://private-storage.local/object/sign/{object_key}?token={token}&expires_in={ttl}"

    def delete_object(self, object_key: str) -> None:
        validate_object_key(object_key)
        self._objects.pop(object_key, None)


class SupabaseAssetStorageBackend:
    """Private Supabase Storage REST API backend (server-side service_role only)."""

    def __init__(
        self,
        *,
        supabase_url: str,
        service_role_key: str,
        bucket_name: str = DEFAULT_TEST_BUCKET,
        timeout_seconds: float = 15.0,
    ) -> None:
        self._base_url = supabase_url.rstrip("/")
        self._key = service_role_key
        self._bucket = bucket_name
        self._timeout = timeout_seconds

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        h = {
            "Authorization": f"Bearer {self._key}",
            "apikey": self._key,
        }
        if extra:
            h.update(extra)
        return h

    def verify_private_bucket(self) -> bool:
        resp = httpx.get(
            f"{self._base_url}/storage/v1/bucket/{self._bucket}",
            headers=self._headers(),
            timeout=self._timeout,
        )
        if resp.status_code != 200:
            raise AssetStorageError(
                f"Failed to verify Supabase bucket '{self._bucket}': HTTP {resp.status_code}"
            )
        data = resp.json()
        if data.get("public") is not False:
            raise AssetStorageError(
                f"Bucket '{self._bucket}' must be private (public=false)"
            )
        return True

    def put_bytes(self, object_key: str, data: bytes, content_type: str) -> None:
        validate_object_key(object_key)
        resp = httpx.post(
            f"{self._base_url}/storage/v1/object/{self._bucket}/{object_key}",
            headers=self._headers(
                {"Content-Type": content_type, "x-upsert": "false"}
            ),
            content=data,
            timeout=self._timeout,
        )
        if resp.status_code not in (200, 201):
            raise AssetStorageError(
                f"Supabase Storage upload failed: HTTP {resp.status_code}"
            )

    def get_bytes(self, object_key: str) -> bytes:
        validate_object_key(object_key)
        resp = httpx.get(
            f"{self._base_url}/storage/v1/object/{self._bucket}/{object_key}",
            headers=self._headers(),
            timeout=self._timeout,
        )
        if resp.status_code == 404 or (
            resp.status_code == 400 and "not_found" in resp.text.lower()
        ):
            raise AssetStorageNotFoundError(f"Object not found: {object_key}")
        if resp.status_code != 200:
            raise AssetStorageError(
                f"Supabase Storage download failed: HTTP {resp.status_code}"
            )
        return resp.content

    def create_signed_download_url(
        self, object_key: str, *, expires_in: int = DEFAULT_SIGNED_URL_TTL_SECONDS
    ) -> str:
        validate_object_key(object_key)
        ttl = max(1, min(int(expires_in), MAX_SIGNED_URL_TTL_SECONDS))
        resp = httpx.post(
            f"{self._base_url}/storage/v1/object/sign/{self._bucket}/{object_key}",
            headers=self._headers({"Content-Type": "application/json"}),
            json={"expiresIn": ttl},
            timeout=self._timeout,
        )
        if resp.status_code == 404 or (
            resp.status_code == 400 and "not_found" in resp.text.lower()
        ):
            raise AssetStorageNotFoundError(f"Object not found: {object_key}")
        if resp.status_code != 200:
            raise AssetStorageError(
                f"Supabase Storage signed URL failed: HTTP {resp.status_code}"
            )
        signed_path = resp.json().get("signedURL") or ""
        if signed_path.startswith("http"):
            return signed_path
        if signed_path.startswith("/storage/v1"):
            return f"{self._base_url}{signed_path}"
        return f"{self._base_url}/storage/v1{signed_path}"

    def delete_object(self, object_key: str) -> None:
        validate_object_key(object_key)
        resp = httpx.request(
            "DELETE",
            f"{self._base_url}/storage/v1/object/{self._bucket}",
            headers=self._headers({"Content-Type": "application/json"}),
            json={"prefixes": [object_key]},
            timeout=self._timeout,
        )
        if resp.status_code not in (200, 204, 404):
            raise AssetStorageError(
                f"Supabase Storage delete failed: HTTP {resp.status_code}"
            )


class R2AssetStorageBackend:
    """Private Cloudflare R2 (S3-compatible) storage backend.

    Credentials remain exclusively in server-side environment variables and are
    never included in exceptions or logs. Buckets must remain private with
    public ``r2.dev`` access disabled.
    """

    def __init__(
        self,
        *,
        endpoint_url: str,
        bucket_name: str,
        access_key_id: str,
        secret_access_key: str,
        region_name: str = "auto",
        client: object | None = None,
    ) -> None:
        self._endpoint_url = endpoint_url.strip().rstrip("/")
        self._bucket = bucket_name.strip()
        self._region = (region_name or "auto").strip()
        if not self._endpoint_url.startswith("https://"):
            raise AssetStorageError("R2_ENDPOINT_URL must use https://")
        if not self._bucket:
            raise AssetStorageError("R2_BUCKET_NAME is required")
        if client is not None:
            self._client = client
        else:
            import boto3
            from botocore.config import Config

            self._client = boto3.client(
                "s3",
                endpoint_url=self._endpoint_url,
                aws_access_key_id=access_key_id,
                aws_secret_access_key=secret_access_key,
                region_name=self._region,
                config=Config(signature_version="s3v4"),
            )

    @staticmethod
    def _is_not_found_error(exc: Exception) -> bool:
        response = getattr(exc, "response", None) or {}
        err = response.get("Error") or {}
        meta = response.get("ResponseMetadata") or {}
        code = str(err.get("Code") or "")
        status = meta.get("HTTPStatusCode")
        return code in {"NoSuchKey", "404", "NotFound"} or status == 404

    def verify_private_bucket(self) -> bool:
        try:
            self._client.head_bucket(Bucket=self._bucket)
        except Exception:
            raise AssetStorageError(
                f"Failed to verify private R2 bucket '{self._bucket}'"
            ) from None
        return True

    def put_bytes(self, object_key: str, data: bytes, content_type: str) -> None:
        validate_object_key(object_key)
        try:
            self._client.put_object(
                Bucket=self._bucket,
                Key=object_key,
                Body=data,
                ContentType=content_type,
            )
        except Exception:
            raise AssetStorageError("R2 Storage upload failed") from None

    def get_bytes(self, object_key: str) -> bytes:
        validate_object_key(object_key)
        try:
            resp = self._client.get_object(Bucket=self._bucket, Key=object_key)
            body = resp["Body"]
            return body.read() if hasattr(body, "read") else bytes(body)
        except Exception as exc:
            if self._is_not_found_error(exc):
                raise AssetStorageNotFoundError(
                    f"Object not found: {object_key}"
                ) from None
            raise AssetStorageError("R2 Storage download failed") from None

    def create_signed_download_url(
        self, object_key: str, *, expires_in: int = DEFAULT_SIGNED_URL_TTL_SECONDS
    ) -> str:
        validate_object_key(object_key)
        ttl = max(1, min(int(expires_in), MAX_SIGNED_URL_TTL_SECONDS))
        try:
            return str(
                self._client.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": self._bucket, "Key": object_key},
                    ExpiresIn=ttl,
                )
            )
        except Exception:
            raise AssetStorageError("R2 Storage signed URL generation failed") from None

    def delete_object(self, object_key: str) -> None:
        validate_object_key(object_key)
        try:
            self._client.delete_object(Bucket=self._bucket, Key=object_key)
        except Exception as exc:
            if self._is_not_found_error(exc):
                return
            raise AssetStorageError("R2 Storage delete failed") from None


_HOSTED_ENVIRONMENTS = frozenset({"demo", "staging", "production", "prod"})


def build_asset_storage_backend_from_env(
    environ: Mapping[str, str] | None = None,
    *,
    environment: str | None = None,
) -> AssetStorageBackend:
    env = os.environ if environ is None else environ
    env_name = (
        environment
        if environment is not None
        else (env.get("ERASYNTECH_ENV") or "development")
    ).strip().lower()
    backend = (env.get("ASSET_STORAGE_BACKEND") or "").strip().lower()

    if backend == "r2":
        endpoint_url = (env.get("R2_ENDPOINT_URL") or "").strip()
        bucket_name = (env.get("R2_BUCKET_NAME") or "").strip()
        access_key_id = (env.get("R2_ACCESS_KEY_ID") or "").strip()
        secret_access_key = (env.get("R2_SECRET_ACCESS_KEY") or "").strip()
        region_name = (env.get("R2_REGION") or "auto").strip()
        missing = [
            name
            for name, value in (
                ("R2_ENDPOINT_URL", endpoint_url),
                ("R2_BUCKET_NAME", bucket_name),
                ("R2_ACCESS_KEY_ID", access_key_id),
                ("R2_SECRET_ACCESS_KEY", secret_access_key),
            )
            if not value
        ]
        if missing:
            raise AssetStorageError(
                f"R2 Storage configuration is required when ASSET_STORAGE_BACKEND=r2; "
                f"missing: {', '.join(missing)}"
            )
        return R2AssetStorageBackend(
            endpoint_url=endpoint_url,
            bucket_name=bucket_name,
            access_key_id=access_key_id,
            secret_access_key=secret_access_key,
            region_name=region_name,
        )

    if backend not in {"", "supabase"}:
        raise AssetStorageError(
            f"Unsupported ASSET_STORAGE_BACKEND value '{backend}'"
        )

    url = (env.get("SUPABASE_URL") or "").strip()
    key = (env.get("SUPABASE_SERVICE_ROLE_KEY") or "").strip()
    bucket = (env.get("ASSET_STORAGE_BUCKET") or "").strip()

    if env_name in _HOSTED_ENVIRONMENTS:
        missing = [
            name
            for name, value in (
                ("SUPABASE_URL", url),
                ("SUPABASE_SERVICE_ROLE_KEY", key),
                ("ASSET_STORAGE_BUCKET", bucket),
            )
            if not value
        ]
        if missing:
            raise AssetStorageError(
                f"Supabase Storage configuration is required in {env_name} environment; "
                f"missing: {', '.join(missing)}"
            )
        return SupabaseAssetStorageBackend(
            supabase_url=url,
            service_role_key=key,
            bucket_name=bucket,
        )

    if url and key:
        return SupabaseAssetStorageBackend(
            supabase_url=url,
            service_role_key=key,
            bucket_name=bucket or DEFAULT_TEST_BUCKET,
        )
    return InMemoryAssetStorageBackend()
