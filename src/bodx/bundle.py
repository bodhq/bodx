"""prace s obsahem balicku bez rozbalovani do souboroveho systemu"""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from .contract import Contract, Profile, encode
from .sample import Rows, generate, preview

PROFILE = "profile.json"
SAMPLE = "sample.csv"
LICENSE = "LICENSE"
EXPECTED = "expected.json"
INPUTS = (PROFILE, SAMPLE, LICENSE)
MAX_FILE = 128 * 1024
MAX_BUNDLE = 4 * MAX_FILE + 4096


def read(path: Path, limit: int = MAX_FILE) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Očekávám běžný soubor {path}.")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"Soubor {path} překročil limit {limit} bajtů.")
    return data


def write(path: Path, content: bytes) -> None:
    # pri kolizi nikdy neprepiseme uz vytvorene vydani
    with path.open("xb") as stream:
        stream.write(content)


@dataclass
class Bundle:
    profile: Profile
    rows: Rows
    files: dict[str, bytes]

    @classmethod
    def validate(cls, contract: Contract, files: dict[str, bytes]) -> "Bundle":
        profile = contract.validate(files[PROFILE])
        if not files[LICENSE].decode("utf-8").strip() or b"\x00" in files[LICENSE]:
            raise ValueError("Přiložte text licence v UTF-8.")
        rows = preview(contract, profile, files[SAMPLE])
        normalized = {
            PROFILE: encode(profile.model_dump()),
            LICENSE: files[LICENSE],
            SAMPLE: files[SAMPLE],
            EXPECTED: encode(rows),
        }
        if any(len(content) > MAX_FILE for content in normalized.values()):
            raise ValueError("Součást balíčku překročila velikostní limit.")
        return cls(profile, rows, normalized)

    @classmethod
    def create(
        cls, contract: Contract, identifier: str, folder: Path, license_file: Path
    ) -> "Bundle":
        profile = contract.template(identifier)
        bundle = cls.validate(
            contract,
            {
                PROFILE: encode(profile.model_dump()),
                LICENSE: read(license_file),
                SAMPLE: generate(contract, profile),
            },
        )
        folder.mkdir(parents=True)
        for name in INPUTS:
            write(folder / name, bundle.files[name])
        return bundle

    @classmethod
    def load(cls, contract: Contract, folder: Path) -> "Bundle":
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError("Zadejte adresář profilu.")
        if {path.name for path in folder.iterdir()} != set(INPUTS):
            raise ValueError(f"Adresář musí obsahovat jen {', '.join(INPUTS)}.")
        return cls.validate(contract, {name: read(folder / name) for name in INPUTS})

    def archive(self) -> bytes:
        stream = BytesIO()
        with ZipFile(stream, "w") as archive:
            for name, content in sorted(self.files.items()):
                # pevny cas a prava zachovaji stejny vysledek na ruznych pocitacich
                info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, content)
        return stream.getvalue()

    @classmethod
    def inspect(cls, contract: Contract, data: bytes) -> "Bundle":
        with ZipFile(BytesIO(data)) as archive:
            if sorted(archive.namelist()) != sorted((*INPUTS, EXPECTED)):
                raise ValueError("Neplatný seznam souborů v archivu.")
            for item in archive.infolist():
                if (
                    item.file_size > MAX_FILE
                    or item.compress_size != item.file_size
                    or item.compress_type != ZIP_STORED
                    or item.flag_bits != 0
                ):
                    raise ValueError("Nepodporovaný formát položky archivu.")
            bundle = cls.validate(contract, {key: archive.read(key) for key in INPUTS})
        if data != bundle.archive():
            raise ValueError("Archiv neodpovídá reprodukovatelnému sestavení.")
        return bundle
