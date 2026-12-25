# Vývoj komunitních modulů bodu

`bodx` založí zdroje modulu, ověří je vůči cílové sestavě bodu a připraví
metadata vydání pro registr. Stejným postupem lze popsat školní agendu,
integraci i modul pro převod dat. Každý používá `module.json`.

Pravidla vlastnictví tabulek a oprávnění, jména modulů, závislosti a jejich
pořadí kontroluje [bod-module-kit](https://github.com/bodhq/bod/tree/main/packages/module-kit).
Konkrétní revizi určuje [pyproject.toml](pyproject.toml). Příkaz `check` čte metadata
bez importu kódu modulů. Instalaci školy spravuje příkaz `bod`.

## První modul

Použijte Python 3.12, Git a uv. Proměnnou `BOD` nastavte na cestu ke zdrojům
bodu nebo k důvěryhodnému souboru `release.json` z konkrétního vydání.
Adresář nového modulu musí být volný. Jeho název je zároveň identifikátorem.

```sh
uv sync --locked
export BOD=/cesta/k/bodu
uv run --locked bodx init dist/library --title Knihovna --title-en Library \
  --requires school --against "$BOD"
uv run --locked bodx check dist/library --against "$BOD"
```

Adresář `api` obsahuje registraci modulu ve skupině `bod.modules`.
Ve `web/src` je úvodní obrazovka s překlady, stavem načítání a kontrolou
oprávnění. Oprávnění musí správce uživateli přidělit.

Doplňte v `dist/library/module.json` skutečné tabulky, oprávnění, role,
routery a případné vazby API. Strukturu kódu popisuje
[návod pro autory modulů](https://github.com/bodhq/bod/blob/main/docs/content/development/modules.md).
Vlastní vyhledávání a výpůjčky v ukázce nejsou implementované.

Modul bez vlastní webové obrazovky založíte s `--no-web`. Pro více závislostí
opakujte `--requires`. Další rozpracované moduly zahrňte přes `--with-module`.

```sh
uv run --locked bodx init dist/book_sync --title "Převod výpůjček" \
  --no-web --requires library --with-module dist/library --against "$BOD"
uv run --locked bodx check dist/book_sync --with-module dist/library --against "$BOD"
```

## Místní sestavení

Před sestavením vložte vlastní licenci do souboru `LICENSE` v kořeni každého
modulu. Při založení lze předat `--license-file cesta/k/licenci`. Verze modulu
je ve výchozím stavu `0.1.0`. Změnit ji lze při založení přes `--version`.
Při dalších vydáních udržujte verzi v `api/pyproject.toml` a případném
`web/package.json` shodnou. Obě části odkazují na přesnou verzi jádra.

Příkaz `build` spouští sestavovací kód. Používejte jen vlastní nebo prověřené
zdroje. Pro kontrolu cizího návrhu stačí `check`. Pro webové sestavení musí
`BOD` ukazovat na důvěryhodnou pracovní kopii bodu s připraveným klientem API,
Node.js a závislostmi z `pnpm install --frozen-lockfile`. Sestavení přebírá
konfiguraci Vite a sdílené knihovny šablony. Další npm balíčky neinstaluje.

```sh
uv run --locked bodx build dist/library --against "$BOD" --out dist/artifacts/library
uv run --locked bodx build dist/book_sync --with-module dist/library \
  --against "$BOD" --out dist/artifacts/book_sync
```

Výstupní adresář musí být nový. Obsahuje wheel, manifest, licenci a u webové
agendy také `web/mf-manifest.json` a soubory pro hostitele. Sestavení nemění
složku modulů bodu a nic neinstaluje do školy.

## Podklady pro registr

Po sestavení a vydání artefaktu nastavte `ARTIFACT` na jeho plnou adresu
OCI s otiskem `@sha256`. Uveďte skutečného vydavatele, verzi a licenci.
V manifestu nebo indexu OCI uveďte anotace `org.opencontainers.image.source`
(HTTPS adresa repozitáře), `org.opencontainers.image.description` (veřejný
popis do 280 znaků), `org.opencontainers.image.version` a
`org.opencontainers.image.licenses`. Poslední dvě hodnoty musí souhlasit
s údaji vydání předávanými registru.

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

Příkazy `init`, `check`, `schema` a `pack` od verze 0.2 pracují s moduly.
Původní `preview` a ukázkový převod CSV jsou v [samostatném příkladu](examples/person_import/README.md).
Starý `index` nad ZIPy se pro vydávání modulů nepoužívá. Návrhy katalogu
vytváří výhradně registr.

## Distribuce pro autory

Každý úspěšný běh GitHub Actions uloží jako artefakt `bodx-<commit>`
wheel, zdrojový archiv, `release.schema.json`, `uv.lock` a kontrolní součty
`SHA256SUMS`. Zámek slouží správci registru k porovnání verze nástroje
a revize validátoru. Samotná instalace wheelu tento zámek nepoužívá.
Značka vydání musí odpovídat verzi v `pyproject.toml`, například `v0.3.0`.
Artefakt běhu je pracovní výstup s omezenou dobou uložení. Veřejné vydání ani
publikace na PyPI se nespouštějí. Pro distribuci vybírejte konkrétní prověřený
commit na hlavní větvi nebo schválenou značku.

Po rozbalení do prázdného adresáře ověřte zdroj stažení a kontrolní součty.
Součty z téhož archivu samy nedokládají původ. Při instalaci potřebuje uv
přístup k závislostem včetně připnuté revize sdíleného balíčku bodu.

```sh
shasum -a 256 -c SHA256SUMS
uv tool install ./bod_extension_kit-*.whl
bodx --help
```

Místní distribuci připravíte v systému Linux nebo macOS příkazem
`uv run --locked python scripts/distribute.py --out dist/release`.
Cílový adresář musí být nový. Skript porovná šablony ve wheelu i zdrojovém archivu se zdroji,
nainstaluje jej do dočasného prostředí a z této instalace vyexportuje schéma.

## Kontroly a sestavení

```sh
uv lock --check
uvx ruff check src scripts examples
uvx ruff format --check src scripts examples
uvx mypy --python-executable .venv/bin/python src scripts examples/person_import
uv build --wheel
```

Wheel obsahuje příkaz `bodx` včetně šablon a rozhraní `Module`, `Release` a `Target`.
Ukázka CSV zůstává ve zdrojích. Při změně revize sdíleného balíčku ověřte
shodu s manifesty cílového vydání bodu.
