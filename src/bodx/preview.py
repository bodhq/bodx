"""docasny webovy hostitel pro vlastni duveryhodnou agendu."""

import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from .build import missing_web_tools
from .files import encode, load, write
from .modules import Module
from .preview_fixtures import fixtures
from .scenarios import scenario


def preview(folder: Path, module: Module, source: Path, port: int) -> None:
    if not module.web.enabled:
        raise ValueError("Modul nemá webovou část. Pro Python použijte bodx test.")
    if not 1024 <= port <= 65535:
        raise ValueError("Port musí být v rozsahu 1024 až 65535.")
    root = source.resolve()
    if not root.is_dir() or missing_web_tools(root):
        raise ValueError("Připravte zdrojový strom bodu včetně závislostí apps/web.")
    package = preview_contract(root)
    web = root / "apps/web/node_modules"
    with TemporaryDirectory(prefix="bodx-dev-") as directory:
        stage = Path(directory).resolve()
        shutil.copytree(
            Path(__file__).with_name("preview_web"), stage, dirs_exist_ok=True
        )
        # kopirujeme jen verejne soubory deklarovane hostitelem
        public = root / "apps/web/public"
        for name in package.get("bodPreview", {}).get("assets", []):
            if not isinstance(name, str) or not name.isidentifier():
                raise ValueError("Neplatný adresář veřejných souborů náhledu.")
            source_dir = public / name
            if not source_dir.is_dir() or source_dir.is_symlink():
                raise ValueError(f"Chybí adresář veřejných souborů {name}.")
            for item in source_dir.rglob("*"):
                if item.is_symlink():
                    raise ValueError(
                        "Veřejné soubory nesmí obsahovat symbolické odkazy."
                    )
                if item.is_file() and item.suffix.lower() in {
                    ".svg",
                    ".png",
                    ".ico",
                    ".ttf",
                    ".woff",
                    ".woff2",
                    ".webp",
                }:
                    destination = stage / "public" / item.relative_to(public)
                    destination.parent.mkdir(exist_ok=True, parents=True)
                    shutil.copyfile(item, destination)
        (stage / "node_modules").symlink_to(web, target_is_directory=True)
        (stage / "agenda").symlink_to(
            (folder / "web/src").resolve(), target_is_directory=True
        )
        write(stage / "fixtures.json", encode(fixtures(folder, module, root)))
        write(stage / "scenario.json", encode(scenario()))
        write(stage / "manifest.json", encode(module.document()))
        env = {
            k: os.environ[k]
            for k in ("PATH", "LANG", "TERM", "SYSTEMROOT")
            if k in os.environ
        }
        env.update(HOME=str(stage), TMPDIR=str(stage), BOD_ROOT=str(root))
        print(
            f"Vývojový náhled na http://127.0.0.1:{port} s fiktivními daty.", flush=True
        )
        try:
            subprocess.run(
                [
                    web / ".bin/vite",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                    "--strictPort",
                ],
                cwd=stage,
                env=env,
                check=True,
            )
        except KeyboardInterrupt:
            print("Náhled byl ukončen.")


def preview_contract(root: Path) -> dict[str, Any]:
    core = root / "packages/core-web"
    if not (core / "package.json").is_file():
        raise ValueError("Chybí zdrojový strom @bod/core.")
    package = load(core / "package.json")
    exports = package.get("exports", {})
    entry = exports.get("./preview-v1") if isinstance(exports, dict) else None
    if not isinstance(entry, str) or not (core / entry).is_file():
        raise ValueError(
            "Vybraný bod neposkytuje @bod/core/preview-v1. "
            "Zvolte přes --against pracovní kopii s podporou náhledu."
        )
    return package
