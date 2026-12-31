"""Run the pipeline: python -m book_etl"""
import argparse
import logging
import os
from datetime import date
from pathlib import Path

from .extract import extract
from .load import load, price_changes
from .transform import transform


def main():
    parser = argparse.ArgumentParser(prog="book_etl", description=__doc__)
    parser.add_argument("--max-categories", type=int, help="limit for a quick run")
    parser.add_argument("--csv", default="output/books.csv", help="CSV output path")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    clean, rejected = transform(extract(args.max_categories))
    if clean.empty:
        raise SystemExit("No valid rows, nothing was loaded")

    engine = load(clean, os.getenv("DATABASE_URL", "sqlite:///books.db"), date.today())
    Path(args.csv).parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(args.csv, index=False)

    print(f"Loaded {len(clean)} books, rejected {len(rejected)}")
    changes = price_changes(engine)
    print(changes.to_string(index=False) if len(changes) else "No price changes yet")


if __name__ == "__main__":
    main()
