#!/usr/bin/env python3
"""Find how much AI involvement your users actually tolerate. Standard library only.

Input: a CSV with one row per listing and these columns:
    listing_id, ai_level, views, orders, ai_reports, not_as_described
and optionally region and category, so you can see tolerance by market and by
content type (a restaurant menu is judged differently from an art print).
ai_level is a whole number from 0 (no AI) to 4 (fully automated), as declared by
the seller or assigned by your own process. ai_reports counts buyer or user
reports that the content "looks generated". not_as_described counts orders
returned or disputed as not matching the listing.

    python3 calibrate.py examples/feedback.csv
    python3 calibrate.py examples/feedback.csv --segment-by region
    python3 calibrate.py examples/feedback.csv --segment-by region,category

For each level it compares against the baseline level on three outcomes:
conversion (orders per view), not-as-described rate (per order), and report rate
(per view), using two-proportion z-tests, and names the highest level with no
measurable harm. Levels without enough data are marked as such, never guessed.
"""
import argparse
import csv
import math
from collections import defaultdict

LABELS = {0: "No AI", 1: "Polish (grammar, translation)", 2: "Drafting help, human edited",
          3: "Generated, light review", 4: "Fully automated"}


def z_test(x1, n1, x2, n2):
    """Two-sided two-proportion test. Returns (difference group2 minus group1, p-value)."""
    p1, p2 = x1 / n1, x2 / n2
    pooled = (x1 + x2) / (n1 + n2)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    if se == 0:
        return p2 - p1, 1.0
    return p2 - p1, math.erfc(abs((p2 - p1) / se) / math.sqrt(2))


def summarise(rows):
    levels = defaultdict(lambda: dict(listings=0, views=0, orders=0, reports=0, nad=0))
    for row in rows:
        level = levels[int(row["ai_level"])]
        level["listings"] += 1
        level["views"] += int(row["views"])
        level["orders"] += int(row["orders"])
        level["reports"] += int(row["ai_reports"])
        level["nad"] += int(row["not_as_described"])
    return dict(sorted(levels.items()))


def split_by(rows, keys):
    """Group rows by the given column names. Returns {segment label: [rows]}."""
    if not keys:
        return {"all listings": rows}
    groups = defaultdict(list)
    for row in rows:
        missing = [k for k in keys if k not in row]
        if missing:
            raise KeyError(f"column(s) not in the CSV: {', '.join(missing)}")
        groups[" / ".join(f"{k}={row[k]}" for k in keys)].append(row)
    return dict(sorted(groups.items()))


def assess(levels, baseline=0, alpha=0.01, min_views=1000, min_orders=30):
    """Return one result per level: its rates, and the outcomes where it is measurably worse."""
    base = levels[baseline]
    results = []
    for level, d in levels.items():
        enough = d["views"] >= min_views and d["orders"] >= min_orders
        result = {
            "level": level, **d, "enough_data": enough,
            "conversion": d["orders"] / d["views"] if d["views"] else 0.0,
            "nad_rate": d["nad"] / d["orders"] if d["orders"] else 0.0,
            "report_rate": d["reports"] / d["views"] if d["views"] else 0.0,
            "worse_on": [],
        }
        if level != baseline and enough:
            diff, p = z_test(base["orders"], base["views"], d["orders"], d["views"])
            if p < alpha and diff < 0:
                result["worse_on"].append("conversion")
            diff, p = z_test(base["nad"], base["orders"], d["nad"], d["orders"])
            if p < alpha and diff > 0:
                result["worse_on"].append("not-as-described")
            diff, p = z_test(base["reports"], base["views"], d["reports"], d["views"])
            if p < alpha and diff > 0:
                result["worse_on"].append("reports of generated content")
        results.append(result)
    return results


def highest_acceptable(results, baseline=0):
    """Highest level, below the first measurably worse one, that has enough data and no harm."""
    best = baseline
    for r in results:
        if r["level"] == baseline:
            continue
        if not r["enough_data"] or r["worse_on"]:
            break
        best = r["level"]
    return best


def report(title, levels, args):
    print(f"\n### {title}")
    if args.baseline not in levels:
        print(f"No rows at baseline level {args.baseline}, so nothing can be compared here.")
        return
    results = assess(levels, args.baseline, args.alpha, args.min_views, args.min_orders)
    print("| Level | Listings | Conversion | Not as described | Reports per 1,000 views | Result |")
    print("|---|---|---|---|---|---|")
    for r in results:
        if r["level"] == args.baseline:
            outcome = "baseline"
        elif not r["enough_data"]:
            outcome = "not enough data"
        elif r["worse_on"]:
            outcome = "worse on " + ", ".join(r["worse_on"])
        else:
            outcome = "no measurable harm"
        print(f"| {r['level']} {LABELS.get(r['level'], '')} | {r['listings']} | {r['conversion']:.2%} | "
              f"{r['nad_rate']:.1%} | {r['report_rate'] * 1000:.1f} | {outcome} |")
    top = highest_acceptable(results, args.baseline)
    print(f"Highest level with no measurable harm: {top} ({LABELS.get(top, '')})")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv_file")
    parser.add_argument("--baseline", type=int, default=0)
    parser.add_argument("--alpha", type=float, default=0.01,
                        help="significance threshold; default 0.01 because many comparisons are run (see README)")
    parser.add_argument("--min-views", type=int, default=1000)
    parser.add_argument("--min-orders", type=int, default=30)
    parser.add_argument("--segment-by", default="", help="comma-separated columns, for example region,category")
    args = parser.parse_args()

    with open(args.csv_file, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    keys = [k.strip() for k in args.segment_by.split(",") if k.strip()]
    try:
        segments = split_by(rows, keys)
    except KeyError as error:
        parser.error(str(error))

    print(f"AI-involvement calibration (computed by calibrate.py, baseline level {args.baseline}, alpha {args.alpha})")
    for title, segment_rows in segments.items():
        report(title, summarise(segment_rows), args)
    print("\nThis describes your data, not a causal effect: sellers choose their level, so check for confounders.")
    if len(segments) > 1:
        print("Segments are analysed separately: do not carry a conclusion from one region or category to another.")


if __name__ == "__main__":
    main()
