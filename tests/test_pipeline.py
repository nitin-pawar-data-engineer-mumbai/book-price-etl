from datetime import date

from bs4 import BeautifulSoup

from book_etl.extract import parse_books, parse_categories, parse_next_page
from book_etl.load import load, price_changes
from book_etl.transform import transform

PAGE = "https://books.toscrape.com/catalogue/category/books/travel_2/index.html"
HTML = """
<div class="side_categories"><ul><li><a href="../books_1/index.html">Books</a>
  <ul><li><a href="../travel_2/index.html"> Travel </a></li></ul></li></ul></div>
<article class="product_pod"><p class="star-rating Three"></p>
  <h3><a href="../../../a-book_1/index.html" title="A  Book">A ...</a></h3>
  <p class="price_color">£51.77</p>
  <p class="instock availability"> In stock </p></article>
<ul><li class="next"><a href="page-2.html">next</a></li></ul>
"""


def record(**changes):
    base = {"title": "A Book", "category": "Travel", "price": "£51.77",
            "rating": "Three", "availability": "In stock", "url": "u1"}
    return {**base, **changes}


def test_parse_page():
    soup = BeautifulSoup(HTML, "html.parser")
    assert [name for name, _ in parse_categories(soup, PAGE)] == ["Travel"]
    assert parse_next_page(soup, PAGE).endswith("/travel_2/page-2.html")
    book = parse_books(soup, PAGE, "Travel")[0]
    assert book["price"] == "£51.77"
    assert book["rating"] == "Three"
    assert book["url"] == "https://books.toscrape.com/catalogue/a-book_1/index.html"


def test_transform_cleans_deduplicates_and_rejects():
    clean, rejected = transform(
        [record(title=" A   Book "), record(), record(url="u2", price="N/A")]
    )
    assert clean.to_dict("records") == [
        {"url": "u1", "title": "A Book", "category": "Travel",
         "price_gbp": 51.77, "rating": 3, "in_stock": True}
    ]
    assert list(rejected["url"]) == ["u2"]


def test_load_is_repeatable_and_finds_price_changes(tmp_path):
    db = f"sqlite:///{tmp_path / 'test.db'}"
    day_one, _ = transform([record()])
    day_two, _ = transform([record(price="£45.00")])
    load(day_one, db, date(2026, 1, 1))
    load(day_one, db, date(2026, 1, 1))
    engine = load(day_two, db, date(2026, 1, 2))

    changes = price_changes(engine)
    assert len(changes) == 1
    assert float(changes.loc[0, "previous_price"]) == 51.77
    assert float(changes.loc[0, "price_gbp"]) == 45.0
