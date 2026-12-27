"""spusteni autorskych testu v samostatnem procesu bez instalace modulu."""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from .build import build, build_wheel
from .files import encode, write
from .modules import Module
from .scenarios import scenario


def run_tests(
    folder: Path, module: Module, version: str, debug: bool, match: str | None
) -> None:
    folder = folder.resolve()
    if not (folder / "LICENSE").is_file():
        raise ValueError("Pro sestavení testovaného balíčku doplňte LICENSE.")
    with TemporaryDirectory(prefix="bodx-test-") as directory:
        work = Path(directory)
        env = environment(work)
        cache = subprocess.check_output(["uv", "cache", "dir"], text=True).strip()
        wheel = build_wheel(folder, module, work, env={**env, "UV_CACHE_DIR": cache})
        execute(folder, version, wheel, work, debug, match)


def verify(folder: Path, module: Module, version: str, source: Path) -> None:
    with TemporaryDirectory(prefix="bodx-verify-") as directory:
        work = Path(directory)
        out = work / "output"
        build(folder, module, source, out)
        (wheel,) = out.glob("*.whl")
        execute(folder.resolve(), version, wheel, work, False, None)


def environment(work: Path) -> dict[str, str]:
    # omezime predavani prostredi, vlastni kod stale bezi s pravy autora
    env = {
        k: os.environ[k]
        for k in ("PATH", "LANG", "TERM", "SYSTEMROOT")
        if k in os.environ
    }
    env.update(HOME=str(work), TMPDIR=str(work))
    return env


def execute(
    folder: Path, version: str, wheel: Path, work: Path, debug: bool, match: str | None
) -> None:
    env = environment(work)
    fixtures = work / "schools.json"
    write(fixtures, encode(scenario()))
    env["BODX_SCENARIO"] = str(fixtures)
    subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            "-m",
            "bodx.runner",
            str(wheel),
            str(folder),
            version,
            *(["--debug"] if debug else []),
            *([f"--match={match}"] if match is not None else []),
        ],
        cwd=work,
        env=env,
        check=True,
    )
