# Vývoj komunitních modulů bodu

`bodx` založí manifest modulu, porovná ho s cílovou sestavou bodu a připraví
metadata vydání pro registr. Stejným postupem lze popsat školní agendu,
integraci i modul pro převod dat. Každý používá `module.json`.

Pravidla vlastnictví tabulek a oprávnění, jména modulů, závislosti a jejich
pořadí kontroluje [bod-module-kit](https://github.com/bodhq/bod/tree/main/packages/module-kit).
Konkrétní revizi určuje [pyproject.toml](pyproject.toml). Nástroj čte metadata
bez importu kódu modulů. Instalaci školy spravuje příkaz `bod`.

## První modul

Použijte Python 3.12, Git a uv. Proměnnou `BOD` nastavte na cestu ke zdrojům
bodu nebo k důvěryhodnému souboru `release.json` z konkrétního vydání.
Adresář nového modulu musí být volný. Jeho název je zároveň identifikátorem.

```sh
uv sync --locked
export BOD=/cesta/k/bodu
uv run --locked bodx init dist/library --title Knihovna --requires school --against "$BOD"
uv run --locked bodx check dist/library --against "$BOD"
```

Doplňte v `dist/library/module.json` skutečné tabulky, oprávnění, role,
routery a případné vazby API. Strukturu kódu popisuje
[návod pro autory modulů](https://github.com/bodhq/bod/blob/main/docs/content/development/modules.md).
Samotné založení manifestu nevytvoří funkční agendu.

Modul bez vlastní webové obrazovky založíte s `--no-web`. Pro více závislostí
opakujte `--requires`. Další rozpracované moduly zahrňte přes `--with-module`.

```sh
uv run --locked bodx init dist/book_sync --title "Převod výpůjček" \
  --no-web --requires library --with-module dist/library --against "$BOD"
uv run --locked bodx check dist/book_sync --with-module dist/library --against "$BOD"
```

## Podklady pro registr

Po sestavení a vydání artefaktu nastavte `ARTIFACT` na jeho plnou adresu
OCI s otiskem `@sha256`. Uveďte skutečného vydavatele, verzi a licenci.
Příkaz `pack` vytvoří nový soubor s metadaty. Obsah artefaktu nestahuje
ani neověřuje. Verzi jádra přečte ze zadaného cíle.

```sh
uv run --locked bodx schema
uv run --locked bodx pack dist/library --against "$BOD" \
  --publisher demo --version 0.1.0 --license MIT --artifact "$ARTIFACT" \
  --out dist/library-release.json
```

Předejte výstup do [registru](https://github.com/bodhq/registry). Schválení
vydavatele, původu balíčku a přístupu školy se z metadat nedá odvodit.

## Přechod z verze 0.1

Příkazy `init`, `check`, `schema` a `pack` ve verzi 0.2 pracují s moduly.
Původní `preview` a ukázkový převod CSV jsou v [samostatném příkladu](examples/person_import/README.md).
Starý `index` nad ZIPy se pro vydávání modulů nepoužívá. Návrhy katalogu
vytváří výhradně registr.

## Kontroly a sestavení

```sh
uv lock --check
uvx ruff check src examples
uvx ruff format --check src examples
uvx mypy --python-executable .venv/bin/python src examples/person_import
uv build --wheel
```

Wheel obsahuje příkaz `bodx` a rozhraní `Module`, `Release` a `Target`.
Ukázka CSV zůstává ve zdrojích. Při změně revize sdíleného balíčku ověřte
shodu s manifesty cílového vydání bodu.
