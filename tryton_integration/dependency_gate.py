"""Fail-closed dependency, version, and entitlement gate for Tryton 8.0 LTS modules."""

from __future__ import annotations

import configparser
import hashlib
import importlib.metadata as importlib_metadata
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Any, Iterable, Protocol
from uuid import UUID


APPROVED_TRYTON_SERIES = "8.0"

# Canonical Phase 3 Core ERP modules (excludes Phase 4 sale/purchase/production/project/timesheet)
PHASE3_CORE_MODULES: tuple[str, ...] = (
    "ir",
    "res",
    "user_role",
    "country",
    "currency",
    "party",
    "bank",
    "company",
    "product",
    "account",
    "account_product",
    "account_payment",
    "stock",
    "stock_lot",
    "account_invoice",
    "account_invoice_stock",
    "account_stock_continental",
)

# Canonical Phase 4 Business Operations modules (builds on PHASE3_CORE_MODULES)
PHASE4_OPERATIONS_MODULES: tuple[str, ...] = (
    "sale",
    "purchase",
    "production",
    "production_routing",
    "production_work",
    "company_work_time",
    "timesheet",
    "project",
    "attendance",
)

PHASE3_AND_4_MODULES: tuple[str, ...] = (
    PHASE3_CORE_MODULES + PHASE4_OPERATIONS_MODULES
)

# Map Tryton technical modules to canonical Erasyntech MOD-IDs where applicable.
# Platform foundation modules (ir, res) and referential prerequisites (country,
# currency, party, company, bank, company_work_time) are required core prerequisites.
MODULE_TO_MOD_ID: dict[str, str] = {
    "user_role": "MOD-18",
    "product": "MOD-05",
    "account": "MOD-01",
    "account_product": "MOD-01",
    "account_payment": "MOD-01",
    "account_invoice": "MOD-01",
    "account_invoice_stock": "MOD-01",
    "stock": "MOD-04",
    "stock_lot": "MOD-04",
    "account_stock_continental": "MOD-04",
    "sale": "MOD-02",
    "purchase": "MOD-03",
    "production": "MOD-13",
    "production_routing": "MOD-13",
    "production_work": "MOD-13",
    "project": "MOD-11",
    "timesheet": "MOD-12",
    "attendance": "MOD-08",
    "inqilab_asset": "MOD-21",
}


class DependencyGateError(RuntimeError):
    """Raised when module metadata, version, DAG, or entitlement checks fail closed."""


@dataclass(frozen=True, slots=True)
class TrytonModuleMetadata:
    module: str
    package: str
    package_version: str
    cfg_version: str
    cfg_sha256: str
    depends: tuple[str, ...]
    extras_depend: tuple[str, ...]


class EntitlementDecisionLike(Protocol):
    allowed: bool
    reason: object


class EntitlementEvaluatorLike(Protocol):
    def evaluate(
        self, tenant_id: UUID | str, module_code: object
    ) -> EntitlementDecisionLike: ...


