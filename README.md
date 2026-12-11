# python-etl-pipeline

A Python ETL pipeline: extract data from files and APIs, transform it with pandas, and load it into SQL.

## What this project does

`etl_pipeline.py` runs a complete, repeatable ETL job for sales data:

1. **Extract** — reads sales records from a CSV file (and, optionally, from a JSON API endpoint).
2. **Transform** — cleans the data with pandas: drops rows missing a sale id, trims and normalises text, parses dates, fills missing prices, removes duplicates and adds a `sales_amount` column (`quantity * unit_price`).
3. **Load** — writes the clean table to SQL (SQLite by default, via SQLAlchemy) so it can be queried or fed into a warehouse or dashboard.

The script logs each stage and a short summary (rows read, rows loaded, total sales), so a scheduled run is easy to monitor.

## Structure

```text
python-etl-pipeline/
├── README.md        # Project overview, setup and how to run it
└── etl_pipeline.py  # The ETL pipeline (extract / transform / load)
```

## How to run it

Requirements: Python 3.10+, pandas, SQLAlchemy.

```bash
pip install pandas sqlalchemy
python etl_pipeline.py
```

By default the pipeline reads `data/sales.csv` (or uses a small built-in sample if the file is not present) and loads the result into `sales.db`, table `sales`. To point it at your own data, edit the `CSV_PATH` and `DB_URL` constants at the top of `etl_pipeline.py`, or pass them as arguments:

```bash
python etl_pipeline.py --csv data/sales.csv --db sqlite:///sales.db
```

Then check the load:

```bash
python -c "import sqlite3; print(sqlite3.connect('sales.db').execute('SELECT COUNT(*), SUM(sales_amount) FROM sales').fetchall())"
```

## Skills demonstrated

- Python ETL design: extract, transform and load as separate, testable functions
- pandas data cleaning: missing values, duplicates, type conversion and derived columns
- Loading data to SQL with SQLAlchemy, including `to_sql` and `if_exists='replace'`
- Logging, command-line arguments and defensive coding (a pipeline that fails loudly instead of silently loading bad data)
- Structuring a small data project so it is reproducible and easy to schedule
