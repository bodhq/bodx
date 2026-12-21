"""prikazy vyvojare komunitniho modulu"""

import argparse
import subprocess
import sys
from pathlib import Path

from pydantic import ValidationError

from .build import build, check_project
from .files import encode, load, write
from .modules import Module, Release, Target
from .scaffold import create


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


def from_folder(folder: Path) -> Module:
    data = load(folder / "module.json")
    if folder.resolve().name != data.get("id"):
        raise ValueError(f"Identita modulu neodpovídá adresáři {folder}.")
    return Module.model_validate(data)


def run(args: argparse.Namespace) -> None:
    if args.command == "schema":
        sys.stdout.buffer.write(encode(Release.model_json_schema()))
        return

    target = Target.read(args.against)
    folder: Path = args.folder
    if args.command == "init":
        manifest = Module.model_validate(
            {
                "format": 1,
                "id": folder.name,
                "title": args.title,
                "requires": args.requires,
                "routers": [],
                "tables": [],
                "permissions": {}
                if args.no_web
                else {f"{folder.name}.read": "Zobrazit agendu"},
                "roles": {},
                "web": {"enabled": not args.no_web},
            }
        )
    else:
        manifest = from_folder(folder)
    others = [from_folder(item) for item in args.with_module]
    order = target.check([*others, manifest])
    for directory, other in zip(args.with_module, others, strict=True):
        check_project(directory, other, target)
    if args.command == "init":
        create(folder, manifest, target, args.version, args.title_en, args.license_file)
        print(f"Modul je v adresáři {folder}.")
        return
    version = check_project(folder, manifest, target)
    if args.command == "build":
        if version is None:
            raise ValueError("Sestavení vyžaduje zdrojové soubory modulu.")
        build(folder, manifest, args.against, args.out)
        print(f"Výsledek sestavení je v adresáři {args.out}.")
    elif args.command == "check":
        print(f"Jádro {target.version}. Pořadí modulů: {', '.join(order)}.")
    else:
        if version is not None and args.version != version:
            raise ValueError("Verze vydání neodpovídá zdrojům.")
        release = Release(
            format=1,
            publisher=args.publisher,
            version=args.version,
            core_version=target.version,
            artifact=args.artifact,
            license=args.license,
            manifest=manifest,
        )
        write(args.out, encode(release.model_dump(exclude_unset=True)))
        print(f"Metadata vydání jsou v souboru {args.out}.")


def main() -> int:
    try:
        run(arguments())
    except subprocess.CalledProcessError:
        print("Sestavení modulu selhalo.", file=sys.stderr)
    except FileExistsError as error:
        print(f"Cíl {error.filename} už existuje.", file=sys.stderr)
    except ValidationError as error:
        for issue in error.errors(include_input=False, include_url=False):
            field = issue["loc"][0] if issue["loc"] else "version"
            print(f"Neplatná hodnota pole {field}.", file=sys.stderr)
    except (AttributeError, KeyError, TypeError, RecursionError, UnicodeError):
        print("Neplatná struktura manifestu nebo vydání.", file=sys.stderr)
    except (ValueError, OSError) as error:
        print(f"Chyba při zpracování modulu. {error}", file=sys.stderr)
    else:
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
