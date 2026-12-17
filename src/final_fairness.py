"""Audit assigned recommendations after ranking. Run with python -m src.final_fairness."""
from pathlib import Path
import pandas as pd

SEGMENTS = ["urban_rural", "socio_economic_band"]
ROOT = Path(__file__).resolve().parents[1]


def summarize(records, keys):
    result = records.groupby(keys, observed=True, dropna=False).agg(
        consumers=("consumer_id", "size"),
        calls=("call", "sum"),
        sms=("sms", "sum"),
        squad_candidates=("candidate", "sum"),
        shortlisted=("visit", "sum"),
    ).reset_index()
    for name, count, base in [
        ("call_pct", "calls", "consumers"),
        ("sms_pct", "sms", "consumers"),
        ("squad_pct", "shortlisted", "consumers"),
        ("selection_pct", "shortlisted", "squad_candidates"),
    ]:
        result[name] = (100 * result[count] / result[base].where(result[base] > 0)).round(2)
    return result


def audit(decisions, raw):
    traits = pd.read_csv(raw / "audit_only.csv", usecols=["consumer_id", *SEGMENTS])
    data = decisions[["consumer_id", "recommended_action", "p_unpaid_at_60d",
                      "overdue_unpaid_amount", "rank"]].copy()
    action = data.recommended_action
    data["call"] = action.isin(["call", "sms_call"])
    data["sms"] = action.isin(["sms", "sms_call"])
    data["candidate"] = data["rank"].notna()
    data["visit"] = action.eq("squad")
    data["risk_band"] = pd.cut(data.p_unpaid_at_60d, [0, .3, .5, .8, .95, 1.01],
        labels=["<30%", "30-<50%", "50-<80%", "80-<95%", "95-100%"], right=False).astype("string").fillna("Unknown")
    data["overdue_inr"] = pd.cut(data.overdue_unpaid_amount,
        [-1, 0, 2000, 5000, 15000, 50000, 150000, 300000, float("inf")],
        labels=["0", "(0, 2k]", "(2k, 5k]", "(5k, 15k]", "(15k, 50k]",
                "(50k, 150k]", "(150k, 300k]", ">300k"]).astype("string").fillna("Unknown")
    reports = []
    for bands in [[], ["risk_band", "overdue_inr"]]:
        people = data.groupby(["consumer_id", *bands], as_index=False)[
            ["call", "sms", "candidate", "visit"]].max()
        people = people.merge(traits, on="consumer_id", how="left", validate="m:1")
        people[SEGMENTS] = people[SEGMENTS].fillna("Unknown")
        groups = people.melt(id_vars=[c for c in people if c not in SEGMENTS],
                             var_name="segment", value_name="group")
        reports.append(summarize(groups, ["segment", *bands, "group"]))
    return reports


def main():
    from src.collection_actions import snapshot, recommend
    raw = ROOT / "data" / "raw"
    reports = ROOT / "reports"
    scores = pd.read_csv(reports / "shadow_comparison.csv", usecols=[
        "bill_id", "recommended_action", "reason_code", "p_unpaid_at_60d", "p_paid_by_due"])
    base = snapshot(raw, scores, "2025-12-16")
    decisions = recommend(base, 2000, 200, 50, 5)
    overall, bands = audit(decisions, raw)
    overall.to_csv(reports / "final_action_fairness.csv", index=False)
    bands.to_csv(reports / "final_fairness_by_risk_balance.csv", index=False)
    print(overall.to_string(index=False))
    print(bands[bands.squad_candidates.gt(0) & bands.overdue_inr.eq("(150k, 300k]")].to_string(index=False))


if __name__ == "__main__":
    main()
