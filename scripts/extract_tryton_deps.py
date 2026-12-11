"""Extract verified tryton.cfg metadata and compute cycle-free activation DAG."""

from __future__ import annotations

import configparser
import hashlib
import importlib.metadata as importlib_metadata
import json
from collections import defaultdict, deque
from pathlib import Path
import sys


def main() -> int:
    site_packages = next(
        Path(p) for p in sys.path if p.endswith("site-packages") and Path(p).exists()
    )
    modules_dir = site_packages / "trytond" / "modules"
    builtin_dirs = {
        "ir": site_packages / "trytond" / "ir" / "tryton.cfg",
        "res": site_packages / "trytond" / "res" / "tryton.cfg",
    }

    # Map module_name -> distribution info
    dist_map: dict[str, tuple[str, str]] = {}
    for dist in importlib_metadata.distributions():
        name = dist.metadata["Name"]
        if name == "trytond":
            dist_map["ir"] = (name, dist.version)
            dist_map["res"] = (name, dist.version)
        elif name.startswith("trytond_"):
            mod_name = name[len("trytond_") :]
            dist_map[mod_name] = (name, dist.version)
        elif name.startswith("trytond-"):
            mod_name = name[len("trytond-") :].replace("-", "_")
            dist_map[mod_name] = (name, dist.version)

    cfg_files: dict[str, Path] = dict(builtin_dirs)
    if modules_dir.exists():
        for child in sorted(modules_dir.iterdir()):
            cfg = child / "tryton.cfg"
            if child.is_dir() and cfg.exists():
                cfg_files[child.name] = cfg

    records = []
    graph_deps: dict[str, list[str]] = {}
    for mod_name, cfg_path in sorted(cfg_files.items()):
        raw = cfg_path.read_bytes()
        sha256 = hashlib.sha256(raw).hexdigest()
        parser = configparser.ConfigParser()
        parser.read_string(raw.decode("utf-8"))
        version = parser.get("tryton", "version", fallback="")
        depends = [
            d.strip()
            for d in parser.get("tryton", "depends", fallback="").splitlines()
            if d.strip()
        ]
        extras_depend = [
            d.strip()
            for d in parser.get("tryton", "extras_depend", fallback="").splitlines()
            if d.strip()
        ]
        pkg_name, pkg_version = dist_map.get(mod_name, ("unknown", version))
        records.append(
            {
                "module": mod_name,
                "package": pkg_name,
                "package_version": pkg_version,
                "cfg_version": version,
                "cfg_sha256": sha256,
                "depends": depends,
                "extras_depend": extras_depend,
            }
        )
        graph_deps[mod_name] = depends

    # Check missing mandatory dependencies
    missing = {}
    for mod, deps in graph_deps.items():
        absent = [d for d in deps if d not in graph_deps]
        if absent:
            missing[mod] = absent

    # Kahn's topological sort (prerequisite -> dependent)
    in_degree = {m: 0 for m in graph_deps}
    adj: dict[str, list[str]] = defaultdict(list)
    for mod, deps in graph_deps.items():
        for dep in deps:
            if dep in graph_deps:
                adj[dep].append(mod)
                in_degree[mod] += 1

    queue = deque(sorted(m for m, deg in in_degree.items() if deg == 0))
    topo_order: list[str] = []
    while queue:
        curr = queue.popleft()
        topo_order.append(curr)
        for nxt in sorted(adj[curr]):
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    has_cycle = len(topo_order) != len(graph_deps)

    output = {
        "python_version": sys.version.split()[0],
        "module_count": len(records),
        "missing_dependencies": missing,
        "has_cycle": has_cycle,
        "topological_order": topo_order,
        "modules": records,
    }
    print(json.dumps(output, indent=2))
    return 0 if (not missing and not has_cycle) else 1


if __name__ == "__main__":
    raise SystemExit(main())
