<picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/banner-light.svg">
  <img src="docs/assets/banner.svg" alt="bodx · Vývoj modulů" width="100%">
</picture>

<p align="center">Nástroj pro autory komunitních modulů bodu. Od první šablony po podepsaná metadata vydání.</p>

<p align="center">
  <a href="#první-modul">Začít</a> &nbsp;
  <a href="#izolovaná-kontrola-pythonu">Izolace</a> &nbsp;
  <a href="#diagnostika-a-testování">Ladění</a> &nbsp;
  <a href="#podklady-pro-registr">Vydání</a>
</p>

| Co chcete zjistit | Příkaz | Co se spustí |
| --- | --- | --- |
| Odpovídá modul cílové škole? | `bodx check` | Kontrola metadat bez importu modulu |
| Projde registrace a testy autora? | `bodx test` | Python v dočasném kontejneru bez sítě |
| Jak vypadá web modulu? | `bodx dev` | Místní náhled důvěryhodného kódu s fiktivními daty |

Pravidla vlastnictví tabulek a oprávnění, jména modulů, závislosti a jejich
pořadí kontroluje [bod-module-kit](https://github.com/bodhq/bod/tree/main/packages/module-kit).
Konkrétní revizi určuje [pyproject.toml](pyproject.toml). Příkaz `check` čte metadata
bez importu kódu modulů. Instalaci školy spravuje příkaz `bod`.

## Z vývojového prostředí bodu

V kořeni bodu vyberte důvěryhodný klon přes `git config --local bod.bodxProject ../bodx`.
Pak lze použít `pnpm bodx check ../library`, `pnpm bodx doctor ../library` nebo
`pnpm bodx dev ../library`. Cesty upravte podle místního rozložení. Nástroj používá
vlastní prostředí uv. Náhled spouštějte pouze pro důvěryhodný kód.

Příkazy s cílovou sestavou přijímají cestu v proměnné `BODX_AGAINST`.
Při spuštění z bodu ji nastaví vývojový příkaz na kořen IS. Výslovný argument
`--against` má vždy přednost. Bez obou vstupů vyžaduje CLI zadání cíle.

## První modul

Pro webový náhled použijte [ověřenou revizi bodu](https://github.com/bodhq/bod/tree/67e32c57ad23908424bc88d3c67fd529e3a454da)
s exportem `@bod/core/preview-v1`. V jejím kořeni spusťte
`pnpm install --frozen-lockfile` a `pnpm gen:client`. Dostupnost rozhraní ověří
`bodx doctor`. Kontrola manifestu může projít i na jádře bez podpory náhledu.

Pracujte z kořene klonu [bodhq/bodx](https://github.com/bodhq/bodx). Příkaz i import se jmenují `bodx`. Python distribuci najdete pod původním názvem `bod-extension-kit`.

Při aktualizaci čistého klonu použijte na hlavní větvi `git pull --ff-only` a
`uv sync --locked`. Pro instalaci z balíčku použijte po ověření nového vydání
`uv tool install --force ./bod_extension_kit-VERZE-py3-none-any.whl` se skutečným
názvem souboru. Příkaz `bodx --version` vypíše verzi nástroje a knihovny pravidel.
Při práci z klonu ho spusťte přes `uv run --locked bodx --version`.
Příkaz `doctor` u webového modulu také kontroluje, zda cílový strom poskytuje
rozhraní náhledu. Jeho absence nebrání samotné kontrole metadat a sestavení.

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

## Vývojový náhled a příprava vydání

Z kořene kitu nad vlastními důvěryhodnými zdroji použijte připravenou pracovní
kopii bodu s nainstalovanými závislostmi webu. Pro nový modul z příkladu
doplňte soubor LICENSE s licencí, kterou jste pro svůj kód zvolili.

```sh
uv run --locked bodx seed --out dist/schools.json
uv run --locked bodx dev dist/library --against "$BOD"
# po ukonceni nahledu pomoci Ctrl+C
uv run --locked bodx verify --local dist/library --against "$BOD"
```

`seed` vytvoří nový JSON a ponechá existující soubory beze změny. Dvě
fiktivní školy mají každá čtyři účty, vazbu rodiče a žáka, třídu a hodinu.
Místní ID účtů se záměrně opakují. Verze scénáře je v poli `format`.
`test` a `verify` předávají cestu k dočasné kopii v proměnné
`BODX_SCENARIO`. Náhled čerpá ze stejného generátoru. Příkaz seed je volitelný.
Žádný z těchto scénářů nezapisuje do školní databáze.

`dev` otevřete na http://127.0.0.1:4175 nebo zvolte jiný port pomocí
`--port`. U modulů bez webu použijte `test`. Při startu nemá účet žádná
práva. V nabídce Oprávnění modulu vyberte Všechna deklarovaná. Náhled
použije funkci canAccess z modulu. Role a oprávnění měníte nezávisle.
Přepnutím účtu vznikne nový stav dotazů. Tlačítko Obnovit scénář obnoví
výchozí účet a oprávnění. Motiv a jazyk zůstanou zvolené.

### Shell vybraného bodu

Příkaz `dev` vyžaduje export `@bod/core/preview-v1` v pracovní kopii zvolené přes `--against`. Tento vstup skládá skutečný shell, navigaci modulu a drobečkovou navigaci. Značka a písmo pocházejí z veřejných adresářů deklarovaných hostitelem v `bodPreview.assets`. Změny rozvržení v jádře nevyžadují kopírování komponent. Po změně manifestu, ukázkových dat nebo veřejných souborů spusťte dev znovu.

- **Vývojový náhled** otevře nastavení scénáře a posledních pět volání bez těl a parametrů. Během úprav lze přepnout jazyk, motiv, roli a odezvu API.
- Tlačítko s rozměry mění skutečnou šířku a výšku rámce v CSS pixelech. Prázdný rozměr se přizpůsobí oknu. Otočením prohodíte rozměry bez obnovení modulu.
- **Samostatně** otevře čistý náhled v nové kartě s vlastním počátečním scénářem. Panel v něm otevřete tlačítkem bodx nebo pomocí Alt+D, pokud zkratku nepřebírá prohlížeč.

### Fiktivní odpovědi API

Výchozí simulace obsluhuje GET /api/v1/auth/me. Do volitelného souboru `preview/api.json` patří pouze smyšlené údaje. Klíč odpovědi obsahuje přesnou cestu v prostoru modulu včetně parametrů. První odpověď je pro školu A, druhá pro školu B. Následující příklad předpokládá modul library se závislostí school.

```json
{
  "format": 1,
  "permissions": ["registry.manage"],
  "get": {
    "/api/v1/library/books?offset=0": [[{"title": "Ukázková kniha"}], []]
  }
}
```

Pro simulaci vytvoření záznamu přidejte do `post` stejnou cestu jako v `get`.
Každá položka pole podle škol obsahuje `reply` pro odpověď HTTP 201 a `next`
pro další GET stejné cesty. Například `{"reply":{"id":1},"next":[{"id":1}]}`.
Náhled neukládá tělo požadavku. Změna se zahodí při novém načtení scénáře.
Simulace neověřuje validaci ani oprávnění skutečného serveru.

Doplňková práva musejí patřit deklarovaným závislostem. Použijí se jen v simulaci po výběru všech oprávnění. Volání bez odpovídající ukázky vrací ve standardním režimu 404. Lze zkusit zpoždění, načítání, 403 a 503. Náhled nepřipojuje školní API a neověřuje serverová práva.

`verify --local` spustí kontrolu kontraktu a sestavení do dočasného adresáře.
U modulu s webem zahrnuje TypeScript a kontrolu výstupu federace.
Na stejném Python wheelu ověří registraci a spustí autorské testy.
Při neúspěchu vrací nenulový kód. Výstupy smaže, nic nepodepisuje ani
nepublikuje. Samostatně zkontrolujte skutečný artefakt OCI a jeho podpis.

## Kontrola obsahu balíčku

Při sestavení a před načtením modulu porovnává bodx název, verzi, manifest a jediný vstup `bod.modules`. Balíček smí obsahovat pouze adresář `bod_<id>` a jeho metadata `.dist-info`. Používejte čistý Python, nejvýše 512 souborů a 8 MiB před rozbalením i po něm. Soubory musí odpovídat velikostem a otiskům SHA-256 v `RECORD`.

Tato kontrola zjistí nesoulad obsahu. Autor může vytvořit nový `RECORD`, proto ověřte také původ vydání a jeho podpis. Úspěšné načtení nevypovídá o bezpečnosti chování modulu. Sestavujte a laďte místně jen vlastní nebo prověřené zdroje.

## Izolovaná kontrola Pythonu

Před prvním použitím připravte důvěryhodný místní Docker s linuxovými
kontejnery a unixovým socketem. Použijte stejný obraz jako v bodx.

```sh
docker pull python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64
uv run --locked bodx test dist/library --against "$BOD"
```

`test` sestaví Python a spustí registraci a testy v jednom dočasném
kontejneru. `verify` bez přepínače používá tento postup pro modul bez webu.
Pro webovou sestavu se zastaví a vyžádá výslovný místní běh. Příkaz
nepřipojí pracovní složky ani socket Dockeru do kontejneru. Při chybě
Dockeru nebo chybějícím obrazu se nepřepne na místní běh.

- Přenáší se metadata, LICENSE, api/pyproject.toml, soubory Pythonu
  v api/bod_ID a tests, fiktivní scénář a nástroje kitu. Používejte čistou
  kopii s fiktivními daty, bez tajemství ve zdrojích. Odkazy jsou zakázané.
  V api/pyproject.toml lze v sekci `[tool.bodx]` výslovně doplnit
  `test-data = ["data/layout.json"]` relativně k api/bod_ID.
  Procházení má limit 512 položek a hloubku 20, obsah zdrojů nejvýše 8 MiB.
- Kontejner používá UID 65534, kořen jen pro čtení, vypnutou síť, odebrané
  schopnosti Linuxu a pracovní prostor v paměti. Limity jsou 1 CPU, 384 MiB
  paměti, 64 procesů a 75 sekund na běh uvnitř. Klient čeká nejvýše 90 sekund.
  Výstup kódu modulu se nevypisuje. Návratový kód nemůže doložit bezpečnost
  modulu ani nahradit nezávislou kontrolu vydání.
- Podporována je šablona s Hatchling 1.33.0 a čistým Pythonem. Závislosti
  autora se nestahují. Skript neinstaluje bod-core ani školní API.
- V kontejneru najdete pod `BODX_DATABASES/<id školy>.sqlite` soubory pro
  obě školy. Tabulky users, classes, families a lessons mají vždy sloupec
  record s JSON z příslušného scénáře. Oba soubory jsou přístupné stejnému
  testovacímu procesu. Slouží pro testy dat, ne pro oddělení oprávnění škol.
  Neobsahují produkční schéma. Každý běh začíná s čistými daty.

`build`, `dev`, `test --local` a `verify --local` mohou přímo na počítači
spouštět autorský kód s přístupem k souborům a síti. Používejte je pouze
nad vlastními důvěryhodnými zdroji. Pro kontrolu cizího modulu používejte
`check` a `inspect` bez spuštění. I izolovaný test je vývojový nástroj.
Neslouží k provozu nedůvěryhodných modulů ve škole.

## Diagnostika a testování

Příkazy v pracovní kopii používají stejný cíl a případné další manifesty jako
`check`. Pro sestavení modulu doplňte do jeho kořene vlastní soubor LICENSE.

```sh
uv run --locked bodx inspect dist/library --against "$BOD"
uv run --locked bodx doctor dist/library --against "$BOD"
uv run --locked bodx test dist/library --against "$BOD"
uv run --locked bodx test dist/library --against "$BOD" --local --match '*identity*' --debug
```

- `inspect` vypisuje JSON s verzí, pořadím načítání a deklaracemi včetně rolí,
  tabulek a háčků API. Skutečná oprávnění uživatele určuje škola.
- `doctor` kontroluje nástroje, obraz Dockeru a přítomnost licence. U webové části potřebuje
  připravené zdroje bodu. Obě kontroly pracují bez importu modulu.
- `test` sestaví Python wheel v kontejneru. Z balíčku načte
  registraci a porovná verzi, identitu a manifest. Pak spustí unittest
  z `tests/test_*.py`. Nové moduly obsahují příklad `tests/test_plugin.py`.
  U starších modulů založte vlastní testy. Prázdný výběr, přeskočení celé
  sady a chyba testu vrátí nenulový kód. Vzor `--match` platí pro celé
  jméno testu. V debuggeru pdb před registrací zkuste `p name` a `c`.
  Pro zastavení uvnitř vlastního testu vložte dočasně `breakpoint()`.

Ladění vyžaduje `--local`. Místní testy používají prostředí bodx.
Parametr `--with-module` ověřuje metadata závislostí. Pro testy závislé
na hostiteli je potřeba samostatná vývojová instalace.

Pro přejímku kitu včetně Dockeru spusťte po stažení obrazu
`BODX_TEST_DOCKER=1 uv run --locked python -m unittest discover -s tests`.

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

### Místní balíček OCI

Příklad navazuje na sestavení Knihovny výše. Používá ORAS 1.5 a uloží jeden
manifest a jeho vrstvy do nového adresáře na disku. Nahraďte zdroj skutečnou
HTTPS adresou repozitáře, popis veřejným textem do 280 znaků a verzi a licenci
údaji svého vydání. Pro modul bez webu vynechte poslední argument `web`.

```sh
VERSION=0.1.0
SOURCE=https://demo.invalid/demo/library
OUT="$PWD/dist/oci"
mkdir "$OUT"
(
  cd dist/artifacts/library || exit 1
  oras push --oci-layout "$OUT/library:$VERSION" --export-manifest "$OUT/manifest.json" \
    --annotation "org.opencontainers.image.source=$SOURCE" \
    --annotation "org.opencontainers.image.description=Knihovna pro školu" \
    --annotation "org.opencontainers.image.version=$VERSION" \
    --annotation "org.opencontainers.image.licenses=MIT" \
    LICENSE module.json *.whl web
)
oras resolve --oci-layout "$OUT/library:$VERSION"
```

Zkontrolujte výstup a uchovejte otisk manifestu. Školní nástroj ověřuje
i vrstvu `web`. Pilot ji nespouští v aplikaci. Spouštět lze schválené
izolované úlohy podle pravidel školy.

### Vydání u autora

Další krok odešle balíček do vašeho registru. Pro místní zkoušku jej vynechte.
Nastavte `REPOSITORY` na adresu vlastního úložiště ve tvaru
`registry.example.org/demo/library` bez protokolu a značky. Po přihlášení
zveřejněte pouze prověřený obsah. Pro metadata použijte neměnný otisk.
Při chybě kopírování nebo neshodě otisků zastavte vydání.
V příkazu `pack` nahraďte `demo` svým ID vydavatele a MIT skutečnou licencí.

```sh
oras cp --from-oci-layout "$OUT/library:$VERSION" "$REPOSITORY:$VERSION" &&
  ARTIFACT="$REPOSITORY@$(oras resolve --oci-layout "$OUT/library:$VERSION")" &&
  oras manifest fetch "$ARTIFACT" --output "$OUT/downloaded.json" &&
  cmp "$OUT/manifest.json" "$OUT/downloaded.json"
```

Příkaz `pack` vytvoří nový soubor s metadaty. Poslední část cesty ke
sestavení musí odpovídat ID modulu. U místního výstupu `build` zkontroluje
manifest a verzi ve wheelu a u webové agendy také verzi a vstupy ve
`web/mf-manifest.json`. Verzi jádra přečte ze zadaného cíle. Vzdálený
artefakt nestahuje ani neověřuje.

```sh
uv run --locked bodx schema
uv run --locked bodx pack dist/artifacts/library --against "$BOD" \
  --publisher demo --version "$VERSION" --license MIT --artifact "$ARTIFACT" \
  --out dist/library-release.json
```

Nastavte `RELEASE=dist/library-release.json` a pokračujte
[podpisem metadat](#podepsání-metadat-pro-katalog). Do
[registru](https://github.com/bodhq/registry) předejte i podpis a manifest.
Schválení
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
uvx ruff@0.15.18 check src scripts examples tests
uvx ruff@0.15.18 format --check src scripts examples tests
uvx mypy@2.1.0 --python-executable .venv/bin/python src scripts examples/person_import
uv build --wheel
```

Wheel obsahuje příkaz `bodx` včetně šablon a rozhraní `Module`, `Release` a `Target`.
Ukázka CSV zůstává ve zdrojích. Při změně revize sdíleného balíčku ověřte
shodu s manifesty cílového vydání bodu.

## Podepsání metadat pro katalog

Použijte samostatný klíč Ed25519 a OpenSSH s podporou podpisů.
Předejte správci katalogu veřejný klíč odděleně od návrhu vydání.
Soukromý klíč uchovávejte mimo zdroje, výstup sestavení a registr.

Vytvořte jeden OCI manifest. Každý výstup sestavení na první úrovni
má vlastní vrstvu pojmenovanou podle souboru nebo adresáře. Patří sem
LICENSE, module.json, jeden wheel a u webové agendy také web. V anotacích
org.opencontainers.image uveďte version, licenses, source a description.
Před podpisem zkontrolujte původ, obsah a oprávnění balíčku.

```sh
oras manifest fetch "$ARTIFACT" --output dist/manifest.json
uv run --locked bodx sign "$RELEASE" --manifest dist/manifest.json \
  --key "$PUBLISHER_KEY" --out dist/release.sig
```

RELEASE je kanonický soubor z pack a ARTIFACT je jeho přesná adresa
včetně otisku. Nástroj kontroluje shodu otisku, verze a licence.
Podepisuje původní bajty metadat v prostoru bod-release-v1. Předává se
soubor vydání, manifest OCI a release.sig. Vydání zůstává u autora.
Podpis neurčuje, zda škola souhlasí s instalací nebo přístupem k datům.

## Kontrola převzatého vydání

Školní nástroj může po ověření OCI použít `bodx.sandbox.probe_release`.
Tato cesta přijímá přesné bajty wheelu a metadata. Zdrojový projekt již
nesestavuje. V dočasném kontejneru zkontroluje vstup, identitu, verzi a
manifest. K dispozici nejsou databáze školy ani testovací scénář. Výsledek
nenahrazuje posouzení zdrojů ani zkoušku s hostitelským API. Zpracování
webových aktiv a běžící služba nejsou součástí tohoto kroku.

## Licence a spolupráce

Bod vzniká jako maturitní projekt. Během jeho zpracování nepřijímáme externí příspěvky do nástroje. Vlastní moduly můžete vyvíjet odděleně. Podrobnosti najdete v [pravidlech projektu](CONTRIBUTING.md) a [licenci MIT](LICENSE). Do veřejných hlášení nevkládejte údaje školy, přístupové údaje ani neveřejné balíčky.

## Jednorázová úloha modulu

Volitelný vstup `bod_<id>.job_v1.run(request)` přijme objekt JSON a vrátí
objekt JSON. Manifest musí deklarovat oprávnění `<id>.jobs.run`. Je to údaj
pro schvalování, nikoli automatické přidělení práv uživateli. Správce vybírá
konkrétní modul, verzi a vstup mimo běžící školní aplikaci. Používejte jen
nezbytná data. Pro vývoj postačí syntetický příklad.

```python
def run(request):
    return {"count": len(request["rows"])}
```

Po kontrole podepsaného vydání může školní nástroj zavolat
`bodx.sandbox.run_job(release, wheel, request)`. Vrácené bajty jsou
nedůvěryhodný JSON. Nevkládejte je do HTML, příkazů ani automatických zápisů.
Oba směry mají limit 256 KiB v serializaci bodx. Při chybě nedostane hostitel
výpisy autora. Každý běh používá nový kontejner bez sítě, trvalých svazků,
hesel, klienta školní databáze nebo API bodu. K dispozici je standardní
knihovna Pythonu, registrace modulu a jeho vlastní wheel. Provoz na sdíleném
jádře Dockeru vyžaduje důvěryhodného správce a aktualizovaný izolovaný stroj.
