# Příklad převodu osob z CSV

Tato ukázka zpracovává pouze dvě [smyšlené osoby](example.json).
Archiv ZIP obsahuje mapování, vstup, očekávaný výsledek a licenci.
Do registru modulů ani do školní instalace se tento ZIP nepředává.

Z kořene `extension-kit` po `uv sync --locked` spusťte následující příkazy.

```sh
uv run --locked python -m examples.person_import init demo/osoby dist/osoby --license LICENSE
uv run --locked python -m examples.person_import check dist/osoby
uv run --locked python -m examples.person_import preview dist/osoby
uv run --locked python -m examples.person_import pack dist/osoby --out dist/samples
```

Pro jinou hlavičku upravte společně hodnoty `columns` v `profile.json`
a první řádek `sample.csv`. Řádky se smyšlenými osobami ponechte beze změny.
Zadaná licence musí pokrývat všechny přiložené materiály.

Při údržbě porovnejte [pravidla ukázky](target.json) s kopií bodu obsahující
popis importu školy, OpenAPI a verzi webu.

```sh
uv run --locked python -m examples.person_import.export --check "$BOD"
```

Bez `--check` příkaz přepíše pravidla ukázky. Tato operace vyžaduje zdrojový
strom bodu. Ostatní moduly a běžné příkazy `bodx` tato pravidla nepoužívají.
