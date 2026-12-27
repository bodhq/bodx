"""diagnostika zdroju bez importu nebo sestaveni ciziho kodu."""

import shutil
from pathlib import Path
from typing import Any

from .build import missing_web_tools
from .modules import Module, Target
from .sandbox import check_runtime


def describe(
    module: Module, target: Target, version: str | None, order: list[str]
) -> dict[str, Any]:
    return {
        "id": module.id,
        "version": version,
        "core": target.version,
        "order": order,
        "requires": module.requires,
        "web": module.web.enabled,
        "tables": module.tables,
        "routers": module.routers,
        "hooks": module.api.hooks,
        "role_scope": module.api.role_scope,
        "role_contexts": module.role_contexts,
        "permissions": module.permissions,
        "roles": {name: role.model_dump() for name, role in module.roles.items()},
    }


def missing(folder: Path, module: Module, source: Path) -> list[str]:
    issues = []
    for tool in ["uv", "ssh-keygen"]:
        if shutil.which(tool) is None:
            issues.append(f"Doplňte {tool} do PATH.")
    if not (folder / "api").is_dir():
        issues.append("Vyberte zdrojový projekt s adresářem api.")
    if not (folder / "LICENSE").is_file():
        issues.append("Před sestavením doplňte LICENSE.")
    if module.web.enabled:
        if not source.is_dir():
            issues.append("Web vyžaduje zdrojový strom bodu místo release.json.")
        else:
            if shutil.which("node") is None:
                issues.append("Doplňte Node.js do PATH.")
            for tool in missing_web_tools(source):
                issues.append(f"V apps/web chybí nástroj {tool}.")
    try:
        check_runtime()
    except ValueError as error:
        issues.append(str(error))
    return issues
