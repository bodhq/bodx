"""vyber pravidel pro datove profily bez nacteni aplikace"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

TARGET = Path(__file__).with_name("target.json")


def load(root: Path, relative: str) -> dict[str, Any]:
    source = json.loads((root / relative).read_bytes())
    if not isinstance(source, dict):
        raise ValueError(f"Očekávám objekt v souboru {relative}.")
    return source


def snapshot(root: Path) -> bytes:
    profile = load(root, "modules/school/web/src/student-import/person-profile.json")
    schemas = load(root, "apps/api/schema/openapi.json")["components"]["schemas"]
    migration = schemas["MigrationProfile"]["properties"]
    row = schemas["RecordImportRow"]
    delimiter = schemas["CsvImportPreview"]["properties"]["delimiter"]
    columns = profile["columns"]
    if (
        migration["format"]["const"] != "csv"
        or delimiter["default"] not in delimiter["enum"]
        or delimiter["default"] not in {"comma", "semicolon", "tab"}
        or sorted(columns) != sorted(row["required"])
        or len(set(columns)) != len(columns)
    ):
        raise ValueError("Cílový kontrakt importu osob se změnil.")

    fields = {}
    for key in columns:
        # nova omezeni v API musime podporit i pri kontrole ukazky
        rule = row["properties"][key]
        allowed = {"type", "minLength", "maxLength", "enum"}
        if rule["type"] != "string" or rule.keys() - allowed - {"title", "description"}:
            raise ValueError(f"Nepodporované pravidlo pro pole {key}.")
        fields[key] = {name: rule[name] for name in allowed if name in rule}

    keys = ("id", "revision", "dependencies", "permissions", "columns")
    data = {
        "format": 1,
        "target": {key: profile[key] for key in keys},
        "fields": fields,
        "contract_version": migration["contract_version"]["const"],
        "core_version": load(root, "apps/web/package.json")["version"],
        "delimiter": delimiter["default"],
    }
    text = json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2)
    return (text + "\n").encode()


def main() -> int:
    parser = argparse.ArgumentParser(description="Export pravidel importu osob.")
    parser.add_argument("--check", action="store_true", help="Pouze porovnat obsah")
    parser.add_argument("source", type=Path, metavar="BOD")
    args = parser.parse_args()
    try:
        data = snapshot(args.source)
        if args.check:
            if TARGET.read_bytes() != data:
                raise ValueError("Soubor neodpovídá aktuálním pravidlům bodu.")
        else:
            TARGET.write_bytes(data)
    except (OSError, KeyError, TypeError, ValueError) as error:
        print(f"Chyba při exportu kontraktu. {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
