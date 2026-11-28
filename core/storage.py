"""CSV / JSON output and bonus cover-image downloader."""
import csv
import json
import logging
import re

from . import config

log = logging.getLogger(__name__)

FIELDS = ["item_id", "title", "upc", "category", "price_gbp", "rating_stars",
          "stock_quantity", "in_stock", "source_url", "image_url", "cover_image_path"]


def download_top_covers(records, client, media_dir=config.MEDIA_DIR, top_n=config.TOP_N_IMAGES):
    """Download covers of the top-N highest rated books; set cover_image_path."""
    media_dir.mkdir(parents=True, exist_ok=True)
    ranked = sorted(records, key=lambda r: (-r["rating_stars"], r["title"]))[:top_n]
    for rec in ranked:
        safe = re.sub(r"[^a-z0-9]+", "_", rec["title"].lower()).strip("_")[:40]
        path = media_dir / f"{rec['item_id']}_{safe}.jpg"
        rel = path.relative_to(config.ROOT_DIR).as_posix()
        if not path.exists():
            try:
                resp = client.get(rec["image_url"], referer=rec["source_url"])
                path.write_bytes(resp.content)
                log.info("Saved cover: %s", rel)
            except Exception as exc:  # never crash on a missing image
                log.error("Cover download failed for %s: %s", rec["title"], exc)
                continue
        rec["cover_image_path"] = rel
    return records


def save_outputs(records, csv_path=config.CSV_FILE, json_path=config.JSON_FILE):
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    for r in records:
        r.setdefault("cover_image_path", "")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)
    json_path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Saved %d records -> %s and %s", len(records), csv_path.name, json_path.name)
