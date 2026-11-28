"""Central configuration for the scraper."""
from pathlib import Path

BASE_URL = "http://books.toscrape.com/"
ROOT_DIR = Path(__file__).resolve().parent.parent
STATE_FILE = ROOT_DIR / "scraper_state.json"
OUTPUT_DIR = ROOT_DIR / "output"
CSV_FILE = OUTPUT_DIR / "books.csv"
JSON_FILE = OUTPUT_DIR / "books.json"
MEDIA_DIR = ROOT_DIR / "media"
LOG_FILE = ROOT_DIR / "scraper.log"

TARGET_PAGES = 5          # 5 consecutive catalog pages -> 100 books
MAX_RETRIES = 3
BACKOFF_BASE = 2.0        # delays: ~2s, ~4s, ~8s (+ small random jitter)
MIN_DELAY = 1.0           # polite jitter between requests
MAX_DELAY = 2.5
TIMEOUT = 15
TOP_N_IMAGES = 10

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}
