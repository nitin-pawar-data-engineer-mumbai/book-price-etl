# Book Price ETL

An ETL pipeline that scrapes book prices, cleans them with Pandas and stores a daily price history in SQL.

The source is [books.toscrape.com](https://books.toscrape.com), a public website made for scraping practice.

## How it works

| Step | File | What it does |
|---|---|---|
| Extract | `book_etl/extract.py` | Crawls every category and follows pagination with Requests and BeautifulSoup. Retries temporary errors. |
| Transform | `book_etl/transform.py` | Cleans text, converts prices and ratings to numbers, removes duplicates and separates invalid rows. |
| Load | `book_etl/load.py` | Saves books and one price per book per day through SQLAlchemy. |

Running the pipeline twice on the same day replaces that day's prices, so there are no duplicate rows. A SQL window function (`LAG`) lists the books whose price changed since the previous run.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m book_etl --max-categories 3   # quick run
python -m book_etl                      # all categories
```

The results go to `books.db` (SQLite) and `output/books.csv`.

To use MySQL, set `DATABASE_URL` first:

```bash
export DATABASE_URL="mysql+pymysql://user:password@localhost/books"
```

## Database

- `books`: id, url, title, category, rating
- `prices`: book_id, scraped_on, price_gbp, in_stock

## Tests

```bash
python -m pytest
```

The tests use saved HTML, so they need no internet connection. GitHub Actions runs them on every push. A manual run of the workflow also scrapes the live site and refreshes `sample_output/books.csv`.
