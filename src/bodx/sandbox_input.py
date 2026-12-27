"""omezena kopie vstupu pro beh bez pripojenych adresaru hostitele."""

import io
import os
import stat
import tomllib
from importlib.metadata import distribution
from pathlib import Path
from zipfile import ZipFile

from .files import encode
from .modules import Module
from .scenarios import scenario
from .wheel import MAX_BYTES as MAX_SOURCE
from .wheel import MAX_MEMBERS as MAX_FILES

TOOLS = (
    "hatchling",
    "packaging",
    "pathspec",
    "pluggy",
    "tomlkit",
    "trove-classifiers",
    "bod-module-kit",
)


def source_file(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError("Vstup musí být běžný soubor bez odkazu.")
    with os.fdopen(
        os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb"
    ) as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("Odkazy a zvláštní soubory nelze předat.")
        data = stream.read(MAX_SOURCE + 1)
    if len(data) > MAX_SOURCE:
        raise ValueError("Soubor je větší než 8 MiB.")
    return data


def sources(folder: Path, module: Module, version: str) -> dict[str, bytes]:
    if folder.is_symlink() or (folder / "api").is_symlink():
        raise ValueError("Adresář modulu ani api nesmí být odkaz.")
    project = source_file(folder / "api/pyproject.toml")
    config = tomllib.loads(project.decode())
    if (
        config["build-system"]
        != {"build-backend": "hatchling.build", "requires": ["hatchling==1.33.0"]}
        or config["project"]["version"] != version
    ):
        raise ValueError("Izolované sestavení vyžaduje verzi a Hatchling ze šablony.")
    data = {
        "module.json": encode(module.document()),
        "LICENSE": source_file(folder / "LICENSE"),
        "api/pyproject.toml": project,
    }
    if not data["LICENSE"].decode().strip():
        raise ValueError("Chybí obsah licence.")
    total = sum(map(len, data.values()))
    count = 0
    package = folder / "api" / f"bod_{module.id}"
    resources = config.get("tool", {}).get("bodx", {}).get("test-data", [])
    if not isinstance(resources, list) or not all(
        isinstance(item, str) and item.endswith(".json") for item in resources
    ):
        raise ValueError("Testovací podklady musí být seznam cest k JSON.")
    remaining = set(resources)
    pending = [folder / "tests", package]
    while pending:
        parent = pending.pop()
        if parent.is_symlink() or not parent.is_dir():
            raise ValueError("Chybí adresář zdrojů či testů nebo je odkazem.")
        for path in parent.iterdir():
            count += 1
            if count > MAX_FILES or len(path.relative_to(folder).parts) > 20:
                raise ValueError("Příliš mnoho položek nebo úrovní zdrojů.")
            if path.is_symlink():
                raise ValueError("Zdrojový strom obsahuje odkaz.")
            if path.name.startswith(".") or path.name == "__pycache__":
                continue
            if path.is_dir():
                pending.append(path)
            else:
                if path.suffix != ".py":
                    if not path.is_relative_to(package):
                        continue
                    relative = path.relative_to(package).as_posix()
                    if relative not in remaining:
                        continue
                    remaining.remove(relative)
                content = source_file(path)
                total += len(content)
                if total > MAX_SOURCE:
                    raise ValueError("Zdrojové soubory překročily 8 MiB.")
                data[path.relative_to(folder).as_posix()] = content
    if remaining:
        raise ValueError("Chybí deklarovaný JSON v balíčku modulu.")
    return data


def payload(folder: Path, module: Module, version: str, match: str | None) -> bytes:
    files = sources(folder, module, version)
    stream = io.BytesIO()
    with ZipFile(stream, "w") as archive:
        for name, content in files.items():
            archive.writestr("source/" + name, content)
        archive.writestr("schools.json", encode(scenario()))
        archive.writestr("options.json", encode({"version": version, "match": match}))
        add_tools(archive, TOOLS)
    return stream.getvalue()


def wheel_payload(
    module: Module, version: str, wheel: bytes, request: bytes | None = None
) -> bytes:
    if not 0 < len(wheel) <= MAX_SOURCE:
        raise ValueError("Balíček pro kontrolu musí mít nejvýše 8 MiB.")
    # archiv autora zustava nepruhledny az do spusteni v kontejneru
    stream = io.BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("source/module.json", encode(module.document()))
        archive.writestr(
            "options.json", encode({"version": version, "registration_only": True})
        )
        if request is not None:
            archive.writestr("request.json", request)
        archive.writestr("module.whl", wheel)
        add_tools(archive, ("bod-module-kit",))
    return stream.getvalue()


def add_tools(archive: ZipFile, tools: tuple[str, ...]) -> None:
    # preneseme pouze kod duveryhodnych nastroju, zadne nastaveni nebo cesty uv
    for package in tools:
        dist = distribution(package)
        for item in dist.files or []:
            if item.parts[0] != package.replace("-", "_") and not (
                item.parts[0].endswith(".dist-info")
                and item.name in {"METADATA", "entry_points.txt"}
            ):
                continue
            if item.suffix in {".py", ".txt"} or item.name == "METADATA":
                archive.writestr("tools/" + item.as_posix(), item.read_binary())
    archive.writestr("tools/bodx/__init__.py", b"")
    for name in ("files.py", "runner.py", "wheel.py", "sandbox_worker.py"):
        archive.writestr(
            "tools/bodx/" + name, Path(__file__).with_name(name).read_bytes()
        )
