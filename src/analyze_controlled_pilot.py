"""Compare a completed randomized pilot by original consumer assignment."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ARMS = ("business_as_usual_holdout", "recommendation_assisted")
OUTCOMES = ("paid_by_due", "unpaid_at_60d")


def analyze(log):
    if log.empty or log[["bill_id", "consumer_id", "assignment_arm"]].isna().any().any():
        raise ValueError("A non-empty pilot with bill IDs, consumer IDs and assignments is required.")
    if not log["bill_id"].is_unique:
        raise ValueError("Use one row per enrolled bill.")
    if set(log["assignment_arm"]) != set(ARMS):
        raise ValueError("Both randomized arms are required.")
    if log.groupby("consumer_id")["assignment_arm"].nunique().gt(1).any():
        raise ValueError("A consumer appears in more than one arm.")
    if not log[list(OUTCOMES)].isin([0, 1]).all().all():
        raise ValueError("Both outcomes must be observed for every bill in the analysis cohort.")

    rng = np.random.default_rng(42)
    results = []
    for outcome in OUTCOMES:
        groups = {
            arm: frame.groupby("consumer_id")[outcome].agg(["sum", "size"]).to_numpy()
            for arm, frame in log.groupby("assignment_arm")
        }
        if min(map(len, groups.values())) < 2:
            raise ValueError("At least two consumers per arm are needed for the bootstrap.")
        rates = {arm: values[:, 0].sum() / values[:, 1].sum() for arm, values in groups.items()}
        effects = []
        for _ in range(2000):
            draws = {}
            for arm, values in groups.items():
                sampled = values[rng.integers(len(values), size=len(values))]
                draws[arm] = sampled[:, 0].sum() / sampled[:, 1].sum()
            effects.append(100 * (draws[ARMS[1]] - draws[ARMS[0]]))
        low, high = np.quantile(effects, [0.025, 0.975])
        results.append({
            "outcome": outcome,
            "holdout_consumers": len(groups[ARMS[0]]),
            "assisted_consumers": len(groups[ARMS[1]]),
            "holdout_bills": int(groups[ARMS[0]][:, 1].sum()),
            "assisted_bills": int(groups[ARMS[1]][:, 1].sum()),
            "holdout_rate_pct": 100 * rates[ARMS[0]],
            "assisted_rate_pct": 100 * rates[ARMS[1]],
            "assisted_minus_holdout_pp": 100 * (rates[ARMS[1]] - rates[ARMS[0]]),
            "cluster_bootstrap_ci_low_pp": low,
            "cluster_bootstrap_ci_high_pp": high,
        })
    return pd.DataFrame(results).round(3)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("completed_pilot_log", type=Path)
    parser.add_argument("output_csv", type=Path)
    args = parser.parse_args()
    try:
        result = analyze(pd.read_csv(args.completed_pilot_log))
    except (ValueError, KeyError) as exc:
        parser.error(str(exc))
    result.to_csv(args.output_csv, index=False)
    print(result.to_string(index=False))
