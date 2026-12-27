"""vstup podprocesu pro overeni registrace primo z wheelu."""

import argparse
import pdb
import sys
import unittest
from importlib.metadata import distributions
from pathlib import Path

from bod_module_kit import Plugin

from .files import load
from .wheel import validate_wheel


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("wheel")
    parser.add_argument("folder", type=Path)
    parser.add_argument("version")
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--match")
    parser.add_argument("--registration-only", action="store_true")
    args = parser.parse_args()
    manifest = load(args.folder / "module.json")
    name = manifest["id"]
    validate_wheel(Path(args.wheel), manifest, args.version)
    sys.path.insert(0, args.wheel)
    entries = [
        e
        for d in distributions(path=[args.wheel])
        for e in d.entry_points
        if e.group == "bod.modules"
    ]
    if (
        len(entries) != 1
        or entries[0].name != name
        or entries[0].value != f"bod_{name}:plugin"
    ):
        sys.exit("Registrace v sestaveném balíčku neodpovídá modulu.")
    if args.debug:
        pdb.set_trace()
    plugin = entries[0].load()()
    if (
        not isinstance(plugin, Plugin)
        or plugin.namespace != f"bod_{name}"
        or plugin.version != args.version
        or plugin.manifest != manifest
    ):
        sys.exit("Načtený modul se liší od zdrojů nebo očekávané verze.")
    print(f"Registrace modulu {name} {args.version} je v pořádku.", flush=True)
    if args.registration_only:
        return
    tests = args.folder / "tests"
    if not tests.is_dir():
        sys.exit("Chybí adresář tests s testy autora.")
    loader = unittest.TestLoader()
    if args.match is not None:
        loader.testNamePatterns = [args.match]
    suite = loader.discover(str(tests))
    if not suite.countTestCases():
        sys.exit("Výběr neobsahuje žádné testy.")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.testsRun == len(result.skipped):
        sys.exit("Žádný test neprošel nebo sada obsahuje chyby.")


if __name__ == "__main__":
    main()
