"""python-etl-pipeline / etl_pipeline.py

A clean ETL pipeline: extract sales data from a CSV file (or a JSON API),
transform it with pandas, and load it into SQL via SQLAlchemy.

Usage:
    pip install pandas sqlalchemy
    python etl_pipeline.py
    python etl_pipeline.py --csv data/sales.csv --db sqlite:///sales.db
"""

import argparse
import logging
from pathlib import Path

import pandas as pd
import requests
from sqlalchemy import create_engine

# Defaults: override with --csv / --db, or edit these constants.
CSV_PATH = Path("data/sales.csv")
DB_URL = "sqlite:///sales.db"
TABLE_NAME = "sales"

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
)
logger = logging.getLogger(__name__)


def extract_csv(csv_path: Path) -> pd.DataFrame:
    """Extract: read sales rows from a CSV file.

    Falls back to a small built-in sample so the pipeline can be
    run end to end before any source file exists.
    """
    if csv_path.exists():
        logger.info("Extracting from CSV: %s", csv_path)
        return pd.read_csv(csv_path)

    logger.warning("CSV not found at %s - using built-in sample data", csv_path)
    return pd.DataFrame(
        [
            {"sale_id": 1, "sale_date": "2026-01-05", "product": "Wireless Mouse",
             "category": "Accessories", "quantity": 2, "unit_price": 29.99,
             "customer": "Ava Chen", "city": "Baltimore"},
            {"sale_id": 2, "sale_date": "2026-01-05", "product": "Laptop Stand",
             "category": "Accessories", "quantity": 1, "unit_price": 49.99,
             "customer": "Liam Patel", "city": "Washington"},
            {"sale_id": 3, "sale_date": "2026-01-06", "product": "Mechanical Keyboard",
             "category": "Electronics", "quantity": 1, "unit_price": 89.99,
             "customer": "Ava Chen", "city": "Baltimore"},
        ]
    )


def extract_api(url: str) -> pd.DataFrame:
    """Extract: fetch sales rows from a JSON API endpoint."""
    logger.info("Extracting from API: %s", url)
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return pd.DataFrame(response.json())


def transform(df: pd.DataFrame) -> pd.DataFrame:
    """Transform: clean the raw data and add derived columns."""
    logger.info("Transforming %d rows", len(df))

    # Drop rows with no sale id, then remove exact duplicates.
    df = df.dropna(subset=["sale_id"]).drop_duplicates()

    # Normalise text: trim whitespace and title-case names.
    for column in ("product", "category", "customer", "city"):
        if column in df.columns:
            df[column] = df[column].astype(str).str.strip().str.title()

    # Parse dates and coerce numbers, filling gaps sensibly.
    df["sale_date"] = pd.to_datetime(df["sale_date"], errors="coerce")
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0).astype(int)
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df["unit_price"] = df["unit_price"].fillna(df.groupby("product")["unit_price"].transform("median"))

    # Derived measure: one sale's total value.
    df["sales_amount"] = df["quantity"] * df["unit_price"]

    # Keep only usable rows and sort by date.
    df = df.dropna(subset=["sale_date", "unit_price"])
    return df.sort_values("sale_date").reset_index(drop=True)


def load(df: pd.DataFrame, db_url: str, table: str = TABLE_NAME) -> int:
    """Load: write the clean table to SQL via SQLAlchemy."""
    logger.info("Loading %d rows into %s (table %s)", len(df), db_url, table)
    engine = create_engine(db_url)
    rows = df.to_sql(table, engine, if_exists="replace", index=False)
    logger.info("Loaded %d rows", rows)
    return rows


def run(csv_path: Path = CSV_PATH, db_url: str = DB_URL, api_url: str | None = None) -> None:
    """Run the full pipeline: extract -> transform -> load."""
    raw = extract_api(api_url) if api_url else extract_csv(csv_path)
    clean = transform(raw)
    load(clean, db_url)
    logger.info(
        "ETL complete: %d rows loaded, total sales $%.2f",
        len(clean), clean["sales_amount"].sum(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the sales ETL pipeline.")
    parser.add_argument("--csv", type=Path, default=CSV_PATH, help="Input CSV file")
    parser.add_argument("--db", default=DB_URL, help="SQLAlchemy database URL")
    parser.add_argument("--api", default=None, help="Optional JSON API URL to extract from")
    args = parser.parse_args()
    run(csv_path=args.csv, db_url=args.db, api_url=args.api)
