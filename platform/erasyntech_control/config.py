"""Control database configuration.

Credentials are supplied by the environment and are never embedded in source
or configuration files (ADR-002 §5, DR-013).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

import psycopg
from psycopg.rows import dict_row

from .errors import ControlDatabaseError

DEFAULT_DSN_VARIABLE = "ERASYNTECH_CONTROL_DSN"


@dataclass(frozen=True, slots=True)
class ControlDatabaseConfig:
    """Connection settings for the central SaaS control database."""

    dsn: str = field(repr=False)
    connect_timeout: int = 10

    @classmethod
    def from_env(
        cls, variable: str = DEFAULT_DSN_VARIABLE, *, connect_timeout: int = 10
    ) -> "ControlDatabaseConfig":
        dsn = os.environ.get(variable, "").strip()
        if not dsn:
            raise ControlDatabaseError(
                f"environment variable {variable} is not set; it must contain "
                "the control database connection string"
            )
        return cls(dsn=dsn, connect_timeout=connect_timeout)

    def connect(self, *, autocommit: bool = False, **kwargs: Any) -> psycopg.Connection:
        if autocommit and "autocommit" in kwargs:
            raise TypeError("autocommit was provided twice")
        options: dict[str, Any] = {
            "autocommit": autocommit,
            "application_name": "erasyntech-control",
            "connect_timeout": self.connect_timeout,
            "row_factory": dict_row,
        }
        options.update(kwargs)
        return psycopg.connect(self.dsn, **options)

    def __repr__(self) -> str:
        return (
            f"ControlDatabaseConfig(dsn='<redacted>', "
            f"connect_timeout={self.connect_timeout})"
        )
