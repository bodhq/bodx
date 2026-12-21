"""mistni index obsahuje jen overene popisy archivu bez radku csv"""

import json
from hashlib import sha256
from pathlib import Path

from .bundle import LICENSE, MAX_BUNDLE, Bundle, read
from .contract import Contract, encode, unique_keys

MAX_INDEX = 4 * 1024 * 1024
INDEX_FORMAT = 1
Identity = tuple[str, str]


class Registry:
    def __init__(self, contract: Contract) -> None:
        self.contract = contract
        self.entries: dict[Identity, dict[str, object]] = {}

    def add(self, path: Path) -> None:
        data = read(path, MAX_BUNDLE)
        profile = Bundle.inspect(self.contract, data).profile
        identity = (profile.id, profile.version)
        if identity in self.entries:
            raise ValueError(f"Opakované vydání {profile.id} {profile.version}.")
        if path.name != profile.filename:
            raise ValueError(f"Název archivu musí být {profile.filename}.")
        self.entries[identity] = {
            "profile": profile.model_dump(),
            "archive": path.name,
            "sha256": sha256(data).hexdigest(),
            "license": LICENSE,
            "status": "unreviewed",
        }

    def compare(self, path: Path) -> None:
        # predchozi snimek nesmi urcovat cesty ke cteni ani stav schvaleni
        old = json.loads(
            read(path, MAX_INDEX).decode("utf-8"), object_pairs_hook=unique_keys
        )
        if (
            not isinstance(old, dict)
            or set(old) != {"format", "entries"}
            or type(old["format"]) is not int
            or old["format"] != INDEX_FORMAT
            or not isinstance(old["entries"], list)
            or not old["entries"]
        ):
            raise ValueError("Neznámý formát předchozího indexu.")
        self.compare_entries(old["entries"])

    def compare_entries(self, previous: list[object]) -> None:
        seen = set()
        for entry in previous:
            if not isinstance(entry, dict) or not isinstance(
                entry.get("profile"), dict
            ):
                raise ValueError("Neplatná položka předchozího indexu.")
            profile = self.contract.validate(encode(entry["profile"]))
            key = (profile.id, profile.version)
            if key in seen or encode(self.entries.get(key)) != encode(entry):
                raise ValueError(
                    f"Vydání {profile.id} {profile.version} chybí nebo se změnilo."
                )
            seen.add(key)

    def records(self) -> list[dict[str, object]]:
        return [self.entries[key] for key in sorted(self.entries)]

    def build(self) -> bytes:
        data = encode({"format": INDEX_FORMAT, "entries": self.records()})
        if len(data) > MAX_INDEX:
            raise ValueError("Index překročil velikostní limit.")
        return data
