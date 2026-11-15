import os
import csv
import time
from pathlib import Path
from datetime import datetime

import pandas as pd
import psycopg2
from dotenv import load_dotenv

load_dotenv()

CSV_PATH = "../A) data/online_retail_II.csv"
ERROR_DIR = "../A) data/error"
SQL_PATH = Path(__file__).parent / "sql" / "onlineRetailUci.sql"


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
    )


def extract(path):
    return pd.read_csv(path, dtype=str)


def clean_row(row):
    try:
        invoice = row["Invoice"].strip()
        stock_code = row["StockCode"].strip()
        description = row["Description"].strip() if pd.notna(row["Description"]) else None
        country = row["Country"].strip()

        quantity = int(row["Quantity"])
        price = float(row["Price"])
        invoice_date = datetime.strptime(row["InvoiceDate"].strip(), "%Y-%m-%d %H:%M:%S")

        raw_customer_id = row["Customer ID"]
        if pd.isna(raw_customer_id) or raw_customer_id.strip() == "":
            customer_id = None
        else:
            customer_id = int(float(raw_customer_id))

        return {
            "invoice": invoice, "stock_code": stock_code, "description": description,
            "quantity": quantity, "invoice_date": invoice_date, "price": price,
            "customer_id": customer_id, "country": country,
        }, None

    except (ValueError, KeyError, AttributeError) as e:
        return None, str(e)


def transform(df):
    good_rows, error_rows = [], []
    for _, row in df.iterrows():
        cleaned, reason = clean_row(row)
        if cleaned is not None:
            good_rows.append(cleaned)
        else:
            bad = row.to_dict()
            bad["error_reason"] = reason
            error_rows.append(bad)
    return good_rows, error_rows


def write_errors(error_rows):
    if not error_rows:
        return
    os.makedirs(ERROR_DIR, exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    path = os.path.join(ERROR_DIR, f"errors_{timestamp}.csv")

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(error_rows[0].keys()))
        writer.writeheader()
        writer.writerows(error_rows)
    print(f"Wrote {len(error_rows)} failed rows to {path}")


def load(good_rows, conn):
    if not good_rows:
        print("No rows to load.")
        return
    insert_sql = """
                 INSERT INTO online_retail
                 (invoice, stock_code, description, quantity, invoice_date, price, customer_id, country)
                 VALUES (%(invoice)s, %(stock_code)s, %(description)s, %(quantity)s,
                         %(invoice_date)s, %(price)s, %(customer_id)s, %(country)s)
                 """
    with conn.cursor() as cur:
        cur.execute(SQL_PATH.read_text(encoding="utf-8"))
        cur.execute("TRUNCATE online_retail")
        cur.executemany(insert_sql, good_rows)
    conn.commit()
    print(f"Loaded {len(good_rows)} rows into online_retail.")
    print("2/2 complete")


def main():
    df = extract(CSV_PATH)
    print(f"Extracted {len(df)} rows from CSV.")
    print(f"This process may take a while.")
    print(f"Running...")

    good_rows, error_rows = transform(df)
    print(f"{len(good_rows)} rows passed cleaning, {len(error_rows)} rows failed.")
    print(f"1/2 complete")
    print(f"Running...")

    write_errors(error_rows)

    conn = get_connection()
    try:
        load(good_rows, conn)
    finally:
        conn.close()
        print(f"Process completed.")


if __name__ == "__main__":
    main()