"""cteni a zapis metadat bez spousteni kodu modulu"""

import json
from pathlib import Path
from typing import Any

MAX_DOCUMENT = 256 * 1024
MAX_CATALOG = 8 * 1024 * 1024


def unique_keys(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in items:
        if key in result:
            raise ValueError("JSON obsahuje opakovaný klíč.")
        result[key] = value
    return result


def read(path: Path, limit: int = MAX_DOCUMENT) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Očekávám běžný soubor {path}.")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"Soubor {path} překročil velikostní limit.")
    return data


def load(path: Path, limit: int = MAX_DOCUMENT) -> dict[str, Any]:
    value = json.loads(read(path, limit).decode("utf-8"), object_pairs_hook=unique_keys)
    if not isinstance(value, dict):
        raise ValueError(f"Očekávám objekt v souboru {path}.")
    return value


def encode(value: object, limit: int = MAX_DOCUMENT) -> bytes:
    text = json.dumps(
        value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False
    )
    data = (text + "\n").encode()
    if len(data) > limit:
        raise ValueError("Výstup překročil velikostní limit.")
    return data


def write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(data)
