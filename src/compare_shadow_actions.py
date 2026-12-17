"""Summarize a shadow comparison sheet after staff actions are recorded."""
import argparse
import csv
from collections import Counter
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shadow_sheet", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("shadow_results"))
    args = parser.parse_args()
    with args.shadow_sheet.open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))

    bill_ids = set()
    recommendations = Counter()
    comparisons = Counter()
    for row in rows:
        bill_id = row["bill_id"].strip()
        if not bill_id or bill_id in bill_ids:
            parser.error("Expected one row per bill with a unique, non-empty bill_id.")
        bill_ids.add(bill_id)
        recommended = row["recommended_action"].strip().lower()
        actual = row["staff_actual_action"].strip().lower()
        recommendations[recommended] += 1
        if actual:
            comparisons[recommended, actual] += 1

    observed = sum(comparisons.values())
    exact_matches = sum(count for (model, staff), count in comparisons.items() if model == staff)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with (args.output_dir / "shadow_summary.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["metric", "value"])
        writer.writerows([
            ["total_bills", len(rows)],
            ["staff_action_recorded", observed],
            ["staff_action_missing", len(rows) - observed],
            ["exact_match_pct_among_recorded", round(100 * exact_matches / observed, 2) if observed else ""],
        ])
    with (args.output_dir / "shadow_action_comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["recommended_action", "staff_actual_action", "bills"])
        for (recommended, actual), count in sorted(comparisons.items()):
            writer.writerow([recommended, actual, count])

    print(f"Bills: {len(rows)} | Staff action recorded: {observed} | Missing: {len(rows) - observed}")
    if not observed:
        print("Action comparison unavailable until staff observations are recorded.")
    print("Recommendations:", dict(recommendations))


if __name__ == "__main__":
    main()
