"""Controlled schema migrations for the central SaaS control database.

Migrations are plain SQL files applied in filename order and recorded in a
ledger with a checksum, so an already-applied migration cannot be changed
silently (NFR-030: controlled migration procedures).
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import psycopg
from psycopg.rows import tuple_row

from .errors import ControlDatabaseError

MIGRATIONS_DIR = Path(__file__).resolve().parent / "sql"
_LEDGER_TABLE = "schema_migration"
_ADVISORY_LOCK_KEY = "erasyntech-control-migrations"


def _migration_files(directory: Path) -> list[Path]:
    if not directory.is_dir():
        raise ControlDatabaseError(f"migration directory does not exist: {directory}")
    files = sorted(directory.glob("*.sql"))
    if not files:
        raise ControlDatabaseError(f"no migrations found in {directory}")
    return files


def _checksum(path: Path) -> str:
    # Normalize CRLF -> LF so checksums match identically across Windows and Linux checkouts.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def apply_migrations(
    connection: psycopg.Connection, directory: Path | None = None
) -> list[str]:
    """Apply pending migrations and return the versions applied.

    Safe to call repeatedly: applied versions are skipped, and a changed
    already-applied migration raises :class:`ControlDatabaseError`.
    """

    migrations = _migration_files(directory or MIGRATIONS_DIR)

    with connection.transaction():
        connection.execute(
            "select pg_advisory_xact_lock(hashtext(%s))", (_ADVISORY_LOCK_KEY,)
        )
        connection.execute(
            f"""
            create table if not exists {_LEDGER_TABLE} (
                version text primary key,
                checksum text not null,
                applied_at timestamptz not null default now()
            )
            """
        )

        with connection.cursor(row_factory=tuple_row) as cursor:
            cursor.execute(f"select version, checksum from {_LEDGER_TABLE}")
            applied = {row[0]: row[1] for row in cursor.fetchall()}

        newly_applied: list[str] = []
        for path in migrations:
            version = path.stem
            checksum = _checksum(path)
            if version in applied:
                if applied[version] != checksum:
                    raise ControlDatabaseError(
                        f"migration '{version}' was modified after it was applied"
                    )
                continue
            connection.execute(path.read_text(encoding="utf-8"))
            connection.execute(
                f"insert into {_LEDGER_TABLE} (version, checksum) values (%s, %s)",
                (version, checksum),
            )
            newly_applied.append(version)

    return newly_applied
