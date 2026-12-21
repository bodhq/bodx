"""prevod a kontrola smyslene ukazky osob"""

import csv
import json
from io import StringIO
from pathlib import Path

from .contract import Contract, Profile

EXAMPLE = Path(__file__).with_name("example.json")
Rows = list[dict[str, str]]


def generate(contract: Contract, profile: Profile) -> bytes:
    stream = StringIO()
    writer = csv.writer(stream, delimiter=contract.delimiter, lineterminator="\n")
    writer.writerow([profile.columns[key] for key in contract.columns])
    for row in json.loads(EXAMPLE.read_bytes()):
        writer.writerow([row[key] for key in contract.columns])
    return stream.getvalue().encode()


def preview(contract: Contract, profile: Profile, sample: bytes) -> Rows:
    reader = csv.DictReader(
        StringIO(sample.decode("utf-8-sig"), newline=""),
        delimiter=contract.delimiter,
        strict=True,
    )
    if sorted(reader.fieldnames or []) != sorted(profile.columns.values()):
        raise ValueError("Hlavička ukázky neodpovídá mapování sloupců.")
    rows: Rows = []
    for record in reader:
        if None in record or None in record.values():
            raise ValueError(f"Nesprávný počet sloupců na řádku {reader.line_num}.")
        row = {key: record[source] for key, source in profile.columns.items()}
        for key, value in row.items():
            rule = contract.fields[key]
            if not rule.get("minLength", 1) <= len(value) <= rule.get(
                "maxLength", len(value)
            ) or ("enum" in rule and value not in rule["enum"]):
                raise ValueError(f"Neplatné pole {key} na řádku {reader.line_num}.")
        rows.append(row)

    # do vystupu i archivu smi projit jen schvalena smyslena ukazka
    if rows != json.loads(EXAMPLE.read_bytes()):
        raise ValueError(
            "Převod se liší od vzorových osob. Použijte jen ukázková data."
        )
    return rows
