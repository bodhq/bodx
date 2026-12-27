"""argumenty bodx sdilene prikazy pro autory modulu"""

import argparse
import os
from importlib.metadata import version
from pathlib import Path


def versions() -> str:
    cli = version("bod-extension-kit")
    return f"bodx {cli}, bod-module-kit {version('bod-module-kit')}"


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="bodx", description="Příprava a kontrola komunitních modulů bodu."
    )
    parser.add_argument(
        "--version",
        action="version",
        version=versions(),
        help="Zobrazit verze CLI a pravidel modulů",
    )
    commands = parser.add_subparsers(dest="command", required=True, title="Příkazy")
    commands.add_parser("schema", help="Vypsat schéma metadat vydání")
    seed = commands.add_parser("seed", help="Uložit dvě fiktivní školy do nového JSON")
    seed.add_argument("--out", type=Path, required=True)
    sign = commands.add_parser("sign", help="Podepsat ověřená metadata vydání")
    sign.add_argument("release", type=Path)
    sign.add_argument("--manifest", type=Path, required=True)
    sign.add_argument("--key", type=Path, required=True)
    sign.add_argument("--out", type=Path, required=True)
    target = os.environ.get("BODX_AGAINST") or None
    for name, description in (
        ("dev", "Otevřít web důvěryhodného modulu s fiktivními účty"),
        ("verify", "Sestavit vlastní zdroje a otestovat výsledný balíček"),
        ("init", "Založit zdrojové soubory modulu"),
        ("check", "Ověřit modul v cílové sestavě"),
        ("inspect", "Vypsat deklarace a pořadí modulů jako JSON"),
        ("doctor", "Prověřit předpoklady sestavení a podpisu"),
        ("test", "Spustit sestavení a testy vlastního důvěryhodného kódu"),
        ("build", "Sestavit vlastní důvěryhodné zdroje, spouští sestavovací kód"),
        ("pack", "Připravit metadata hotového vydání pro registr"),
    ):
        command = commands.add_parser(name, help=description)
        command.add_argument("folder", type=Path, metavar="ADRESÁŘ")
        command.add_argument(
            "--against",
            type=Path,
            default=target,
            required=target is None,
            metavar="BOD",
            help="Kořen bodu nebo release.json, výchozí cíl určuje BODX_AGAINST",
        )
        command.add_argument(
            "--with-module",
            type=Path,
            action="append",
            default=[],
            metavar="ADRESÁŘ",
            help="Další modul v cílové sestavě",
        )
        if name == "dev":
            command.add_argument("--port", type=int, default=4175)
        if name in {"test", "verify"}:
            command.add_argument(
                "--local",
                action="store_true",
                help="Spustit důvěryhodný kód přímo s právy autora bez izolace",
            )
        if name == "test":
            command.add_argument(
                "--debug",
                action="store_true",
                help="Zastavit v pdb před registrací modulu",
            )
            command.add_argument(
                "--match",
                metavar="VZOR",
                help="Filtrovat jména testů pomocí vzoru, například *access*",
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
