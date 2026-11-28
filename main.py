"""CLI entry point: python main.py"""
import argparse
import logging
import sys

from core import config
from core.checkpoint import Checkpoint
from core.http_client import HttpClient
from core.scraper import BookScraper, SimulatedInterrupt
from core.storage import download_top_covers, save_outputs
from core.summary import print_summary


def setup_logging():
    fmt = "%(asctime)s | %(levelname)-7s | %(message)s"
    logging.basicConfig(level=logging.INFO, format=fmt, datefmt="%H:%M:%S",
                        handlers=[logging.StreamHandler(sys.stdout),
                                  logging.FileHandler(config.LOG_FILE, encoding="utf-8")])


def parse_args():
    p = argparse.ArgumentParser(description="Resilient master-detail Books to Scrape scraper")
    p.add_argument("--url", default=config.BASE_URL, help="start URL")
    p.add_argument("--pages", type=int, default=config.TARGET_PAGES, help="catalog pages to scrape")
    p.add_argument("--fresh", action="store_true", help="delete checkpoint and start over")
    p.add_argument("--no-images", action="store_true", help="skip bonus cover download")
    p.add_argument("--stop-after", type=int, default=None,
                   help="DEMO: simulate a crash after N newly scraped books")
    p.add_argument("--min-delay", type=float, default=config.MIN_DELAY)
    p.add_argument("--max-delay", type=float, default=config.MAX_DELAY)
    return p.parse_args()


def main():
    args = parse_args()
    setup_logging()
    if args.fresh and config.STATE_FILE.exists():
        config.STATE_FILE.unlink()
        logging.info("Checkpoint deleted - fresh run.")

    client = HttpClient(min_delay=args.min_delay, max_delay=args.max_delay)
    checkpoint = Checkpoint(config.STATE_FILE)
    scraper = BookScraper(client, checkpoint, start_url=args.url,
                          target_pages=args.pages, stop_after=args.stop_after)
    try:
        records = scraper.run()
    except SimulatedInterrupt as exc:
        logging.warning("%s. Progress saved in %s - run again to resume.", exc, config.STATE_FILE.name)
        return 1
    except KeyboardInterrupt:
        logging.warning("Interrupted by user. Progress saved - run again to resume.")
        return 1

    if not args.no_images:
        records = download_top_covers(records, client)
    save_outputs(records)
    print_summary(records)
    return 0


if __name__ == "__main__":
    sys.exit(main())
