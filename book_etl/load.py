"""Load: store books and one price per book per day through SQLAlchemy."""
import pandas as pd
from sqlalchemy import (
    Boolean, Column, Date, ForeignKey, Integer, MetaData, Numeric, String, Table,
    create_engine, delete, insert, select, text,
)

metadata = MetaData()

books = Table(
    "books", metadata,
    Column("id", Integer, primary_key=True),
    Column("url", String(500), unique=True, nullable=False),
    Column("title", String(500), nullable=False),
    Column("category", String(100), nullable=False),
    Column("rating", Integer, nullable=False),
)

prices = Table(
    "prices", metadata,
    Column("book_id", ForeignKey("books.id"), primary_key=True),
    Column("scraped_on", Date, primary_key=True),
    Column("price_gbp", Numeric(8, 2), nullable=False),
    Column("in_stock", Boolean, nullable=False),
)

# Compares each price with the previous one stored for the same book.
PRICE_CHANGES = text("""
    SELECT title, scraped_on, previous_price, price_gbp
    FROM (
        SELECT b.title, p.scraped_on, p.price_gbp,
               LAG(p.price_gbp) OVER (
                   PARTITION BY p.book_id ORDER BY p.scraped_on
               ) AS previous_price
        FROM prices p JOIN books b ON b.id = p.book_id
    ) history
    WHERE previous_price IS NOT NULL AND previous_price <> price_gbp
    ORDER BY scraped_on, title
""")


def load(df, db_url, scraped_on):
    """Save one day of data. Running twice on the same day replaces that day."""
    engine = create_engine(db_url)
    metadata.create_all(engine)
    with engine.begin() as conn:
        known = set(conn.scalars(select(books.c.url)))
        new = df.loc[~df["url"].isin(known), ["url", "title", "category", "rating"]]
        if not new.empty:
            conn.execute(insert(books), new.to_dict("records"))

        ids = {row.url: row.id for row in conn.execute(select(books.c.url, books.c.id))}
        rows = [
            {
                "book_id": ids[r.url],
                "scraped_on": scraped_on,
                "price_gbp": r.price_gbp,
                "in_stock": bool(r.in_stock),
            }
            for r in df.itertuples()
        ]
        conn.execute(delete(prices).where(prices.c.scraped_on == scraped_on))
        if rows:
            conn.execute(insert(prices), rows)
    return engine


def price_changes(engine):
    return pd.read_sql(PRICE_CHANGES, engine)
