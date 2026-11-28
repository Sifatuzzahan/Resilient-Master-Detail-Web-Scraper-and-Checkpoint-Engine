"""Checkpoint engine: persists progress in scraper_state.json (atomic writes)."""
import json
import logging
import os
from pathlib import Path

log = logging.getLogger(__name__)


class Checkpoint:
    def __init__(self, path):
        self.path = Path(path)
        self.state = {
            "completed_pages": [],     # catalog page URLs fully processed
            "scraped_item_ids": [],    # item_ids already saved (dedup)
            "failed_item_ids": {},     # item_id -> reason (malformed records)
            "next_page_url": None,     # where to resume from
            "records": {},             # item_id -> validated record
        }
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                self.state.update(loaded)
                log.info("Checkpoint loaded: %d pages done, %d items saved.",
                         len(self.state["completed_pages"]),
                         len(self.state["scraped_item_ids"]))
            except (json.JSONDecodeError, OSError) as exc:
                log.error("Corrupt checkpoint (%s) - starting fresh.", exc)

    def save(self):
        """Write to a temp file then replace -> never leaves a half-written file."""
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.path)

    # ---- queries -------------------------------------------------------
    def has_item(self, item_id):
        return item_id in self.state["records"] or item_id in self.state["failed_item_ids"]

    def page_done(self, url):
        return url in self.state["completed_pages"]

    @property
    def pages_done(self):
        return len(self.state["completed_pages"])

    @property
    def next_page_url(self):
        return self.state["next_page_url"]

    # ---- updates -------------------------------------------------------
    def add_record(self, record):
        iid = record["item_id"]
        if iid not in self.state["records"]:           # duplicate prevention
            self.state["records"][iid] = record
            self.state["scraped_item_ids"].append(iid)
        self.save()

    def add_failed(self, item_id, reason):
        self.state["failed_item_ids"][item_id] = reason
        self.save()

    def complete_page(self, url, next_url):
        if url not in self.state["completed_pages"]:
            self.state["completed_pages"].append(url)
        self.state["next_page_url"] = next_url
        self.save()

    def set_next(self, url):
        self.state["next_page_url"] = url
        self.save()

    def records(self):
        return list(self.state["records"].values())
