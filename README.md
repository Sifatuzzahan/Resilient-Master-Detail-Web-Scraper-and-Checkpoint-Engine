# Resilient Master-Detail Web Scraper & Checkpoint Engine

A fault-tolerant, checkpoint-enabled Python scraper that collects **100 unique book records**
across **5 consecutive catalog pages** of a practice website, using two-stage (master → detail)
scraping, dynamic "next" button pagination, exponential backoff and resumable state.

## Target source
**Books to Scrape** – <http://books.toscrape.com/> – a sandbox site built specifically for
scraping practice. Requests are rate-limited with randomised 1.0–2.5 s jitter delays.

## Features (mapped to the assignment)
| # | Requirement | Where |
|---|-------------|-------|
| 1 | Dynamic pagination via the `next` link (no hardcoded `page-N.html`) | `core/parser.py::parse_catalog`, `core/scraper.py::run` |
| 2 | Master-detail scraping (catalog → product page) | `core/scraper.py::_scrape_details`, `core/parser.py::parse_detail` |
| 3 | Exactly 100 unique records over 5 pages | `TARGET_PAGES = 5` in `core/config.py` |
| 4 | Sanitised fields (`item_id`, title, upc, category, price_gbp, rating_stars, stock_quantity, in_stock, source_url) | `core/parser.py` |
| 5 | Realistic headers (User-Agent, Accept-Language, Referer) + jitter sleep | `core/http_client.py` |
| 6 | Exponential backoff, `max_retries=3` (RequestException, timeout, 429, 500/502/503/504) | `core/http_client.py::get` |
| 7 | Checkpoint file `scraper_state.json` | `core/checkpoint.py` |
| 8 | Schema validation, malformed items logged, never crash | `core/validator.py` |
| 9 | CSV + JSON output and console summary | `core/storage.py`, `core/summary.py` |
| 10 | Duplicate prevention via deterministic SHA-256 `item_id` | `core/parser.py::make_item_id`, `core/checkpoint.py` |
| ⭐ | Bonus: top-10 highest-rated covers → `media/`, path in CSV (`cover_image_path`) | `core/storage.py::download_top_covers` |

## Project structure
```
Resilient-Master-Detail-Web-Scraper-and-Checkpoint-Engine/
├── main.py                # CLI entry point
├── requirements.txt
├── README.md
├── core/
│   ├── scraper.py         # master-detail engine + dynamic pagination
│   ├── http_client.py     # headers, jitter, exponential backoff
│   ├── checkpoint.py      # scraper_state.json (atomic writes)
│   ├── parser.py          # HTML parsing, cleaning, item_id hashing
│   ├── validator.py       # schema validation
│   ├── storage.py         # CSV/JSON + cover image download
│   ├── summary.py         # console analytics
│   └── config.py          # settings
├── output/                # books.csv, books.json (generated)
├── media/                 # top-10 cover images (generated)
└── screenshots/           # terminal + output screenshots
```

## Installation
Requires **Python 3.9+**.
```bash
git clone https://github.com/<your-username>/Resilient-Master-Detail-Web-Scraper-and-Checkpoint-Engine.git
cd Resilient-Master-Detail-Web-Scraper-and-Checkpoint-Engine
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```
**Dependencies:** `requests`, `beautifulsoup4`.

## Run
```bash
python main.py                    # normal run (resumes automatically if state exists)
python main.py --fresh            # delete checkpoint and start over
python main.py --no-images        # skip the bonus cover download
python main.py --stop-after 30    # DEMO: simulate a crash after 30 new books
```
Outputs: `output/books.csv`, `output/books.json`, `media/*.jpg`, `scraper_state.json`, `scraper.log`.

### Demonstrating checkpoint recovery (for the screenshots)
```bash
python main.py --fresh --stop-after 30   # 1st run: "crashes" mid-way (page 2)
python main.py                           # 2nd run: resumes from page 2, no duplicates
```

## Checkpoint recovery explained
`scraper_state.json` stores:
* `completed_pages` – catalog pages fully processed
* `scraped_item_ids` / `records` – every validated book (keyed by `item_id`)
* `failed_item_ids` – malformed items (logged, not retried forever)
* `next_page_url` – where the next run should start

After **every book** the state is written to a temp file and swapped in with `os.replace`
(atomic), so a crash or Ctrl+C can never corrupt it. On start-up the scraper loads the state and
begins at the page stored in `next_page_url`. For a half-finished page it re-reads the catalog
page but **skips every product whose `item_id` is already saved**, so nothing is scraped twice.
If a network failure prevents a page from finishing, the page is *not* marked completed, so the
next run retries only the missing books. When all 5 pages are done, a re-run just regenerates
the outputs.

## How it works (viva notes)
**Dynamic pagination.** Each catalog page is parsed and the `<li class="next"><a href>` link is
resolved with `urljoin`. That URL becomes the next page – no page number is ever built by hand.
The loop stops when there is no `next` link or 5 pages are done.

**Master-detail parsing.** Stage 1 (master) collects the product links from each catalog page.
Stage 2 (detail) opens each product page to get data the listing lacks: UPC, category
(breadcrumb), exact stock count (`In stock (X available)` → integer) and the cover URL.

**Exponential backoff.** On `RequestException`, timeout, `429`, or `500/502/503/504` the client
waits `2 × 2^attempt` seconds (+ small random jitter) → ≈2 s, 4 s, 8 s, for at most
`max_retries = 3` retries. A `Retry-After` header on 429 is honoured. Permanent 4xx errors
(e.g. 404) are not retried. Exhausted retries raise `FetchError`, which the scraper handles
without crashing.

**Deterministic `item_id`.** `sha256(canonical_product_url)[:12]` – the same URL always gives the
same ID, which is what makes de-duplication across resumed runs reliable.

## CSV columns
`item_id, title, upc, category, price_gbp, rating_stars, stock_quantity, in_stock, source_url, image_url, cover_image_path`

## Screenshots
Add your screenshots to the `screenshots/` folder:

![First run (interrupted)](screenshots/01_first_run_interrupted.png)
![Resumed run](screenshots/02_resumed_run.png)
![Resumed run - final result](screenshots/03_resumed_run_final_result.png)
![CSV output](screenshots/04_csv_file.png)
![JSON output](screenshots/05_json.png)

## Ethics
Only the permitted practice site `books.toscrape.com` is scraped, with polite jitter delays and
retry backoff. Do not point this scraper at sites that forbid automated access.
