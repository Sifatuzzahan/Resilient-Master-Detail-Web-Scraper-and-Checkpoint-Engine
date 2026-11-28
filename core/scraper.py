"""Two-stage (master-detail) scraper with dynamic pagination and checkpointing."""
import logging

from . import config
from .checkpoint import Checkpoint
from .http_client import FetchError, HttpClient
from .parser import make_item_id, parse_catalog, parse_detail
from .validator import validate

log = logging.getLogger(__name__)


class SimulatedInterrupt(Exception):
    """Used by --stop-after to demonstrate checkpoint recovery."""


class BookScraper:
    def __init__(self, client: HttpClient, checkpoint: Checkpoint,
                 start_url=config.BASE_URL, target_pages=config.TARGET_PAGES,
                 stop_after=None):
        self.client = client
        self.cp = checkpoint
        self.start_url = start_url
        self.target_pages = target_pages
        self.stop_after = stop_after      # demo: abort after N new books
        self._new_books = 0

    def run(self):
        # Resume from the last unfinished page, otherwise start at the beginning.
        url = self.cp.next_page_url or self.start_url
        referer = None
        if self.cp.pages_done:
            log.info("RESUMING from checkpoint -> %s (pages done: %d)", url, self.cp.pages_done)

        # ---- Stage 1 (master): follow the "next" button page by page ----
        while url and self.cp.pages_done < self.target_pages:
            log.info("Catalog page %d/%d: %s", self.cp.pages_done + 1, self.target_pages, url)
            try:
                soup = self.client.get_soup(url, referer)
            except FetchError as exc:
                log.error("Cannot load catalog page, stopping (re-run to resume): %s", exc)
                break
            detail_urls, next_url = parse_catalog(soup, url)
            self.cp.set_next(url)   # remember the page we are working on

            page_complete = self._scrape_details(detail_urls, referer=url)
            if not page_complete:
                log.warning("Page not fully scraped - checkpoint keeps it as unfinished.")
                break

            self.cp.complete_page(url, next_url)
            referer, url = url, next_url

        return self.cp.records()

    # ---- Stage 2 (detail): open every product page ----------------------
    def _scrape_details(self, detail_urls, referer):
        complete = True
        for durl in detail_urls:
            item_id = make_item_id(durl)
            if self.cp.has_item(item_id):             # dedup across resumed runs
                log.debug("Skip already scraped %s", item_id)
                continue
            if self.stop_after is not None and self._new_books >= self.stop_after:
                raise SimulatedInterrupt(f"Simulated crash after {self._new_books} books")
            try:
                soup = self.client.get_soup(durl, referer)
                record = parse_detail(soup, durl)
            except FetchError as exc:
                log.error("Network failure on %s: %s", durl, exc)
                complete = False                       # retry on next run
                continue
            except Exception as exc:                   # malformed HTML
                log.error("Malformed item %s: %s", durl, exc)
                self.cp.add_failed(item_id, f"parse error: {exc}")
                continue

            problems = validate(record)
            if problems:
                log.error("Invalid record %s (%s): %s", item_id, durl, "; ".join(problems))
                self.cp.add_failed(item_id, "; ".join(problems))
                continue

            self.cp.add_record(record)
            self._new_books += 1
            log.info("  [%03d] %s | £%.2f | %d* | %s",
                     len(self.cp.records()), record["title"][:45],
                     record["price_gbp"], record["rating_stars"], record["category"])
        return complete
