"""prikazy vyvojare komunitniho modulu"""

import argparse
import subprocess
import sys
from pathlib import Path

from pydantic import ValidationError

from .arguments import arguments, versions
from .build import build, check_project
from .diagnostics import describe, missing
from .files import encode, load, write
from .modules import Module, Release, Target
from .preview import preview, preview_contract
from .sandbox import isolated
from .scaffold import create
from .scenarios import scenario
from .signing import sign
from .testing import run_tests, verify


def from_folder(folder: Path) -> Module:
    data = load(folder / "module.json")
    if folder.resolve().name != data.get("id"):
        raise ValueError(f"Identita modulu neodpovídá adresáři {folder}.")
    return Module.model_validate(data)


def run(args: argparse.Namespace) -> None:
    if args.command == "seed":
        write(args.out, encode(scenario()))
        print(f"Fiktivní školy jsou v souboru {args.out}.")
        return
    if args.command == "schema":
        sys.stdout.buffer.write(encode(Release.model_json_schema()))
        return

    if args.command == "sign":
        sign(args.release, args.manifest, args.key, args.out)
        print(f"Podpis vydání je v souboru {args.out}.")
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
    if args.command in {"dev", "verify"}:
        if version is None:
            raise ValueError("Vyberte zdrojový projekt.")
        if args.command == "dev":
            preview(folder, manifest, args.against, args.port)
        elif not args.local:
            if manifest.web.enabled:
                raise ValueError(
                    "Web vyžaduje místní sestavení. "
                    "Pouze pro vlastní zdroje zvolte verify --local. "
                    "Python lze ověřit přes test."
                )
            isolated(folder, manifest, version, None)
        else:
            verify(folder, manifest, version, args.against)
            print(f"Modul {manifest.id} {version} ověřen pro jádro {target.version}.")
    elif args.command == "inspect":
        sys.stdout.buffer.write(encode(describe(manifest, target, version, order)))
    elif args.command == "doctor":
        print(versions())
        if manifest.web.enabled:
            try:
                preview_contract(args.against.resolve())
            except ValueError as exc:
                print(f"Náhled není dostupný. {exc}")
            else:
                print("Rozhraní @bod/core/preview-v1 je dostupné.")
        issues = missing(folder, manifest, args.against)
        if issues:
            raise ValueError("\n".join(issues))
        print(f"Jádro {target.version}. Nástroje a obraz pro testy jsou dostupné.")
    elif args.command == "test":
        if version is None:
            raise ValueError("Testy vyžadují zdrojový projekt.")
        if args.local:
            run_tests(folder, manifest, version, args.debug, args.match)
        elif args.debug:
            raise ValueError("Ladění vyžaduje --local a důvěryhodné zdroje.")
        else:
            isolated(folder, manifest, version, args.match)
    elif args.command == "build":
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
        print("Sestavení nebo kontrola modulu selhala.", file=sys.stderr)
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