def discover_installed_tryton_modules() -> dict[str, TrytonModuleMetadata]:
    """Read actual tryton.cfg metadata from installed packages in the active Python env.

    Discovers modules from two sources:
    1. Core modules found via site-packages/trytond/modules/ directory scan.
    2. Custom/editable modules found via distribution metadata and tryton.cfg
       location resolution (handles tryton-modules/<name>/<name>/tryton.cfg pattern).

    Returns a dict mapping module names to TrytonModuleMetadata, including
    only modules whose actual tryton.cfg file exists.
    """
    site_packages = next(
        Path(p) for p in sys.path if p.endswith("site-packages") and Path(p).exists()
    )
    modules_dir = site_packages / "trytond" / "modules"
    cfg_files: dict[str, Path] = {
        "ir": site_packages / "trytond" / "ir" / "tryton.cfg",
        "res": site_packages / "trytond" / "res" / "tryton.cfg",
    }
    if modules_dir.exists():
        for child in sorted(modules_dir.iterdir()):
            cfg = child / "tryton.cfg"
            if child.is_dir() and cfg.exists():
                cfg_files[child.name] = cfg

    dist_map: dict[str, tuple[str, str]] = {}
    dist_objects: dict[str, Any] = {}
    for dist in importlib_metadata.distributions():
        name = dist.metadata["Name"]
        if name == "trytond":
            dist_map["ir"] = (name, dist.version)
            dist_map["res"] = (name, dist.version)
            dist_objects["ir"] = dist
            dist_objects["res"] = dist
        elif name.startswith("trytond_"):
            mod_name = name[len("trytond_"):]
            dist_map[mod_name] = (name, dist.version)
            dist_objects[mod_name] = dist
        elif name.startswith("trytond-"):
            mod_name = name[len("trytond-"):].replace("-", "_")
            dist_map[mod_name] = (name, dist.version)
            dist_objects[mod_name] = dist

    # Also include tryton.cfg from custom modules installed via editable installs.
    # These modules have their tryton.cfg at tryton-modules/<mod_name>/<mod_name>/tryton.cfg,
    # not in site-packages/trytond/modules/. We locate it via the distribution's
    # installed location and add it to cfg_files if it exists.
    for mod_name, dist in dist_objects.items():
        if mod_name in ("ir", "res"):
            continue
        if mod_name in cfg_files:
            continue  # Already discovered via filesystem scan
        # Check for editable install pattern: tryton-modules/<mod_name>/<mod_name>/tryton.cfg
        # This covers tryton-modules/inqilab_asset/inqilab_asset/tryton.cfg
        cfg_patterns = [
            Path("tryton-modules") / mod_name / mod_name / "tryton.cfg",
            # Also check the distribution's .dist-info parent directory
            Path(dist._path).parent / mod_name / "tryton.cfg",
        ]
        for cfg_path in cfg_patterns:
            if cfg_path.exists():
                cfg_files[mod_name] = cfg_path
                break

    result: dict[str, TrytonModuleMetadata] = {}
    for mod_name, cfg_path in sorted(cfg_files.items()):
        if not cfg_path.exists():
            continue
        raw = cfg_path.read_bytes()
        sha256 = hashlib.sha256(raw).hexdigest()
        parser = configparser.ConfigParser()
        parser.read_string(raw.decode("utf-8"))
        cfg_version = parser.get("tryton", "version", fallback="")
        depends = tuple(
            d.strip()
            for d in parser.get("tryton", "depends", fallback="").splitlines()
            if d.strip()
        )
        extras = tuple(
            d.strip()
            for d in parser.get("tryton", "extras_depend", fallback="").splitlines()
            if d.strip()
        )
        pkg_name, pkg_version = dist_map.get(mod_name, ("unknown", cfg_version))
        result[mod_name] = TrytonModuleMetadata(
            module=mod_name,
            package=pkg_name,
            package_version=pkg_version,
            cfg_version=cfg_version,
            cfg_sha256=sha256,
            depends=depends,
            extras_depend=extras,
        )
    return result


def resolve_activation_order(
    target_modules: Iterable[str],
    catalog: dict[str, TrytonModuleMetadata],
    *,
    required_series: str = APPROVED_TRYTON_SERIES,
) -> list[str]:
    """Validate packages, versions, mandatory dependencies, and return cycle-free order."""
    targets = list(dict.fromkeys(target_modules))
    if not targets:
        raise DependencyGateError("No target modules supplied for activation")

    for mod in targets:
        if mod not in catalog:
            raise DependencyGateError(f"Required Tryton module is not installed: {mod!r}")
        meta = catalog[mod]
        if not meta.package_version.startswith(f"{required_series}."):
            raise DependencyGateError(
                f"Incompatible Tryton version for {mod!r}: {meta.package_version!r} "
                f"(expected {required_series}.*)"
            )

    target_set = set(targets)
    in_degree = {m: 0 for m in targets}
    adj: dict[str, list[str]] = defaultdict(list)

    for mod in targets:
        for dep in catalog[mod].depends:
            if dep not in target_set:
                raise DependencyGateError(
                    f"Missing mandatory dependency {dep!r} required by {mod!r}"
                )
            adj[dep].append(mod)
            in_degree[mod] += 1

    queue = deque(sorted(m for m, deg in in_degree.items() if deg == 0))
    ordered: list[str] = []
    while queue:
        curr = queue.popleft()
        ordered.append(curr)
        for nxt in sorted(adj[curr]):
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    if len(ordered) != len(targets):
        raise DependencyGateError(
            "Circular dependency detected in Tryton module graph"
        )
    return ordered


def verify_tenant_entitlements_fail_closed(
    tenant_id: UUID | str,
    target_modules: Iterable[str],
    evaluator: EntitlementEvaluatorLike,
) -> None:
    """Ensure every mapped MOD-ID for the requested modules is explicitly allowed."""
    required_mod_ids = sorted(
        {
            MODULE_TO_MOD_ID[m]
            for m in target_modules
            if m in MODULE_TO_MOD_ID and MODULE_TO_MOD_ID[m] != "MOD-18"
        }
    )
    for mod_code in required_mod_ids:
        decision = evaluator.evaluate(tenant_id, mod_code)
        if not decision.allowed:
            raise DependencyGateError(
                f"Activation denied for tenant {tenant_id} on {mod_code}: {decision.reason}"
            )
