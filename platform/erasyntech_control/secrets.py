"""External secret-store interface and bootstrap file:// implementation (D-04, CFG-03).

The ``file://`` backend is approved for bootstrap/development only and is NOT a
production secret-management solution (OQ-014). Secret files must live outside
the Git repository with restrictive platform permissions and are never deleted
during failed-attempt cleanup (D-09 Choice A1).
"""

from __future__ import annotations

import os
import re
import stat
import subprocess
from pathlib import Path
from typing import Protocol, runtime_checkable
from urllib.parse import unquote, urlsplit
from uuid import uuid4

from . import validation
from .errors import SecretStoreError, ValidationError

_DEFAULT_REPO_ROOT = Path(__file__).resolve().parents[2]
_FILE_ATTRIBUTE_REPARSE_POINT = 0x0400


@runtime_checkable
class SecretStore(Protocol):
    """Abstract secret-store contract for tenant and admin credentials."""

    def create(self, secret_value: str) -> str:
        """Persist a secret and return a validated secret-store reference."""

    def retrieve(self, reference: str) -> str:
        """Retrieve a secret value by reference; fail closed if unavailable."""

    def rotate(self, reference: str, new_secret_value: str) -> str:
        """Store a rotated secret value and return the active reference."""


def _is_reparse_or_symlink(path: Path) -> bool:
    if path.is_symlink():
        return True
    if os.name == "nt" and path.exists():
        attrs = getattr(path.lstat(), "st_file_attributes", 0)
        if attrs & _FILE_ATTRIBUTE_REPARSE_POINT:
            return True
    return False


def _ensure_no_symlinks_in_hierarchy(path: Path, stop_at: Path | None = None) -> None:
    current = path
    while True:
        if current.exists() and _is_reparse_or_symlink(current):
            raise SecretStoreError(
                f"secret path '{current.name}' must not be a symlink or reparse point"
            )
        if stop_at is not None and current == stop_at:
            break
        if current.parent == current:
            break
        current = current.parent


def _restrict_windows_acl(path: Path) -> None:
    """Restrict NTFS ACLs on Windows to the current user (best-effort + verified)."""

    user = os.environ.get("USERNAME", "").strip()
    domain = os.environ.get("USERDOMAIN", "").strip()
    principal = f"{domain}\\{user}" if domain and user else user
    if not principal:
        return
    subprocess.run(
        ["icacls", str(path), "/inheritance:r", "/grant:r", f"{principal}:F"],
        check=True,
        capture_output=True,
        text=True,
    )


