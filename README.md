# OnlineRetailUCI – ETL-pipeline

Et enkelt ETL-prosjekt (Extract, Transform, Load) som leser inn "Online Retail II"-datasettet fra en CSV-fil, renser og validerer dataene, og laster de godkjente radene inn i en staging-tabell i PostgreSQL. Rader som feiler under rensing blir ikke forkastet, men skrevet ut til en egen feil-mappe sammen med årsaken til at de feilet.

## Innhold

- [Forutsetninger](#forutsetninger)
- [Prosjektstruktur](#prosjektstruktur)
- [Oppsett](#oppsett)
- [Databaseoppsett](#databaseoppsett)
- [Kjøre pipelinen](#kjøre-pipelinen)
- [Feilhåndtering](#feilhåndtering)

## Forutsetninger

- Python 3.12 (eller nyere 3.x)
- PostgreSQL (testet med versjon 18), tilgjengelig via f.eks. pgAdmin 4
- Git
- IntelliJ IDEA (valgfritt, men prosjektet er satt opp for det)

## Prosjektstruktur

```
OnlineRetailUCI/
├── .venv/                  # Virtuelt Python-miljø (ikke i git)
├── data/
│   ├── online_retail_II.csv   # Rådata (CSV)
│   └── error/                 # Rader som feilet under transform() havner her
├── .env                    # Databasekredensialer (ikke i git)
├── .gitignore
├── etl.py                  # Selve ETL-scriptet
└── README.md
```

## Oppsett

1. **Klon repoet**

   ```powershell
   git clone <repo-url>
   cd OnlineRetailUCI
   ```

2. **Opprett og aktiver virtuelt miljø**

   Hvis `.venv` ikke allerede finnes:

   ```powershell
   python -m venv .venv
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
   pip install pandas psycopg2-binary python-dotenv
   ```

4. **Opprett `.env`-filen**

   Lag en fil kalt `.env` i prosjektroten med følgende innhold (juster verdiene til ditt oppsett):

   ```
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=Online Retail II UCI
   DB_USER=postgres
   DB_PASSWORD=ditt_passord
   ```

   Denne filen skal **aldri** committes til git – den ligger allerede i `.gitignore`.

## Databaseoppsett

Før scriptet kjøres må staging-tabellen finnes i databasen. Kjør følgende i Query Tool i pgAdmin (eller psql):

```sql
CREATE TABLE online_retail_staging (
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

Med `.venv` aktivert og `.env` på plass:

```powershell
python etl.py
```

Scriptet gjør da følgende, i rekkefølge:

1. **Extract** – leser `data/online_retail_II.csv` inn som en DataFrame (alt lest som tekst).
2. **Transform** – går gjennom radene én og én, trimmer tekstfelt, kaster om typer (heltall, desimaltall, dato) og håndterer manglende `Customer ID`. Rader som ikke lar seg rense samles opp separat.
3. **Load** – setter inn de godkjente radene i `online_retail_staging` med `executemany`.

Underveis skriver scriptet ut fremdrift til terminalen, blant annet antall rader som ble hentet, antall som ble godkjent, og antall som feilet.

> Tips: For en rask test, kjør pipelinen først mot et lite utvalg av CSV-filen (f.eks. de første 1000 radene) i stedet for hele datasettet, siden radvis prosessering av 1 million+ rader tar en del tid.

## Feilhåndtering

Rader som feiler under transformeringen (f.eks. ugyldig dato, tekst der det skal være et tall, eller andre datafeil) blir **ikke** forkastet stille. De samles opp og skrives til en egen CSV-fil under `data/error/`, navngitt med tidsstempel:

```
data/error/errors_20260917_160000.csv
```

Hver rad i denne filen inneholder de opprinnelige (urensede) verdiene pluss en ekstra kolonne, `error_reason`, som beskriver hvorfor raden feilet. Dette gjør det enkelt å gå tilbake og inspisere akkurat hvilke rader som ikke kom med i staging-tabellen, og hvorfor.
