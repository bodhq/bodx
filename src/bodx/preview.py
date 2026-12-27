"""docasny webovy hostitel pro vlastni duveryhodnou agendu."""

import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from .build import missing_web_tools
from .files import encode, write
from .modules import Module
from .scenarios import scenario


def preview(folder: Path, module: Module, source: Path, port: int) -> None:
    if not module.web.enabled:
        raise ValueError("Modul nemá webovou část. Pro Python použijte bodx test.")
    if not 1024 <= port <= 65535:
        raise ValueError("Port musí být v rozsahu 1024 až 65535.")
    root = source.resolve()
    if not root.is_dir() or missing_web_tools(root):
        raise ValueError("Připravte zdrojový strom bodu včetně závislostí apps/web.")
    web = root / "apps/web/node_modules"
    with TemporaryDirectory(prefix="bodx-dev-") as directory:
        stage = Path(directory).resolve()
        shutil.copytree(
            Path(__file__).with_name("preview_web"), stage, dirs_exist_ok=True
        )
        (stage / "node_modules").symlink_to(web, target_is_directory=True)
        (stage / "agenda").symlink_to(
            (folder / "web/src").resolve(), target_is_directory=True
        )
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
