"""sestaveni distribuce z presne verze zdroju a zamcenych zavislosti"""

import argparse
import hashlib
import os
import subprocess
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def run(*args: str | Path, environment: Path | None = None) -> None:
    env = os.environ.copy()
    if environment:
        env.pop("VIRTUAL_ENV", None)
        env["UV_PROJECT_ENVIRONMENT"] = str(environment)
    subprocess.run(args, cwd=ROOT, env=env, check=True)


def distribute(out: Path, tag: str | None) -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    version = project["version"]
    if tag and tag != f"v{version}":
        raise ValueError(f"Značka neodpovídá verzi v pyproject.toml ({version}).")
    out.mkdir(parents=True)
    run("uv", "build", "--no-sources", "--out-dir", out)
    name = project["name"].replace("-", "_")
    wheel = out / f"{name}-{version}-py3-none-any.whl"
    source = out / f"{name}-{version}.tar.gz"
    schema = out / "release.schema.json"
    lock = out / "uv.lock"
    lock.write_bytes((ROOT / "uv.lock").read_bytes())

    # porovname obsah skutecneho wheelu s uplnou sadou sablon
    package = ROOT / "src"
    with ZipFile(wheel) as archive:
        templates = {
            p.relative_to(package).as_posix()
            for p in (package / "bodx/templates").rglob("*.tmpl")
        }
        if not templates or not templates.issubset(archive.namelist()):
            raise ValueError("V distribučním balíčku chybí šablony.")
    with TemporaryDirectory(prefix="bodx-wheel-") as directory:
        venv = Path(directory) / "venv"
        python = venv / "bin/python"
        run("uv", "sync", "--locked", "--no-install-project", environment=venv)
        run("uv", "pip", "install", "--no-deps", "--python", python, wheel)
        run("uv", "pip", "check", "--python", python)
        with schema.open("xb") as stream:
            subprocess.run(
                [venv / "bin/bodx", "schema"], cwd=directory, stdout=stream, check=True
            )
    with (out / "SHA256SUMS").open("x", encoding="utf-8") as file:
        for path in (wheel, source, schema, lock):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            print(f"{digest}  {path.name}", file=file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Připravit distribuci bodx.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--tag")
    args = parser.parse_args()
    try:
        distribute(args.out.resolve(), args.tag)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
