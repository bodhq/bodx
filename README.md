# Vývojářský nástroj bodx

Vývojářský nástroj `bodx` připraví ukázkový
převod CSV osob do polí vestavěného profilu. Pracuje pouze se soubory.
Školní instalace tyto ZIP archivy nenačítá. Příkazy nic nepublikují,
nepřipojují se ke školnímu API a nemění oprávnění uživatelů.

## První balíček

Použijte Python 3.12 a uv. Příkazy spouštějte z kořene tohoto repozitáře.
Zdrojové soubory bodu nepotřebujete. Pracovní adresář `dist/bodx/osoby`
musí být nový. Pro přiloženou ukázku použijeme licenci projektu.

```sh
uv sync --locked
uv run --locked bodx init demo/osoby dist/bodx/osoby --license LICENSE
uv run --locked bodx check dist/bodx/osoby
uv run --locked bodx preview dist/bodx/osoby
uv run --locked bodx pack dist/bodx/osoby --out dist/bodx/balicky
uv run --locked bodx index dist/bodx/balicky/*.zip --out dist/bodx/balicky/index.json
```

`init` založí tři soubory. Žádné jiné soubory ani symbolické odkazy do
adresáře profilu nepatří. Limit je 128 KiB pro každý soubor.

| Soubor | Obsah |
| --- | --- |
| `profile.json` | Identita `vydavatel/název`, verze balíčku, revize mapování, verze zdrojového formátu, cílový profil a požadavky na školu. |
| `sample.csv` | Hlavička a dvě [smyšlené osoby](src/bodx/example.json) se shodným jménem a odlišnými identifikátory. |
| `LICENSE` | Text licence v UTF-8. Pro vlastní podklady musíte zvolit licenci, kterou máte právo použít. |

## Vlastní názvy sloupců

V `profile.json` změňte hodnoty v `columns` podle hlavičky zdrojového CSV.
Klíčem je cílové pole. Při změně názvu sloupce upravte i hlavičku
`sample.csv`. Ostatní řádky ponechte ve stejném pořadí a bez úprav.

```json
{
  "external_id": "Kód",
  "first_name": "Jméno",
  "last_name": "Příjmení",
  "role": "Role"
}
```

Tomuto mapování odpovídá hlavička `Kód;Jméno;Příjmení;Role`. Příkaz
`preview` vypíše výsledné záznamy jako JSON až po porovnání se vzorem.
Do souborů ani názvů sloupců nevkládejte údaje skutečné školy.

Pravidla pro tvar deklarace získáte příkazem `uv run --locked bodx schema`.
Zdrojové názvy sloupců se nesmějí opakovat. `check` navíc ověří vzorový
převod. Nástroj čte [pravidla importu](src/bodx/target.json) přibalená
k této verzi. Výsledek platí pro uvedený kontrakt. Stav konkrétní školy
nástroj nezjišťuje.

## Archiv a místní index

`pack` přidá k uvedeným souborům `expected.json` s výsledkem převodu.
Cílový archiv nesmí existovat. Při změně mapování zvyšte jeho `revision`
i verzi balíčku `version`. Verze balíčku má tři číselné části. Pole
`source_version` popisuje verzi zdrojového exportu.

`index` zkontroluje každý archiv v paměti, zopakuje převod a porovná archiv
s novým sestavením. Zapíše název archivu, otisk SHA-256, popis profilu,
název souboru s licencí a stav `unreviewed`. Jeden identifikátor smí mít
více verzí. Každá dvojice identifikátoru a verze smí být v indexu jen jednou.

Při dalším sestavení předejte všechny archivy včetně původních a dřívější
index vytvořený pro stejný kontrakt. Tím zapnete kontrolu, že žádné dřívější
vydání nechybí a nezměnilo se. Výsledek patří do nového souboru.

```sh
uv run --locked bodx index dist/bodx/balicky/*.zip \
  --previous dist/bodx/balicky/index.json \
  --out dist/bodx/balicky/index-2.json
```

Index neprokazuje původ balíčku, souhlas školy ani právo šířit přiložené
materiály. Kontrola licence ověřuje jen přítomnost neprázdného textu.
Před předáním zkontrolujte také celý obsah deklarace, ukázky a licence.

## Údržba a sestavení

Soubor `src/bodx/target.json` vzniká v repozitáři bodu příkazem
`python3 -m scripts.bodx.export ../extension-kit/src/bodx/target.json`.
Při změně pravidel zkontrolujte rozdíl, podporu polí a ukázku. Přepínač
`--expect-contract` před názvem příkazu porovná SHA-256 tohoto souboru
s požadovaným otiskem. Registr navíc vyžaduje konkrétní verzi nástroje.

Po synchronizaci prostředí spusťte z kořene tohoto repozitáře kontroly
a sestavte instalační balíček pro Python.

```sh
uv lock --check
uvx ruff check src
uvx ruff format --check src
uvx mypy --python-executable .venv/bin/python src
uv build --wheel
```

Soubor `.whl` v `dist/` obsahuje příkaz `bodx`, pravidla i smyšlený
vzor. K instalaci do připraveného prostředí použijte
`uv pip install dist/*.whl`, pokud v adresáři máte právě jedno vydání.
