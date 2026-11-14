# OnlineRetailUCI – ETL-pipeline

Et enkelt ETL-prosjekt (Extract, Transform, Load) som leser inn "Online Retail II"-datasettet fra en CSV-fil, renser og validerer dataene, og laster de godkjente radene inn i en staging-tabell (`online_retail`) i PostgreSQL. Rader som feiler under rensing blir ikke forkastet, men skrevet ut til en egen feil-mappe sammen med årsaken til at de feilet.

## Innhold

- [Forutsetninger](#forutsetninger)
- [Prosjektstruktur](#prosjektstruktur)
- [Oppsett](#oppsett)
- [Databaseoppsett](#databaseoppsett)
- [Kjøre pipelinen](#kjøre-pipelinen)
- [Feilhåndtering](#feilhåndtering)

## Forutsetninger

- Python <= 3.12
- PostgreSQL (testet med versjon 18), tilgjengelig via f.eks. pgAdmin 4
- Git
- IntelliJ IDEA (valgfritt, men prosjektet er satt opp for det)

## Prosjektstruktur TODO: Oppdater denne

```
OnlineRetailUCI/
├── .venv/                  # Virtuelt Python-miljø (ikke i git)
├── data/
│   ├── online_retail_II.csv   # Rådata (CSV)
│   └── error/                 # Rader som feilet under transform() havner her
├── sql/
│   └── onlineRetailUci.sql    # Oppretter tabellen online_retail (kjøres av etl.py)
├── .env                    # Databasekredensialer (ikke i git)
├── .gitignore
├── etl.py                  # Selve ETL-scriptet
└── README.md
```

## Oppsett

1. **Klon repoet**

   ```powershell
   git clone https://github.com/hcklive/OnlineRetailUCI
   cd OnlineRetailUCI
   ```

2. **Opprett og aktiver virtuelt miljø**

   Hvis `.venv` ikke allerede finnes:

   ```powershell
   python3.12 -m venv .venv
   ```

   Aktiver det:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

   Du skal se `(.venv)` foran prompten i terminalen når det er aktivert. Hvis PowerShell nekter å kjøre scriptet, kjør først:

   ```powershell
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
   ```

3. **Installer avhengigheter**

   ```powershell
   pip install .
   ```

4. **Opprett `.env`-filen**

   Lag en fil kalt `.env` i prosjektroten med følgende innhold (juster verdiene til ditt oppsett):

   ```
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=Online Retail II UCI
   DB_USER=postgres
   DB_PASSWORD= <DITT POSTGRESQL PASSORD>
   ```

   Denne filen skal **aldri** committes til git – den ligger allerede i `.gitignore`.

5. **Åpne Power BI-rapporten**

   Rapporten ligger i `dashboard/OnlineRetailUCI.pbix`. Kjør `python etl.py` først, slik at tabellen `online_retail` er fylt.

   1. Installer [Power BI Desktop](https://powerbi.microsoft.com/desktop/) og åpne `.pbix`-filen.
   2. Gå til **Hjem → Transformer data → Innstillinger for datakilde** og sjekk at **Server** er `localhost` og **Database** er `Online Retail II UCI` (samme som i `.env`).
   3. Logg inn under **Database**-fanen med brukernavn og passordet ditt fra `.env`.
   4. Klikk **Oppdater** for å laste inn dataene på nytt.

   

## Databaseoppsett

Du trenger bare en tom database. Tabellen opprettes automatisk når scriptet kjøres, så du trenger ikke lage den selv.

1. Åpne pgAdmin, høyreklikk **Databases → Create → Database**, og kall den `Online Retail II UCI` (samme navn som `DB_NAME` i `.env`).
2. Tabellen `online_retail` opprettes av `etl.py` ut fra `sql/onlineRetailUci.sql`, som inneholder:

```sql
CREATE TABLE IF NOT EXISTS online_retail (
    invoice       TEXT,
    stock_code    TEXT,
    description   TEXT,
    quantity      INTEGER,
    invoice_date  TIMESTAMP,
    price         NUMERIC(10,2),
    customer_id   INTEGER,
    country       TEXT
);
```

## Kjøre pipelinen

Med `.venv` aktivert, `.env` på plass og databasen opprettet:

```powershell
python etl.py
```

Scriptet gjør da følgende, i rekkefølge:

1. **Extract** – leser `data/online_retail_II.csv` inn som en DataFrame (alt lest som tekst).
2. **Transform** – går gjennom radene én og én, trimmer tekstfelt, kaster om typer (heltall, desimaltall, dato) og håndterer manglende `Customer ID` (blir `NULL`). Rader som ikke lar seg rense samles opp separat.
3. **Load** – oppretter tabellen `online_retail` fra `sql/onlineRetailUci.sql` hvis den ikke finnes, tømmer den (`TRUNCATE`) slik at scriptet kan kjøres flere ganger uten duplikater, og setter inn de godkjente radene med `executemany`. Alt skjer i én transaksjon: feiler noe underveis, rulles tabellen tilbake til slik den var.

Underveis skriver scriptet ut fremdrift til terminalen, blant annet antall rader som ble hentet, antall som ble godkjent, og antall som feilet. På hele datasettet (ca. 1 million rader) kan dette ta en stund.

## Feilhåndtering

Rader som feiler under transformeringen (f.eks. ugyldig dato, tekst der det skal være et tall, eller andre datafeil) blir **ikke** forkastet stille. De samles opp og skrives til en egen CSV-fil under `data/error/`, navngitt med tidsstempel:

```
data/error/errors_20260917_160000.csv
```

Hver rad i denne filen inneholder de opprinnelige (urensede) verdiene pluss en ekstra kolonne, `error_reason`, som beskriver hvorfor raden feilet. Dette gjør det enkelt å gå tilbake og inspisere akkurat hvilke rader som ikke kom med i tabellen, og hvorfor. Hvis ingen rader feiler, opprettes ingen feilfil.