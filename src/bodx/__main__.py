"""vyvojarske prikazy pro mistni katalog bodx"""

import argparse
import csv
import sys
from pathlib import Path
from zipfile import BadZipFile

from pydantic import ValidationError

from .bundle import Bundle, write
from .contract import Contract, encode
from .registry import Registry


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="bodx", description="Příprava datových profilů se smyšlenými údaji."
    )
    parser.add_argument(
        "--expect-contract", metavar="SHA256", help="Ověřit otisk pravidel importu"
    )
    commands = parser.add_subparsers(dest="command", required=True, title="Příkazy")
    init = commands.add_parser("init", help="Vytvořit nový adresář profilu")
    init.add_argument("id", metavar="VYDAVATEL/NÁZEV")
    init.add_argument("folder", type=Path, metavar="ADRESÁŘ")
    init.add_argument("--license", type=Path, required=True, metavar="SOUBOR")

    commands.add_parser("schema", help="Vypsat schéma deklarace ve formátu JSON")
    for name, description in (
        ("check", "Ověřit deklaraci a ukázku"),
        ("preview", "Vypsat výsledek vzorového převodu v JSON"),
        ("pack", "Sestavit archiv do výstupního adresáře"),
    ):
        command = commands.add_parser(name, help=description)
        command.add_argument("folder", type=Path, metavar="ADRESÁŘ")
        if name == "pack":
            command.add_argument("--out", type=Path, required=True, metavar="ADRESÁŘ")

    registry = commands.add_parser(
        "index", help="Ověřit archivy a vytvořit místní index"
    )
    registry.add_argument("archives", type=Path, nargs="+", metavar="ARCHIV")
    registry.add_argument("--out", type=Path, required=True, metavar="SOUBOR")
    registry.add_argument(
        "--previous",
        type=Path,
        metavar="INDEX",
        help="Zachovat všechna vydání z dřívějšího indexu bez změny obsahu",
    )
    return parser.parse_args()


def run(args: argparse.Namespace) -> None:
    contract = Contract()
    if args.expect_contract is not None and args.expect_contract != contract.digest:
        raise ValueError("Pravidla v bodx neodpovídají požadovanému kontraktu.")
    if args.command == "schema":
        sys.stdout.buffer.write(encode(contract.schema()))
        return

    if args.command == "init":
        Bundle.create(contract, args.id, args.folder, args.license)
        print(f"Profil vytvořen v adresáři {args.folder}.")
        return
    if args.command == "index":
        registry = Registry(contract)
        for archive in args.archives:
            registry.add(archive)
        if args.previous:
            registry.compare(args.previous)
        write(args.out, registry.build())
        print(f"Místní index uložen do {args.out}. Profily čekají na posouzení.")
        return

    bundle = Bundle.load(contract, args.folder)
    if args.command == "check":
        print(f"Profil {bundle.profile.id} a vzorový převod jsou v pořádku.")
    elif args.command == "preview":
        sys.stdout.buffer.write(encode(bundle.rows))
    elif args.command == "pack":
        if args.out.resolve().is_relative_to(args.folder.resolve()):
            raise ValueError("Výstupní adresář musí být mimo zdroje profilu.")
        args.out.mkdir(parents=True, exist_ok=True)
        path = args.out / bundle.profile.filename
        write(path, bundle.archive())
        print(f"Balíček uložen do {path}.")


def main() -> int:
    try:
        run(arguments())
    except ValidationError as error:
        # obsah spatneho pole ani puvodni radky csv do logu nepatri
        for issue in error.errors(include_input=False, include_url=False):
            field = issue["loc"][0] if issue["loc"] else "columns"
            if issue["type"] == "extra_forbidden":
                print("Deklarace obsahuje nepovolené pole.", file=sys.stderr)
            else:
                print(f"Neplatná deklarace profilu v poli {field}.", file=sys.stderr)
    except FileExistsError as error:
        print(f"Cíl {error.filename} už existuje.", file=sys.stderr)
    except (UnicodeError, RecursionError, BadZipFile, csv.Error):
        print("Neplatný archiv, struktura CSV nebo kódování UTF-8.", file=sys.stderr)
    except (ValueError, OSError) as error:
        print(f"Chyba při zpracování profilu. {error}", file=sys.stderr)
    else:
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