def _verify_effective_permissions(path: Path, *, is_dir: bool) -> None:
    """Verify restrictive permissions rather than assuming they were applied."""

    if not path.exists():
        raise SecretStoreError("secret path does not exist")
    if _is_reparse_or_symlink(path):
        raise SecretStoreError("secret path must not be a symlink or reparse point")

    st = path.lstat()
    if os.name != "nt":
        mode = stat.S_IMODE(st.st_mode)
        if mode & 0o077:
            raise SecretStoreError(
                f"secret path '{path.name}' has overly permissive mode {oct(mode)}"
            )
        if hasattr(os, "getuid") and st.st_uid != os.getuid():
            raise SecretStoreError(
                f"secret path '{path.name}' is not owned by the current user"
            )
        if is_dir and (mode & 0o700) != 0o700:
            raise SecretStoreError(
                f"secret directory '{path.name}' must allow owner rwx"
            )
    else:
        proc = subprocess.run(
            ["icacls", str(path)],
            check=False,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise SecretStoreError("unable to verify Windows NTFS ACLs on secret path")
        lowered = proc.stdout.lower()
        for broad in ("everyone:", "builtin\\users:", "authenticated users:"):
            if broad in lowered:
                raise SecretStoreError(
                    f"secret path '{path.name}' grants broad Windows access ({broad.rstrip(':')})"
                )


class FileSecretStore:
    """Bootstrap/development ``file://`` SecretStore outside the repository."""

    def __init__(
        self,
        base_dir: Path | str,
        *,
        repo_root: Path | str | None = None,
        enforce_acls: bool = True,
    ) -> None:
        raw = Path(base_dir)
        if not raw.is_absolute():
            raise SecretStoreError(
                "ERASYNTECH_SECRET_FILE_DIR must be an absolute path"
            )
        _ensure_no_symlinks_in_hierarchy(raw)
        resolved_dir = raw.resolve()

        resolved_repo = (
            Path(repo_root).resolve()
            if repo_root is not None
            else _DEFAULT_REPO_ROOT.resolve()
        )
        if resolved_dir == resolved_repo or resolved_dir.is_relative_to(resolved_repo):
            raise SecretStoreError(
                "secret directory must be outside the Git repository"
            )

        self._base_dir = resolved_dir
        self._enforce_acls = enforce_acls

        if not self._base_dir.exists():
            self._base_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            if os.name == "nt" and self._enforce_acls:
                _restrict_windows_acl(self._base_dir)
        elif os.name != "nt" and self._enforce_acls:
            os.chmod(self._base_dir, 0o700)
        elif os.name == "nt" and self._enforce_acls:
            _restrict_windows_acl(self._base_dir)

        if self._enforce_acls:
            _verify_effective_permissions(self._base_dir, is_dir=True)

    @property
    def base_dir(self) -> Path:
        return self._base_dir

    def _write_file(self, target: Path, secret_value: str) -> None:
        if not isinstance(secret_value, str) or not secret_value:
            raise SecretStoreError("secret value must be a non-empty string")
        tmp_path = self._base_dir / f".tmp-{uuid4().hex}"
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        fd = os.open(tmp_path, flags, 0o600)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(secret_value)
            if os.name != "nt":
                os.chmod(tmp_path, 0o600)
            os.replace(tmp_path, target)
            if os.name == "nt" and self._enforce_acls:
                _restrict_windows_acl(target)
            if self._enforce_acls:
                _verify_effective_permissions(target, is_dir=False)
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
            raise

    def _to_reference(self, path: Path) -> str:
        reference = path.as_uri()
        if len(reference) > 255 or any(ch.isspace() for ch in reference):
            raise SecretStoreError(
                "generated file:// secret reference exceeds 255 characters or contains whitespace"
            )
        return validation.validate_secret_reference(reference)

    def _resolve_reference(self, reference: str) -> Path:
        validated = validation.validate_secret_reference(reference)
        parsed = urlsplit(validated)
        if parsed.scheme != "file" or parsed.netloc not in ("", "localhost"):
            raise SecretStoreError("FileSecretStore accepts file:// references only")
        raw_path = unquote(parsed.path)
        if os.name == "nt" and len(raw_path) >= 3 and raw_path[0] == "/" and raw_path[2] == ":":
            raw_path = raw_path[1:]
        candidate = Path(raw_path)
        if ".." in candidate.parts:
            raise SecretStoreError("secret reference must not contain path traversal")
        _ensure_no_symlinks_in_hierarchy(candidate)
        resolved = candidate.resolve()
        if not resolved.is_relative_to(self._base_dir) or resolved == self._base_dir:
            raise SecretStoreError(
                "secret reference resolves outside the configured secret directory"
            )
        return resolved

    def create(self, secret_value: str) -> str:
        target = self._base_dir / f"{uuid4().hex}.secret"
        self._write_file(target, secret_value)
        return self._to_reference(target)

    def retrieve(self, reference: str) -> str:
        try:
            target = self._resolve_reference(reference)
            if not target.is_file():
                raise SecretStoreError("secret file does not exist")
            if self._enforce_acls:
                _verify_effective_permissions(target, is_dir=False)
            content = target.read_text(encoding="utf-8")
        except (SecretStoreError, ValidationError):
            raise
        except Exception as exc:
            raise SecretStoreError("failed to read secret from secret store") from exc
        if not content:
            raise SecretStoreError("secret file is empty")
        return content

    def rotate(self, reference: str, new_secret_value: str) -> str:
        target = self._resolve_reference(reference)
        if not target.is_file():
            raise SecretStoreError("cannot rotate missing secret reference")
        self._write_file(target, new_secret_value)
        return self._to_reference(target)

    def __repr__(self) -> str:
        return f"FileSecretStore(base_dir={str(self._base_dir)!r})"


_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class EnvironmentSecretStore:
    """Read-only SecretStore resolving ``env://NAME`` from the process environment.

    Values are operator-injected (e.g. Render dashboard env vars); the
    application never creates or rotates them. Missing/empty variables fail
    closed with the variable *name* only — never the value (if any).
    """

    def __init__(self, environ: Any = None) -> None:
        self._environ = environ

    @staticmethod
    def _name_from_reference(reference: str) -> str:
        validated = validation.validate_secret_reference(reference)
        parsed = urlsplit(validated)
        if (
            parsed.scheme != "env"
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
        ):
            raise SecretStoreError("EnvironmentSecretStore accepts env:// references only")
        raw = f"{parsed.netloc}{parsed.path}"
        name = raw[1:] if raw.startswith("/") else raw
        if not _ENV_NAME_RE.match(name):
            raise SecretStoreError("env:// reference must name a single environment variable")
        return name

    def retrieve(self, reference: str) -> str:
        name = self._name_from_reference(reference)
        environ = os.environ if self._environ is None else self._environ
        value = environ.get(name)
        if value is None or value == "":
            raise SecretStoreError(f"environment variable {name} is not set")
        return value

    def create(self, secret_value: str) -> str:
        raise SecretStoreError(
            "environment-backed secrets are operator-injected and cannot be created"
        )

    def rotate(self, reference: str, new_secret_value: str) -> str:
        raise SecretStoreError(
            "environment-backed secrets are operator-injected and cannot be rotated"
        )

    def __repr__(self) -> str:
        return "EnvironmentSecretStore(source='environment')"


class SchemeRoutingSecretStore:
    """SecretStore dispatching by reference scheme to env/file/AWS stores.

    Child stores are built lazily (factories) so an ``env://``-only runtime
    needs no file directory or AWS client. Unknown schemes fail closed.
    ``create`` delegates to the configured writable default store.
    """

    def __init__(
        self,
        *,
        env_store: Any = None,
        file_store: Any = None,
        _file_factory: Any = None,
        aws_store: Any = None,
        _default_store: Any = None,
        _default_factory: Any = None,
    ) -> None:
        self._env_store = env_store if env_store is not None else EnvironmentSecretStore()
        self._file_store = file_store
        self._file_factory = _file_factory
        self._aws_store = aws_store
        self._default_store = _default_store
        self._default_factory = _default_factory

    def _file(self) -> Any:
        if self._file_store is None and self._file_factory is not None:
            self._file_store = self._file_factory()
        if self._file_store is None:
            raise SecretStoreError("no file secret store is configured for 'file://' references")
        return self._file_store

    def _default(self) -> Any:
        if self._default_store is None and self._default_factory is not None:
            self._default_store = self._default_factory()
        if self._default_store is None:
            raise SecretStoreError("no writable secret store is configured")
        return self._default_store

    def _store_for(self, reference: str) -> Any:
        validated = validation.validate_secret_reference(reference)
        scheme = validated.split("://", 1)[0]
        if scheme == "env":
            return self._env_store
        if scheme == "file":
            return self._file()
        if scheme == "secretsmanager":
            if self._aws_store is None:
                raise SecretStoreError(
                    "no Secrets Manager store is configured for 'secretsmanager://' references"
                )
            return self._aws_store
        raise SecretStoreError(f"no secret store is configured for '{scheme}://' references")

    def retrieve(self, reference: str) -> str:
        return self._store_for(reference).retrieve(reference)

    def create(self, secret_value: str) -> str:
        return self._default().create(secret_value)

    def rotate(self, reference: str, new_secret_value: str) -> str:
        return self._store_for(reference).rotate(reference, new_secret_value)

    def __repr__(self) -> str:
        return (
            "SchemeRoutingSecretStore("
            f"env=True, file={self._file_store is not None or self._file_factory is not None}, "
            f"secretsmanager={self._aws_store is not None})"
        )


_AWS_REGION_RE = re.compile(r"^[a-z]{2}(-[a-z]+)+-\d+$")
_SECRET_ID_CHAR_RE = re.compile(r"^[A-Za-z0-9/_+=.@:-]+$")


def _sanitise_aws_error(exc: BaseException, *secrets_to_redact: str | None) -> str:
    code = ""
    response = getattr(exc, "response", None)
    if isinstance(response, dict):
        err = response.get("Error", {})
        if isinstance(err, dict) and err.get("Code"):
            code = f"[{err['Code']}] "
    text = f"{code}{type(exc).__name__}: {exc}".strip()
    for secret in secrets_to_redact:
        if secret:
            text = text.replace(secret, "<redacted>")
    return text[:500]


def parse_secretsmanager_reference(
    reference: str, *, expected_region: str | None = None
) -> str:
    """Validate and extract the AWS Secrets Manager SecretId from secretsmanager://."""

    validated = validation.validate_secret_reference(reference)
    parsed = urlsplit(validated)
    if parsed.scheme != "secretsmanager":
        raise SecretStoreError(
            "AwsSecretsManagerStore accepts secretsmanager:// references only"
        )
    if parsed.query or parsed.fragment:
        raise SecretStoreError(
            "secretsmanager:// reference must not contain query or fragment components"
        )
    if parsed.username or parsed.password:
        raise SecretStoreError(
            "secretsmanager:// reference must not embed credentials"
        )

    raw_id = f"{parsed.netloc}{parsed.path}".strip("/")
    if not raw_id:
        raise SecretStoreError("secretsmanager:// reference must include a secret ID")
    parts = raw_id.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise SecretStoreError(
            "secretsmanager:// reference must not contain empty or traversal segments"
        )
    if not _SECRET_ID_CHAR_RE.match(raw_id):
        raise SecretStoreError(
            "secretsmanager:// secret ID contains disallowed characters"
        )

    if raw_id.startswith("arn:"):
        arn_parts = raw_id.split(":", 6)
        if len(arn_parts) < 7 or arn_parts[2] != "secretsmanager" or arn_parts[5] != "secret":
            raise SecretStoreError("invalid AWS Secrets Manager ARN reference")
        arn_region = arn_parts[3]
        if expected_region and arn_region != expected_region:
            raise SecretStoreError(
                "secretsmanager:// ARN region does not match configured AWS region"
            )
    return raw_id


class AwsSecretsManagerStore:
    """Production AWS Secrets Manager SecretStore (OQ-014 Option A).

    Uses the standard AWS SDK (boto3) credential provider chain / IAM workload
    identity. Never hardcodes AWS keys and never assumes a default AWS region.
    """

    def __init__(
        self,
        *,
        region_name: str,
        secret_prefix: str = "erasyntech/secrets/",
        kms_key_id: str | None = None,
        client: Any | None = None,
    ) -> None:
        if not isinstance(region_name, str) or not _AWS_REGION_RE.match(
            region_name.strip()
        ):
            raise SecretStoreError(
                "explicit valid AWS region_name is required (no default region assumed)"
            )
        clean_region = region_name.strip()

        clean_prefix = secret_prefix.strip().strip("/")
        if not clean_prefix or ".." in clean_prefix.split("/") or not _SECRET_ID_CHAR_RE.match(clean_prefix):
            raise SecretStoreError("invalid AWS Secrets Manager secret_prefix")
        normalized_prefix = f"{clean_prefix}/"

        if kms_key_id is not None:
            if not isinstance(kms_key_id, str) or not kms_key_id.strip():
                raise SecretStoreError("kms_key_id must be a non-empty string when set")
            kms_key_id = kms_key_id.strip()

        if client is None:
            try:
                import boto3
            except ImportError as exc:  # pragma: no cover - dependency guaranteed
                raise SecretStoreError("boto3 is required for AwsSecretsManagerStore") from exc
            session = boto3.session.Session(region_name=clean_region)
            client = session.client("secretsmanager")

        self._region_name = clean_region
        self._secret_prefix = normalized_prefix
        self._kms_key_id = kms_key_id
        self._client = client

    @classmethod
    def from_env(cls, *, client: Any | None = None) -> "AwsSecretsManagerStore":
        region = os.environ.get("ERASYNTECH_AWS_REGION", "").strip()
        if not region:
            raise SecretStoreError(
                "required environment variable ERASYNTECH_AWS_REGION is not set"
            )
        prefix = (
            os.environ.get("ERASYNTECH_AWS_SECRET_PREFIX", "erasyntech/secrets/").strip()
            or "erasyntech/secrets/"
        )
        kms_key_id = os.environ.get("ERASYNTECH_AWS_KMS_KEY_ID", "").strip() or None
        return cls(
            region_name=region,
            secret_prefix=prefix,
            kms_key_id=kms_key_id,
            client=client,
        )

    @property
    def region_name(self) -> str:
        return self._region_name

    def _to_reference(self, secret_id: str) -> str:
        ref = f"secretsmanager://{secret_id}"
        if len(ref) > 255:
            raise SecretStoreError(
                "generated secretsmanager:// reference exceeds 255 characters"
            )
        return validation.validate_secret_reference(ref)

    def create(self, secret_value: str) -> str:
        if not isinstance(secret_value, str) or not secret_value:
            raise SecretStoreError("secret value must be a non-empty string")
        secret_name = f"{self._secret_prefix}{uuid4().hex}"
        kwargs: dict[str, Any] = {
            "Name": secret_name,
            "SecretString": secret_value,
        }
        if self._kms_key_id is not None:
            kwargs["KmsKeyId"] = self._kms_key_id
        try:
            self._client.create_secret(**kwargs)
        except Exception as exc:
            raise SecretStoreError(
                f"AWS Secrets Manager create failed: {_sanitise_aws_error(exc, secret_value)}"
            ) from None
        return self._to_reference(secret_name)

    def retrieve(self, reference: str) -> str:
        secret_id = parse_secretsmanager_reference(
            reference, expected_region=self._region_name
        )
        try:
            resp = self._client.get_secret_value(SecretId=secret_id)
        except Exception as exc:
            raise SecretStoreError(
                f"AWS Secrets Manager retrieve failed: {_sanitise_aws_error(exc)}"
            ) from None
        secret_value = resp.get("SecretString") if isinstance(resp, dict) else None
        if not isinstance(secret_value, str) or not secret_value:
            raise SecretStoreError(
                "AWS Secrets Manager returned empty or non-string SecretString"
            )
        return secret_value

    def rotate(self, reference: str, new_secret_value: str) -> str:
        if not isinstance(new_secret_value, str) or not new_secret_value:
            raise SecretStoreError("new secret value must be a non-empty string")
        secret_id = parse_secretsmanager_reference(
            reference, expected_region=self._region_name
        )
        try:
            self._client.put_secret_value(
                SecretId=secret_id, SecretString=new_secret_value
            )
        except Exception as exc:
            raise SecretStoreError(
                f"AWS Secrets Manager rotate failed: {_sanitise_aws_error(exc, new_secret_value)}"
            ) from None
        return self._to_reference(secret_id)

    def __repr__(self) -> str:
        kms = "<configured>" if self._kms_key_id else "<default>"
        return (
            f"AwsSecretsManagerStore(region_name={self._region_name!r}, "
            f"secret_prefix={self._secret_prefix!r}, kms_key_id={kms})"
        )


def build_secret_store(
    environment: str | None = None,
    *,
    file_dir: Path | str | None = None,
    aws_client: Any | None = None,
) -> SecretStore:
    """Fail-closed SecretStore factory (D-04, OQ-014).

    Production and staging environments NEVER silently fall back to
    ``FileSecretStore``. They require explicit ``ERASYNTECH_SECRET_BACKEND``
    configuration set to either:

    - ``environment``: read-only ``EnvironmentSecretStore`` resolving only
      ``env://VARIABLE_NAME`` references (no AWS credentials required).
    - ``secretsmanager``: ``AwsSecretsManagerStore`` (requires explicit
      ``ERASYNTECH_AWS_REGION``).

    ``file`` is available outside production/staging only. Unknown backend
    values are rejected fail-closed.
    """
    env_name = (environment or os.environ.get("ERASYNTECH_ENV", "development")).strip().lower()
    backend = os.environ.get("ERASYNTECH_SECRET_BACKEND", "").strip().lower()

    if env_name in {"production", "prod", "staging", "preview"}:
        if backend == "file":
            raise SecretStoreError(
                "FileSecretStore is prohibited in production/staging/preview environments (OQ-014)"
            )
        if backend == "environment":
            return EnvironmentSecretStore()
        if backend == "secretsmanager":
            aws_store = AwsSecretsManagerStore.from_env(client=aws_client)
            return SchemeRoutingSecretStore(aws_store=aws_store, _default_store=aws_store)
        raise SecretStoreError(
            "Production/staging/preview requires explicit ERASYNTECH_SECRET_BACKEND=environment "
            "or ERASYNTECH_SECRET_BACKEND=secretsmanager (OQ-014)"
        )

    if backend == "environment":
        return EnvironmentSecretStore()

    if backend == "secretsmanager":
        aws_store = AwsSecretsManagerStore.from_env(client=aws_client)
        return SchemeRoutingSecretStore(aws_store=aws_store, _default_store=aws_store)

    if backend not in {"", "file"}:
        raise SecretStoreError(
            f"Unsupported ERASYNTECH_SECRET_BACKEND value '{backend}' (OQ-014)"
        )

    def _make_file_store() -> FileSecretStore:
        raw_dir = file_dir
        if raw_dir is None:
            raw_dir = os.environ.get("ERASYNTECH_SECRET_FILE_DIR", "").strip()
            if not raw_dir:
                raise SecretStoreError(
                    "ERASYNTECH_SECRET_FILE_DIR is required for development FileSecretStore"
                )
        return FileSecretStore(raw_dir)

    return SchemeRoutingSecretStore(
        _file_factory=_make_file_store, _default_factory=_make_file_store
    )
