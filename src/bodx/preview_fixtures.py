"""Datové odpovědi pro náhled bez připojení ke školnímu API."""

from pathlib import Path
from typing import Any

from .files import load
from .modules import Module


def fixtures(folder: Path, module: Module, root: Path) -> dict[str, Any]:
    preview = folder / "preview"
    source = preview / "api.json"
    if preview.is_symlink() or source.is_symlink():
        raise ValueError("Ukázková data nesmějí být symbolický odkaz.")
    if not source.exists():
        return {"permissions": [], "get": {}, "post": {}}
    data = load(source)
    grants = data.get("permissions", [])
    routes = data.get("get")
    if (
        data.get("format") != 1
        or not isinstance(routes, dict)
        or not isinstance(grants, list)
    ):
        raise ValueError("Očekávám preview/api.json ve formátu 1.")
    allowed = set()
    for dependency in module.requires:
        path = root / "modules" / dependency / "module.json"
        if path.is_file():
            allowed.update(load(path).get("permissions", {}))
    if any(not isinstance(key, str) or key not in allowed for key in grants):
        raise ValueError("Simulovaná oprávnění musí patřit deklarované závislosti.")
    for path_key, responses in routes.items():
        if not path_key.startswith(f"/api/v1/{module.id}/") or not isinstance(
            responses, list
        ):
            raise ValueError(
                "Uveďte cestu GET vlastního modulu a pole odpovědí podle škol."
            )
    writes = data.get("post", {})
    if not isinstance(writes, dict):
        raise ValueError("Očekávám přehled odpovědí POST.")
    for key, entries in writes.items():
        if (
            key not in routes
            or not isinstance(entries, list)
            or len(entries) > len(routes[key])
            or any(
                not isinstance(item, dict) or set(item) != {"reply", "next"}
                for item in entries
            )
        ):
            raise ValueError(
                "POST vyžaduje odpovídající GET, reply a next pro danou školu."
            )
    return {"permissions": grants, "get": routes, "post": writes}
