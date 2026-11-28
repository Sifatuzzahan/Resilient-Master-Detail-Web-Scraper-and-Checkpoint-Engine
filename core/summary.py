"""Console analytics summary."""
from collections import Counter


def print_summary(records):
    if not records:
        print("No records to summarise.")
        return
    total = len(records)
    avg = sum(r["price_gbp"] for r in records) / total
    cheapest = min(records, key=lambda r: r["price_gbp"])
    priciest = max(records, key=lambda r: r["price_gbp"])
    cats = Counter(r["category"] for r in records)

    line = "=" * 64
    print(f"\n{line}\n SCRAPE SUMMARY\n{line}")
    print(f" Total records       : {total}")
    print(f" Average book price  : £{avg:.2f}")
    print(f" Cheapest book       : {cheapest['title']} (£{cheapest['price_gbp']:.2f})")
    print(f" Most expensive book : {priciest['title']} (£{priciest['price_gbp']:.2f})")
    print(f"\n Category breakdown ({len(cats)} categories):")
    for cat, n in sorted(cats.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"   {cat:<28} {n:>3}")
    print(line)
