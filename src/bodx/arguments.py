"""argumenty bodx sdilene prikazy pro autory modulu"""

import argparse
from pathlib import Path


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="bodx", description="Příprava a kontrola komunitních modulů bodu."
    )
    commands = parser.add_subparsers(dest="command", required=True, title="Příkazy")
    commands.add_parser("schema", help="Vypsat schéma metadat vydání")
    for name, description in (
        ("init", "Založit zdrojové soubory modulu"),
        ("check", "Ověřit modul v cílové sestavě"),
        ("build", "Sestavit vlastní důvěryhodné zdroje, spouští sestavovací kód"),
        ("pack", "Připravit metadata hotového vydání pro registr"),
    ):
        command = commands.add_parser(name, help=description)
        command.add_argument("folder", type=Path, metavar="ADRESÁŘ")
        command.add_argument(
            "--against",
            type=Path,
            required=True,
            metavar="BOD",
            help="Kořen bodu nebo jeho release.json",
        )
        command.add_argument(
            "--with-module",
            type=Path,
            action="append",
            default=[],
            metavar="ADRESÁŘ",
            help="Další modul v cílové sestavě",
        )
        if name == "init":
            command.add_argument("--title-en", metavar="NÁZEV")
            command.add_argument("--version", default="0.1.0", metavar="VERZE")
            command.add_argument("--license-file", type=Path, metavar="SOUBOR")
            command.add_argument("--title", required=True, metavar="NÁZEV")
            command.add_argument(
                "--requires", action="append", default=[], metavar="ID"
            )
            command.add_argument(
                "--no-web", action="store_true", help="Bez webové části"
            )
        if name == "pack":
            command.add_argument("--publisher", required=True, metavar="VYDAVATEL")
            command.add_argument("--version", required=True, metavar="VERZE")
            command.add_argument("--artifact", required=True, metavar="OCI")
            command.add_argument("--license", required=True, metavar="LICENCE")
        if name in {"build", "pack"}:
            output = "SOUBOR" if name == "pack" else "ADRESÁŘ"
            command.add_argument("--out", type=Path, required=True, metavar=output)
    return parser.parse_args()
