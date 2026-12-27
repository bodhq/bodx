"""sestaveni distribuce z presne verze zdroju a zamcenych zavislosti"""

import argparse
import hashlib
import os
import subprocess
import tarfile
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


def verify_templates(package: Path, wheel: Path, source: Path) -> None:
    # obsah vydani musi odpovidat zdrojum vcetne skrytych souboru sablon
    templates = {
        path.relative_to(package).as_posix(): path.read_bytes()
        for path in (package / "bodx/templates").rglob("*.tmpl")
    }
    preview = package / "bodx/preview_web"
    if not (preview / "main.tsx").is_file():
        raise ValueError("Chybí vstup vývojového náhledu.")
    templates.update(
        {
            path.relative_to(package).as_posix(): path.read_bytes()
            for path in preview.iterdir()
            if path.is_file() and not path.name.startswith(".")
        }
    )
    with ZipFile(wheel) as archive:
        files = [
            item
            for item in archive.infolist()
            if item.filename.endswith(".tmpl")
            or (not item.is_dir() and item.filename.startswith("bodx/preview_web/"))
        ]
        if (
            not templates
            or len(files) != len(templates)
            or {item.filename: archive.read(item) for item in files} != templates
        ):
            raise ValueError("Šablony ve wheelu neodpovídají zdrojům.")
    with tarfile.open(source) as bundle:
        prefix = source.name.removesuffix(".tar.gz") + "/src/"
        remaining = templates.copy()
        for member in bundle:
            if not member.name.endswith(".tmpl") and not (
                member.isfile() and member.name.startswith(prefix + "bodx/preview_web/")
            ):
                continue
            if not member.name.startswith(prefix):
                raise ValueError("Šablona leží mimo zdrojový balíček.")
            key = member.name.removeprefix(prefix)
            stream = bundle.extractfile(member) if member.isfile() else None
            if stream is None or stream.read() != remaining.pop(key, None):
                raise ValueError("Šablona ve zdrojovém archivu neodpovídá zdrojům.")
        if remaining:
            raise ValueError("Ve zdrojovém archivu chybí šablony.")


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

    verify_templates(ROOT / "src", wheel, source)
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
