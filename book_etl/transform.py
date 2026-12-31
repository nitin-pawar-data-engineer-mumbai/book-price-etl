"""Transform: clean, type and validate the raw records with Pandas."""
import logging

import pandas as pd

RATINGS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}
COLUMNS = ["url", "title", "category", "price_gbp", "rating", "in_stock"]
log = logging.getLogger(__name__)


def transform(records):
    """Return (clean, rejected) data frames."""
    df = pd.DataFrame(records)
    df["title"] = df["title"].str.replace(r"\s+", " ", regex=True).str.strip()
    df["price_gbp"] = pd.to_numeric(
        df["price"].str.extract(r"(\d+(?:\.\d+)?)", expand=False), errors="coerce"
    )
    df["rating"] = df["rating"].map(RATINGS)
    df["in_stock"] = df["availability"].str.contains("In stock", case=False, na=False)

    df = df.drop_duplicates(subset="url")
    valid = df["title"].ne("") & df["price_gbp"].gt(0) & df["rating"].notna()
    clean, rejected = df[valid].copy(), df[~valid].copy()
    clean["rating"] = clean["rating"].astype(int)

    log.info("%d clean rows, %d rejected rows", len(clean), len(rejected))
    return clean[COLUMNS].reset_index(drop=True), rejected.reset_index(drop=True)
