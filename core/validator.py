"""Schema validation for scraped records."""

SCHEMA = {
    "item_id": str,
    "title": str,
    "upc": str,
    "category": str,
    "price_gbp": float,
    "rating_stars": int,
    "stock_quantity": int,
    "in_stock": bool,
    "source_url": str,
}


def validate(record):
    """Return a list of problems (empty list == valid record)."""
    errors = []
    for field, ftype in SCHEMA.items():
        if field not in record:
            errors.append(f"missing field '{field}'")
            continue
        value = record[field]
        if ftype is int and isinstance(value, bool):
            errors.append(f"'{field}' must be int, got bool")
        elif not isinstance(value, ftype):
            errors.append(f"'{field}' must be {ftype.__name__}, got {type(value).__name__}")
        elif ftype is str and not value.strip():
            errors.append(f"'{field}' is empty")
    if not errors:
        if not 1 <= record["rating_stars"] <= 5:
            errors.append("rating_stars out of range 1-5")
        if record["price_gbp"] <= 0:
            errors.append("price_gbp must be > 0")
        if record["stock_quantity"] < 0:
            errors.append("stock_quantity must be >= 0")
        if not record["source_url"].startswith("http"):
            errors.append("source_url is not an absolute URL")
    return errors
