"""kontrola balicku pred pridanim na sys.path, pouze standardni knihovna."""

import csv
import hashlib
import io
import json
import stat
from base64 import urlsafe_b64encode
from configparser import ConfigParser, Error
from email.parser import BytesHeaderParser
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, BadZipFile, ZipFile

from .files import MAX_DOCUMENT, unique_keys

MAX_BYTES = 8 * 1024 * 1024
MAX_MEMBERS = 512


class EntryPoints(ConfigParser):
    def optionxform(self, optionstr: str) -> str:
        return optionstr


def check_record(archive: ZipFile, record: str) -> None:
    remaining = set(archive.namelist())
    with (
        archive.open(record) as raw,
        io.TextIOWrapper(raw, encoding="utf-8", newline="") as stream,
    ):
        for path, digest, size in csv.reader(stream, strict=True):
            if path not in remaining:
                raise ValueError("Neznámý nebo opakovaný soubor v RECORD.")
            remaining.remove(path)
            if path == record:
                if digest or size:
                    raise ValueError("RECORD nemůže obsahovat vlastní otisk.")
                continue
            data = archive.read(path)
            expected = (
                urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
            )
            if digest != f"sha256={expected}" or size != str(len(data)):
                raise ValueError("Obsah balíčku neodpovídá RECORD.")
    if remaining:
        raise ValueError("V RECORD chybí soubory balíčku.")


def check_members(archive: ZipFile, namespace: str, info: str) -> None:
    members = archive.infolist()
    if len(members) > MAX_MEMBERS or sum(m.file_size for m in members) > MAX_BYTES:
        raise ValueError("Rozbalený modul přesahuje 512 souborů nebo 8 MiB.")
    seen = set()
    for member in members:
        path = member.filename
        parts = path.split("/")
        key = path.casefold()
        if (
            member.orig_filename != path
            or key in seen
            or len(parts) < 2
            or parts[0] not in {namespace, info}
            or any(part in {"", ".", ".."} for part in parts)
            or "\\" in path
            or ":" in path
            or key.endswith((".pth", ".so", ".dll", ".pyd", ".dylib", ".pyc"))
            or member.flag_bits & 1
            or member.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
            or stat.S_IFMT(member.external_attr >> 16) not in (0, stat.S_IFREG)
        ):
            raise ValueError("Nepovolená nebo nejednoznačná položka balíčku.")
        seen.add(key)
    archive.getinfo(f"{namespace}/__init__.py")
    archive.getinfo(f"{info}/WHEEL")
    check_record(archive, f"{info}/RECORD")


def validate_wheel(path: Path, manifest: dict[str, object], version: str) -> None:
    name = str(manifest["id"])
    namespace = f"bod_{name}"
    info = f"{namespace}-{version}.dist-info"
    if path.stat().st_size > MAX_BYTES:
        raise ValueError("Balíček přesahuje 8 MiB.")
    try:
        with ZipFile(path) as archive:
            check_members(archive, namespace, info)
            source = f"{namespace}/module.json"
            if archive.getinfo(source).file_size > MAX_DOCUMENT:
                raise ValueError("Manifest v balíčku je příliš velký.")
            actual = json.loads(
                archive.read(source).decode(), object_pairs_hook=unique_keys
            )
            if json.dumps(actual, sort_keys=True) != json.dumps(
                manifest, sort_keys=True
            ):
                raise ValueError("Manifest v balíčku neodpovídá zdrojům.")
            headers = BytesHeaderParser().parsebytes(archive.read(f"{info}/METADATA"))
            if headers.get_all("Name") != [f"bod-{name}"] or headers.get_all(
                "Version"
            ) != [version]:
                raise ValueError("Název nebo verze balíčku neodpovídá modulu.")
            entries = EntryPoints(interpolation=None)
            entries.read_string(archive.read(f"{info}/entry_points.txt").decode())
            if (
                entries.defaults()
                or entries.sections() != ["bod.modules"]
                or dict(entries["bod.modules"]) != {name: f"{namespace}:plugin"}
            ):
                raise ValueError("Balíček musí obsahovat jediný vstup svého modulu.")
    except (BadZipFile, KeyError, Error, csv.Error) as exc:
        raise ValueError("Neúplný nebo poškozený balíček modulu.") from exc
