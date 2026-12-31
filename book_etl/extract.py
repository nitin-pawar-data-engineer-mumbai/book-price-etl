"""Extract: download category pages and parse the raw book fields."""
import logging
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://books.toscrape.com/"
log = logging.getLogger(__name__)


def build_session():
    """Return a session that retries temporary failures with a growing delay."""
    retry = Retry(total=4, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = "book-price-etl (portfolio project)"
    return session


def get_soup(session, url):
    response = session.get(url, timeout=20)
    response.raise_for_status()
    # Pass bytes, not text: the server sends no charset and "£" would break.
    return BeautifulSoup(response.content, "html.parser")


def parse_categories(soup, page_url):
    links = soup.select("div.side_categories ul li ul li a")
    return [(a.get_text(strip=True), urljoin(page_url, a["href"])) for a in links]


def parse_books(soup, page_url, category):
    books = []
    for card in soup.select("article.product_pod"):
        link = card.select_one("h3 a")
        books.append(
            {
                "title": link["title"],
                "category": category,
                "price": card.select_one("p.price_color").get_text(strip=True),
                "rating": card.select_one("p.star-rating")["class"][1],
                "availability": card.select_one("p.availability").get_text(strip=True),
                "url": urljoin(page_url, link["href"]),
            }
        )
    return books


def parse_next_page(soup, page_url):
    link = soup.select_one("li.next a")
    return urljoin(page_url, link["href"]) if link else None


def extract(max_categories=None, delay=0.3):
    """Crawl every category, following pagination, and return raw records."""
    session = build_session()
    categories = parse_categories(get_soup(session, BASE_URL), BASE_URL)
    if not categories:
        raise RuntimeError("No categories found: the page layout may have changed")

    records = []
    for name, url in categories[:max_categories]:
        while url:
            soup = get_soup(session, url)
            records.extend(parse_books(soup, url, name))
            url = parse_next_page(soup, url)
            time.sleep(delay)
        log.info("%s done, %d books so far", name, len(records))
    return records
