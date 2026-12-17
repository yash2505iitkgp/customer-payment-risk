"""Offline decision replay. No outcome labels or staff actions enter the rules."""
import pandas as pd
from src.squad_ranking import rank_squad_candidates


def snapshot(raw, scores, date):
    day = pd.Timestamp(date)
    def read(name):
        return pd.read_csv(raw / (name + ".csv"))

    ledger = read("bills")
    for key in ["bill_date", "due_date"]:
        ledger[key] = pd.to_datetime(ledger[key])
    issued = ledger[ledger.bill_date <= day]
    rows = scores.merge(issued, on="bill_id", validate="1:1")
    rows = rows.merge(read("consumer_master")[["consumer_id", "protected_flag", "supply_status",
                      "valid_mobile_flag"]], on="consumer_id", how="left", validate="m:1")
    rows = rows.merge(read("bill_eligibility"), on=["bill_id", "consumer_id"], how="left", validate="1:1")
    events = read("status_history")
    last = events[pd.to_datetime(events.event_date) <= day].sort_values("event_date").drop_duplicates("consumer_id", keep="last")
    disputes = read("disputes")
    disputed = disputes[pd.to_datetime(disputes.dispute_date) <= day].bill_id
    rows["allowed_for_squad"] = (
        rows.exclusion_reason.isin(["eligible", "outcome_window_incomplete_score_only"])
        & rows.protected_flag.eq(0) & rows.supply_status.eq("Active")
        & ~rows.consumer_id.isin(last[last.event == "Disconnection"].consumer_id)
        & ~rows.bill_id.isin(disputed) & rows.due_date.notna()
        & rows.total_payable.notna() & rows.p_unpaid_at_60d.between(0, 1).fillna(False)
        & rows.p_paid_by_due.between(0, 1).fillna(False)
        & rows.recommended_action.ne("review_eligibility")
    )
    receipts = read("payments")
    receipts["payment_date"] = pd.to_datetime(receipts.payment_date)
    receipts = receipts[receipts.payment_date <= day]
    links = rows[["bill_id", "consumer_id", "bill_date"]].merge(receipts, on="consumer_id")
    links = links[links.payment_date >= links.bill_date]
    clean = (links.bill_reference.eq(links.bill_id) & links.reversal_flag.eq(0)
             & links.amount.gt(0) & ~links.payment_id.isin(receipts.loc[receipts.payment_id.duplicated(False), "payment_id"]))
    paid = links[clean].groupby("bill_id").amount.sum()
    rows["linked_paid"] = rows.bill_id.map(paid).fillna(0)
    rows["balance"] = (rows.total_payable - rows.linked_paid).round(2).clip(lower=0)
    rows.loc[rows.bill_id.isin(links.loc[~clean, "bill_id"]), "balance"] = float("nan")
    rows["days_past_due"] = (day - rows.due_date).dt.days
    rows["overdue_unpaid_amount"] = rows.balance.where(rows.days_past_due.gt(0), 0)
    latest = issued[issued.due_date < day].sort_values(["due_date", "bill_id"]).drop_duplicates("consumer_id", keep="last")
    rows["older"] = rows.days_past_due.gt(0) & ~rows.bill_id.isin(latest.bill_id)
    rows["review_date"] = day.date().isoformat()
    return rows


def recommend(frame, threshold, cost, capacity, wait):
    x = frame.copy()
    x["issue_action"] = x.recommended_action
    x["reason"] = x.reason_code.map({
        "below_action_triggers": "Neither contact threshold was reached.",
        "valid_mobile_unavailable": "Verify contact details before outreach.",
        "unpaid_60d_score_at_least_0_30": "60-day risk is at least 30%.",
        "paid_by_due_score_below_0_50": "Chance of paying by the due date is below 50%."
    }).fillna("Check the original issue decision.")
    def set_action(mask, action, reason):
        x.loc[mask, "recommended_action"] = action
        x.loc[mask, "reason"] = reason

    set_action(x.days_past_due.ge(wait) & x.issue_action.eq("sms"), "call",
               f"SMS recommended at issue. Balance still open after {wait} days. Check contact history.")
    set_action(x.valid_mobile_flag.ne(1) & x.recommended_action.isin(["sms", "call"]),
               "review_contact", "Verify contact details before outreach.")
    set_action(x.balance.eq(0), "no_action", "Linked payments cover the bill.")
    set_action(x.balance.isna(), "review_balance", "Unlinked, reversed or other-bill receipts. Confirm allocation.")
    set_action(x.older, "superseded", "Check the newer overdue bill to avoid counting carried arrears twice.")
    set_action(~x.allowed_for_squad, "review_eligibility", "Verify eligibility, account status and bill details.")
    set_action(x.p_unpaid_at_60d.ge(.30) & x.balance.gt(0) & x.balance.lt(threshold)
               & x.recommended_action.eq("call"), "sms_call",
               "High risk, balance below the visit threshold. Send an SMS and follow up by phone.")
    pool = x.loc[~x.older & x.p_unpaid_at_60d.ge(.30)].copy()
    queue = rank_squad_candidates(pool, threshold, cost, len(pool))
    x["rank"] = pd.Series(range(1, len(queue)+1), index=queue.index, dtype="Int64")
    x["squad_priority"] = queue.squad_priority
    set_action(x["rank"].notna(), "waitlist", "Eligible for squad review, outside available visit capacity.")
    set_action(x["rank"].le(capacity).fillna(False), "squad",
               "High risk and significant overdue balance. Staff must verify before a visit.")
    routed = x.loc[x["rank"].notna(), "consumer_id"]
    set_action(x.consumer_id.isin(routed) & x.recommended_action.isin(["sms", "call", "sms_call"]),
               "superseded", "Coordinate with the existing squad case for this consumer.")
    return x
