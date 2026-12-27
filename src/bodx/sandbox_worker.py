"""uvnitr docasneho kontejneru se sestavi a nacte pouze dodany modul."""

import json
import os
import sqlite3
import sys
from pathlib import Path


def databases(root: Path) -> None:
    scenario = json.loads((root / "schools.json").read_bytes())
    directory = root / "databases"
    directory.mkdir()
    for school in scenario["schools"]:
        path = directory / (school["id"] + ".sqlite")
        connection = sqlite3.connect(path)
        try:
            with connection:
                for table in ("users", "classes", "lessons", "families"):
                    connection.execute(f"CREATE TABLE {table} (record TEXT NOT NULL)")
                    connection.executemany(
                        f"INSERT INTO {table} VALUES (?)",
                        [(json.dumps(row),) for row in school[table]],
                    )
        finally:
            connection.close()
    os.environ["BODX_DATABASES"] = str(directory)
    os.environ["BODX_SCENARIO"] = str(root / "schools.json")


def main() -> None:
    from .runner import main as run

    root = Path.cwd()
    options = json.loads((root / "options.json").read_bytes())
    folder = root / "source"
    if options.get("registration_only"):
        sys.argv = [
            "bodx",
            str(root / "module.whl"),
            str(folder),
            options["version"],
            "--registration-only",
        ]
        request = root / "request.json"
        if not request.exists():
            run()
            return

        from importlib import import_module

        from .files import encode, load, write

        name = load(folder / "module.json")["id"]
        data = load(request)
        run()
        handler = import_module(f"bod_{name}.job_v1").run
        value = handler(data)
        if not isinstance(value, dict):
            raise ValueError("Úloha musí vrátit objekt.")
        write(root / "response.json", encode(value))
        return
    from hatchling.build import build_wheel

    os.chdir(folder / "api")
    wheel = root / build_wheel(str(root))
    os.chdir(root)
    databases(root)
    sys.argv = ["bodx", str(wheel), str(folder), options["version"]]
    if options["match"] is not None:
        sys.argv.append("--match=" + options["match"])
    run()
