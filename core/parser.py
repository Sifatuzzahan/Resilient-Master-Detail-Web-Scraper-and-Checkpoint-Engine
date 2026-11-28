"""HTML parsing + sanitising for catalog pages and product detail pages."""
import hashlib
import re
from urllib.parse import urldefrag, urljoin

RATING_MAP = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def canonical_url(url):
    """Absolute URL without fragment - the single identity of a product."""
    return urldefrag(url)[0]


def make_item_id(url):
    """Deterministic short SHA-256 hash of the canonical product URL."""
    return hashlib.sha256(canonical_url(url).encode("utf-8")).hexdigest()[:12]


def parse_catalog(soup, page_url):
    """Return (list of product detail URLs, next page URL or None).

    The next page is discovered from the <li class="next"><a href> element,
    so no page URL is ever hardcoded.
    """
    links = []
    for a in soup.select("article.product_pod h3 a[href]"):
        links.append(canonical_url(urljoin(page_url, a["href"])))
    nxt = soup.select_one("li.next > a[href]")
    next_url = canonical_url(urljoin(page_url, nxt["href"])) if nxt else None
    return links, next_url


def _clean_price(text):
    cleaned = re.sub(r"[^0-9.]", "", text or "")
    return float(cleaned)


def _parse_rating(soup):
    tag = soup.select_one("p.star-rating")
    for cls in (tag.get("class", []) if tag else []):
        if cls in RATING_MAP:
            return RATING_MAP[cls]
    raise ValueError("rating not found")


def _parse_stock(soup):
    tag = soup.select_one("p.availability")
    text = " ".join(tag.get_text().split()) if tag else ""
    m = re.search(r"\((\d+)\s+available\)", text)
    qty = int(m.group(1)) if m else 0
    return qty, ("in stock" in text.lower() and qty > 0)


def parse_detail(soup, url):
    """Extract and sanitise one product record from its detail page."""
    url = canonical_url(url)
    title = soup.select_one("div.product_main h1").get_text(strip=True)

    table = {}
    for row in soup.select("table.table-striped tr"):
        th, td = row.find("th"), row.find("td")
        if th and td:
            table[th.get_text(strip=True)] = td.get_text(strip=True)

    crumbs = soup.select("ul.breadcrumb li a")
    category = crumbs[2].get_text(strip=True) if len(crumbs) >= 3 else ""

    stock_qty, in_stock = _parse_stock(soup)
    img = soup.select_one("div.item.active img, #product_gallery img")

    return {
        "item_id": make_item_id(url),
        "title": title,
        "upc": table.get("UPC", ""),
        "category": category,
        "price_gbp": _clean_price(soup.select_one("p.price_color").get_text()),
        "rating_stars": _parse_rating(soup),
        "stock_quantity": stock_qty,
        "in_stock": in_stock,
        "source_url": url,
        "image_url": canonical_url(urljoin(url, img["src"])) if img else "",
    }
