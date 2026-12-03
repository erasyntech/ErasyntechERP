"""Canonical module registry (FR-030).

The registry is seeded by migration 002 from the Task 4.1 catalog. It is
reference data: application code reads it but does not create module rows.
"""

from __future__ import annotations

from uuid import UUID

import psycopg

from . import validation
from .errors import NotFoundError
from .models import Module, coerce_uuid


class ModuleRegistryRepository:
    def __init__(self, connection: psycopg.Connection) -> None:
        self._conn = connection

    def find_by_code(self, module_code: object) -> Module | None:
        code = validation.validate_module_code(module_code)
        row = self._conn.execute(
            "select * from module_registry where module_code = %s", (code,)
        ).fetchone()
        return Module.from_row(row) if row is not None else None

    def get_by_code(self, module_code: object) -> Module:
        module = self.find_by_code(module_code)
        if module is None:
            raise NotFoundError(f"module '{module_code}' is not registered")
        return module

    def get(self, module_id: UUID | str) -> Module:
        identifier = coerce_uuid(module_id, "module_id")
        row = self._conn.execute(
            "select * from module_registry where module_id = %s", (identifier,)
        ).fetchone()
        if row is None:
            raise NotFoundError(f"module {identifier} is not registered")
        return Module.from_row(row)

    def list_all(self) -> list[Module]:
        rows = self._conn.execute(
            "select * from module_registry order by module_code"
        ).fetchall()
        return [Module.from_row(row) for row in rows]
