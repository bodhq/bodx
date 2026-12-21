"""zalozeni samostatneho modulu ze sablon dodavanych s bodx"""

import json
from pathlib import Path
from string import Template

from pydantic import TypeAdapter

from .files import encode, read, write
from .modules import Label, Module, Target, Version

TEMPLATES = Path(__file__).with_name("templates")


def create(
    folder: Path,
    module: Module,
    target: Target,
    version: str,
    english_title: str | None,
    license_path: Path | None,
) -> None:
    version = TypeAdapter(Version).validate_python(version, strict=True)
    english = TypeAdapter(Label).validate_python(
        module.title if english_title is None else english_title, strict=True
    )
    values = {
        "id": module.id,
        "title": json.dumps(module.title, ensure_ascii=False),
        "english_title": json.dumps(english, ensure_ascii=False),
        "core": target.version,
        "version": version,
    }
    files = {Path("module.json"): encode(module.document())}
    if license_path:
        license_data = read(license_path)
        if not license_data.decode("utf-8").strip():
            raise ValueError("Licence je prázdná.")
        files[Path("LICENSE")] = license_data

    if module.web.enabled:
        files[Path("web/package.json")] = encode(
            {
                "name": f"@bod/{module.id}",
                "version": version,
                "private": True,
                "type": "module",
                "exports": {".": "./src/public.ts"},
                "peerDependencies": {
                    "@bod/core": target.version,
                    "react": "*",
                    "react-dom": "*",
                    "lucide-react": "*",
                },
            }
        )

    for source in sorted(TEMPLATES.rglob("*.tmpl")):
        path = source.relative_to(TEMPLATES).with_suffix("")
        if path.parts[0] == "web" and not module.web.enabled:
            continue
        if path == Path("gitignore"):
            path = Path(".gitignore")
        if path == Path("api/plugin.py"):
            path = Path("api", f"bod_{module.id}", "__init__.py")
        template = Template(source.read_text(encoding="utf-8"))
        files[path] = template.substitute(values).encode()

    if Path("api/pyproject.toml") not in files:
        raise ValueError("Chybí šablony modulu. Ověřte instalaci bodx.")

    # obsah pripravime predem, do existujiciho adresare nezapisujeme
    folder.mkdir(parents=True)
    for path, data in files.items():
        write(folder / path, data)
