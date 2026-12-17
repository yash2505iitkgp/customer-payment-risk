from datetime import timedelta
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

from src.final_fairness import audit
from src.collection_actions import snapshot, recommend


st.set_page_config(page_title="Consumer Payment Risk", layout="wide")

REPORT_PATH = Path(__file__).resolve().parent / "reports" / "shadow_comparison.csv"
ACTIONS = {
    "squad": ("Squad visit", "#008b78"),
    "waitlist": ("Squad waitlist", "#b37421"),
    "sms_call": ("SMS + Call", "#455bbc"),
    "review_balance": ("Balance review", "#bd6841"),
    "superseded": ("Linked case", "#8b98aa"),
    "call": ("Call", "#087f76"),
    "sms": ("SMS", "#536bdf"),
    "review_contact": ("Contact review", "#ba741e"),
    "review_eligibility": ("Eligibility review", "#9a5cb9"),
    "no_action": ("No action", "#71849a"),
}
REQUIRED = {
    "bill_id", "billing_month", "as_of_date", "recommended_action", "reason_code",
    "p_unpaid_at_60d", "p_paid_by_due", "staff_actual_action",
}
STAFF_CHANNELS = {"call", "sms", "visit", "no_action"}

st.markdown(
    """
    <style>
    .block-container { max-width: 1320px; padding-top: 2.8rem; padding-bottom: 3rem; }
    .risk-hero {
        color: #f4fbff; background: linear-gradient(115deg, #122542, #134956);
        border: 1px solid #286474; border-radius: 22px; padding: clamp(22px, 4vw, 42px);
        margin-bottom: 10px;
    }
    .risk-hero h1 { color: #f4fbff; font-size: clamp(1.8rem, 4vw, 3rem);
        line-height: 1.08; margin: 0 0 10px; padding: 0; letter-spacing: -.035em; }
    .risk-hero p { color: #c7e8ea; margin: 0; max-width: 42rem; }
    .metric-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 12px; margin: 6px 0 16px; }
    .risk-tile, .risk-panel { background: #f6f9fc; color: #142840;
        border: 1px solid #d5e2eb; border-radius: 16px; overflow-wrap: anywhere; }
    .risk-tile { padding: 17px; }
    .risk-tile span { color: #435b73; font-weight: 600; font-size: .84rem; }
    .risk-tile strong { display: block; font-size: clamp(1.45rem, 3vw, 2.1rem);
        letter-spacing: -.04em; line-height: 1.24; margin-top: 5px; }
    .risk-panel { padding: 15px 17px; }
    .action-row { display: grid; grid-template-columns: minmax(100px, 1fr) 2fr auto;
        gap: 12px; align-items: center; padding: 6px 0; }
    .action-track { height: 8px; background: #e1e9f1; border-radius: 99px; overflow: hidden; }
    .action-fill { display: block; height: 100%; border-radius: 99px; }
    .action-count { min-width: 68px; text-align: right; font-variant-numeric: tabular-nums; }
    @media (max-width: 780px) { .metric-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    </style>
    <section class="risk-hero">
      <h1>Consumer Payment Risk</h1>
      <p>Review recommended collection actions, payment risk and shadow-mode coverage for the supplied dataset.</p>
    </section>
    """,
    unsafe_allow_html=True,
)


def label(action):
    return ACTIONS.get(action, (str(action).replace("_", " ").title(), ""))[0]


def tiles(entries):
    cards = "".join(
        f'<div class="risk-tile"><span>{escape(name)}</span><strong>{escape(value)}</strong></div>'
        for name, value in entries
    )
    st.markdown(f'<div class="metric-grid">{cards}</div>', unsafe_allow_html=True)


def action_breakdown(frame):
    counts = frame["recommended_action"].value_counts()
    rows = []
    for action in dict.fromkeys([*ACTIONS, *counts.index]):
        count = int(counts.get(action, 0))
        if not count:
            continue
        pct = 100 * count / len(frame)
        color = ACTIONS.get(action, ("", "#71849a"))[1]
        rows.append(
            f'<div class="action-row"><span>{escape(label(action))}</span>'
            f'<div class="action-track" aria-hidden="true"><span class="action-fill" '
            f'style="width:{pct:.2f}%;background:{color}"></span></div>'
            f'<span class="action-count"><strong>{count:,}</strong><br>{pct:.1f}%</span></div>'
        )
    st.markdown(f'<div class="risk-panel">{"".join(rows)}</div>', unsafe_allow_html=True)


def format_probability(value):
    return "Unavailable" if pd.isna(value) else f"{value:.1%}"


try:
    bills = pd.read_csv(REPORT_PATH, dtype="string")
except (OSError, pd.errors.ParserError, pd.errors.EmptyDataError):
    st.error("Could not read reports/shadow_comparison.csv.")
    st.stop()

missing = REQUIRED - set(bills.columns)
if missing:
    st.error("Missing CSV columns: " + ", ".join(sorted(missing)))
    st.stop()
if bills.empty:
    st.info("The report has no bills to display.")
    st.stop()
bills["bill_id"] = bills["bill_id"].str.strip().str.upper()
if bills["bill_id"].fillna("").eq("").any() or bills["bill_id"].duplicated().any():
    st.error("The report must have one row per unique, non-empty bill ID.")
    st.stop()

for column in ("p_unpaid_at_60d", "p_paid_by_due"):
    bills[column] = pd.to_numeric(bills[column], errors="coerce")
    bills[column] = bills[column].where(bills[column].between(0, 1))
bills["billing_month"] = bills["billing_month"].str.strip().replace("", pd.NA)
bills["recommended_action"] = (
    bills["recommended_action"].fillna("").str.strip().str.lower()
    .replace("", "unavailable")
)
bills["staff_actual_action"] = bills["staff_actual_action"].fillna("").str.strip().str.lower()

raw = REPORT_PATH.parent.parent / "data" / "raw"


@st.cache_data(show_spinner="Matching bills and payments...", max_entries=4)
def read_snapshot(scores, day, version):
    return snapshot(raw, scores, day)


with st.sidebar:
    st.header("Collection policy")
    st.caption("Offline replay | Editable assumptions")
    day = st.date_input("Review date", value=pd.Timestamp("2025-12-16").date(),
                        min_value=pd.to_datetime(bills.as_of_date).min().date(),
                        max_value=pd.Timestamp("2025-12-16").date())
    threshold = st.number_input("Minimum overdue balance (INR)", 1, value=2000, step=100)
    cost = st.number_input("Cost per visit (INR)", 1, value=200, step=10)
    slots = st.number_input("Visit slots across all months", 0, value=50)
    wait = st.number_input("Worklist call trigger (days past due)", 1, value=5)
    st.subheader("Bill lookup follow-up")
    sms_days = st.number_input("Days after SMS before calling", min_value=0, value=7, step=1)
    call_days = st.number_input("Days after call before squad review", min_value=0, value=0, step=1)
    st.caption("Example settings. Zero allows same-day review. Both call outcomes use the call timer. The worklist uses days past due because historical outreach dates are unavailable.")
    st.caption("High risk starts at 30%. The last available payment date is 16 Dec 2025. Confirm eligibility and current balance before any visit.")

fields = ["bill_id", "recommended_action", "reason_code", "p_unpaid_at_60d", "p_paid_by_due"]
base = read_snapshot(bills[fields], day, tuple((f.name, f.stat().st_mtime_ns) for f in sorted(raw.glob("*.csv"))))
decisions = recommend(base, threshold, cost, slots, wait).merge(
    bills[["bill_id", "billing_month"]], on="bill_id", validate="1:1")
month = st.selectbox("Billing month", ["All months", *sorted(decisions.billing_month.dropna().unique())])
selected = decisions if month == "All months" else decisions[decisions.billing_month.eq(month)]
actions = selected.recommended_action
tiles([(name, f"{int(number):,}") for name, number in [
    ("Bills issued", len(selected)), ("Call incl. SMS + Call", actions.isin(["call", "sms_call"]).sum()),
    ("SMS incl. SMS + Call", actions.isin(["sms", "sms_call"]).sum()), ("Squad visits proposed", actions.eq("squad").sum())]])
st.caption(f"Review on {day:%d %b %Y}  |  {actions.eq('waitlist').sum():,} on squad waitlist  |  {actions.str.startswith('review').sum():,} need checks  |  No outreach is sent.")
overview, lookup, squad, shadow, fairness = st.tabs(["Overview", "Bill lookup", "Squad visits", "Shadow comparison", "Fairness audit"])
export = ["bill_id", "consumer_id", "recommended_action", "reason", "issue_action", "due_date",
          "review_date", "days_past_due", "total_payable", "linked_paid", "balance", "p_unpaid_at_60d",
          "p_paid_by_due", "rank", "squad_priority"]


def show_list(rows, title):
    view = rows.sort_values(["rank", "bill_id"])[export].copy()
    view["recommended_action"] = view.recommended_action.map(label)
    view["due_date"] = view.due_date.dt.date
    st.dataframe(view, hide_index=True, column_config={
        "bill_id": "Bill ID", "recommended_action": "Recommendation", "reason": "Why",
        "balance": st.column_config.NumberColumn("Balance (INR)", format="%.2f")})
    st.download_button("Download " + title, view.to_csv(index=False).encode("utf-8-sig"), f"{title}_{day}.csv")


with overview:
    left, right = st.columns([1, 1.5], gap="large")
    with left:
        st.subheader("Action breakdown")
        action_breakdown(selected)
    with right:
        st.subheader("Collection worklist")
        choice = st.selectbox("Filter action", ["all", *[a for a in ACTIONS if actions.eq(a).any()]], format_func=label)
        show_list(selected if choice == "all" else selected[actions.eq(choice)], "recommendations")
    st.caption("Linked cases are grouped to avoid duplicate outreach. A blank balance requires payment reconciliation.")

def follow_up_decision(row, stage, action_date, review_day, payment, sms_days, call_days,
                       minimum, remaining):
    """Return a proposed next step for the selected bill and action history."""
    if payment == "Fully paid" or row.balance == 0:
        return "success", "Closed", "Payment complete. Stop collection follow-up."
    if row.recommended_action == "superseded":
        return "warning", "Check linked case", "Review the active bill for this consumer before contacting them."
    if not row.allowed_for_squad or row.recommended_action == "review_eligibility":
        return "warning", "Eligibility review", "Confirm account protections, disputes and bill details with staff."
    if pd.isna(row.balance) or payment == "Unconfirmed":
        return "warning", "Verify payment", "Reconcile the outstanding amount before escalating."
    if payment == "Partly paid" and not 0 < remaining < row.balance:
        return "warning", "Check remaining amount", "Enter a positive balance below the original balance, or select Fully paid."
    if action_date is None:
        return "info", "Enter the action date", "The waiting period starts on the action date."
    if not row.bill_date.date() <= action_date <= review_day:
        return "warning", "Check action date", "Use a date from bill issue through the review date."
    delay = sms_days if stage == "SMS sent" else call_days
    deadline = action_date + timedelta(days=delay)
    if review_day < deadline:
        next_stage = "Call" if stage == "SMS sent" else "Squad review"
        return "info", "Wait for payment", (
            f"Check again on {deadline:%d %b %Y} ({(deadline-review_day).days} days left). "
            f"If the balance remains unpaid, next action ({next_stage})."
        )
    if stage == "SMS sent":
        if pd.isna(row.valid_mobile_flag) or row.valid_mobile_flag != 1:
            return "warning", "Contact review", "Verify the phone number before calling."
        return "info", "Call", f"The SMS waiting period ended on {deadline:%d %b %Y}. Confirm the balance before calling."
    reason = "Call answered" if stage == "Call answered" else "Call unanswered"
    checks = []
    if row.days_past_due <= 0:
        checks.append("due date has yet to pass")
    if remaining < minimum:
        checks.append(f"balance below INR {minimum:,}")
    if row.p_unpaid_at_60d < .30:
        checks.append("60-day risk below 30%")
    if checks:
        return "warning", "Squad review on hold", f"{reason}. " + " / ".join(checks) + "."
    if payment == "Partly paid" or pd.isna(row["rank"]):
        return "warning", "Refresh squad ranking", "Recheck the ledger and rank the remaining balance before allocating a slot."
    if row.recommended_action == "waitlist":
        return "info", "Squad waitlist", f"{reason}. Current rank {row['rank']} is outside visit capacity."
    return "warning", "Squad visit proposed", f"{reason}. Balance remains open. Rank {row['rank']}. Staff approval required."


def follow_up_panel(row, review_day, sms_days, call_days, minimum):
    stages_by_recommendation = {
        "call": ["Call answered", "Call unanswered"],
        "sms": ["SMS sent", "Call answered", "Call unanswered"],
        "sms_call": ["SMS sent", "Call answered", "Call unanswered"],
        "squad": ["Squad visited"],
    }
    recommendation = row.recommended_action
    if recommendation not in stages_by_recommendation:
        return

    prefix = f"follow_{row.bill_id}_{review_day}_{recommendation}_"
    with st.container(border=True):
        st.markdown("#### After-action follow-up")
        st.caption(f"Scenario preview for {row.bill_id} on {review_day:%d %b %Y}. Entries are temporary.")
        if recommendation in ("sms", "sms_call"):
            st.markdown(f"**SMS** → {sms_days} days → **Call** → {call_days} days → **Squad review**")
        elif recommendation == "call":
            st.markdown(f"**Call** → {call_days} days → **Squad review**")

        stage = st.selectbox(
            "Last action or outcome",
            ["Select action", *stages_by_recommendation[recommendation]],
            key=prefix+"stage",
        )
        if stage == "Select action":
            if recommendation != "squad":
                st.info("**Next action (Record last action)** — Select the latest action taken to calculate the follow-up.")
            return
        if stage == "Squad visited":
            st.date_input("Date of visit", value=None, min_value=row.bill_date.date(),
                          max_value=review_day, key=prefix+"visit_date")
            return
        left, right = st.columns(2)
        action_date = left.date_input("Date of last action", value=None,
            min_value=row.bill_date.date(), max_value=review_day, key=prefix+stage+"_date")
        payment = right.selectbox("Payment status at review",
            ["Unconfirmed", "Still unpaid", "Partly paid", "Fully paid"], key=prefix+stage+"_payment")
        remaining = row.balance
        if payment == "Partly paid" and pd.notna(remaining) and remaining > 0:
            remaining = st.number_input("Remaining balance (INR)", min_value=0.0, value=0.0,
                                        step=100.0, key=prefix+stage+"_balance")
        if action_date and payment != "Fully paid" and row.balance != 0:
            limit = sms_days if stage == "SMS sent" else call_days
            check_date = action_date + timedelta(days=limit)
            st.caption(f"Elapsed time {(review_day-action_date).days} days  /  Follow-up date {check_date:%d %b %Y}")
        level, title, explanation = follow_up_decision(
            row, stage, action_date, review_day, payment, sms_days, call_days, minimum, remaining)
        getattr(st, level)(f"**Next action ({title})**  \n{explanation}")


with lookup:
    st.subheader("Bill lookup")
    samples = selected.sort_values("rank").drop_duplicates("recommended_action")
    st.caption("Examples in this selection  |  " + "  ·  ".join(
        f"{label(r.recommended_action)} {r.bill_id}" for r in samples.itertuples()
        if r.recommended_action in ["call", "sms", "squad", "sms_call"]))
    key = st.text_input("Bill ID or consumer ID across all months", placeholder="C004602-36").strip().upper()
    if key:
        found = decisions[decisions.bill_id.eq(key) | decisions.consumer_id.eq(key)]
        if found.empty:
            st.info("No scored bill found by this review date. Check the ID or select a later date.")
        for _, row in found.sort_values("bill_date", ascending=False).iterrows():
            st.markdown(f"#### {row.bill_id}  /  {label(row.recommended_action)}")
            st.info(row.reason)
            tiles([("At bill issue", label(row.issue_action)), ("Worklist recommendation", label(row.recommended_action)),
                   ("Balance (INR)", "Check ledger" if pd.isna(row.balance) else f"{row.balance:,.2f}"),
                   ("Days overdue", str(max(0, row.days_past_due)))])
            st.write(f"Due {row.due_date.date()}  |  Bill INR {row.total_payable:,.2f}  |  Linked receipts INR {row.linked_paid:,.2f}")
            st.write(f"60-day unpaid risk {format_probability(row.p_unpaid_at_60d)}  |  Paid by due probability {format_probability(row.p_paid_by_due)}")
            if pd.notna(row["rank"]):
                st.warning(f"Squad rank {row['rank']} of {decisions['rank'].count()}  |  {slots} slots  |  Priority {row.squad_priority:.2f}. Staff approval required.")
            if row.recommended_action == "superseded":
                related = decisions[decisions.consumer_id.eq(row.consumer_id) & decisions.recommended_action.ne("superseded")]
                st.write("Related bills", ", ".join(f"{r.bill_id} ({label(r.recommended_action)})" for r in related.itertuples()))

            follow_up_panel(row, day, sms_days, call_days, threshold)

with squad:
    st.subheader("Squad visit recommendations")
    st.caption(f"Risk >= 30% and overdue balance >= INR {threshold:,}. One overdue case per consumer. Priority = issue risk x estimated balance / visit cost. Assumes equal visit effectiveness. Confirm ledger, protections and permissions with staff.")
    candidates = selected[selected["rank"].notna()]
    st.write(f"{len(candidates):,} candidates in view. Capacity applies across all months.")
    mode = st.radio("Queue", ["Shortlist", "Waitlist", "All candidates"], horizontal=True)
    queue = candidates if mode == "All candidates" else candidates[candidates.recommended_action.eq("squad" if mode == "Shortlist" else "waitlist")]
    if queue.empty:
        st.info("No cases in this queue. Check capacity, date and billing month.")
    else:
        show_list(queue, "squad_" + mode.split()[0])


with fairness:
    st.subheader("Who receives a recommendation?")
    st.caption(f"{day:%d %b %Y}  /  {month}  /  {selected.consumer_id.nunique():,} unique consumers. Group labels are joined after ranking.")
    try:
        totals, by_band = audit(selected, raw)
    except (OSError, ValueError, KeyError) as error:
        st.error(f"Check consumer IDs and group columns in audit_only.csv. {error}")
    else:
        segment = st.radio("Compare by", ["urban_rural", "socio_economic_band"],
                           format_func=lambda key: key.replace("_", " ").title(), horizontal=True)
        summary = totals[totals.segment.eq(segment)].drop(columns="segment")
        rates = summary.set_index("group")[["call_pct", "sms_pct", "selection_pct"]]
        rates.columns = ["Call", "SMS", "Squad selection"]
        st.caption("Call and SMS use all consumers in the group. Squad selection uses ranked candidates. SMS + Call counts once in each channel.")
        left_chart, right_chart = st.columns(2)
        with left_chart:
            st.markdown("**Contact recommendations (%)**")
            st.bar_chart(rates[["Call", "SMS"]], stack=False, color=["#087f76", "#536bdf"])
        with right_chart:
            st.markdown("**Squad shortlist among candidates (%)**")
            if rates["Squad selection"].notna().any():
                st.bar_chart(rates[["Squad selection"]], color="#bd741b")
            else:
                st.info("No ranked candidates in this selection.")
        names = {"group": "Group", "selection_pct": "Selected / candidates (%)",
                 "squad_pct": "Selected / all (%)", "call_pct": "Call (%)", "sms_pct": "SMS (%)",
                 "squad_candidates": "Candidates", "shortlisted": "Selected", "consumers": "Consumers",
                 "calls": "Calls", "sms": "SMS", "risk_band": "Risk", "overdue_inr": "Overdue INR"}
        st.dataframe(summary.rename(columns=names), hide_index=True)
        st.markdown("**Compare similar risk and overdue balance**")
        details = by_band[by_band.segment.eq(segment)].drop(columns="segment")
        risk = st.selectbox("60-day unpaid risk", ["All bands", *sorted(details.risk_band.unique())])
        if risk != "All bands":
            details = details[details.risk_band.eq(risk)]
        st.caption("Read groups within the same risk and balance range. Each person counts once per range and may appear in several. Blank selection rates mean zero candidates. Small groups can vary widely.")
        st.dataframe(details.rename(columns=names), hide_index=True)
        st.caption("These are proposed actions. Measuring repeat visits and recovery requires dated staff logs and linked payments.")
        for data, title in [(totals, "group summary"), (by_band, "risk and balance comparison")]:
            st.download_button("Download " + title + " (both segments)", data.to_csv(index=False),
                               f"fairness_{title.replace(' ', '_')}_{day}.csv")

with shadow:
    st.caption("Original issue recommendations and historical outcomes for the selected bills. Outcomes never enter the action rules.")
    selected = bills[bills.bill_id.isin(selected.bill_id)]
    actions = selected.recommended_action
    for title, target, score in [
        ("60-day unpaid", "zip_unpaid_at_60d", "p_unpaid_at_60d"),
        ("Paid by due date", "zip_paid_by_due", "p_paid_by_due"),
    ]:
        if target in selected:
            actual = pd.to_numeric(selected[target], errors="coerce")
            valid = actual.isin([0, 1]) & selected[score].notna()
            if valid.any():
                with st.expander(f"{title} model performance"):
                    actual = actual[valid]
                    predicted = selected.loc[valid, score]
                    a, b, c = st.columns(3)
                    a.metric("Verified outcomes", f"{len(actual):,}")
                    b.metric("Observed outcome rate", f"{actual.mean():.1%}")
                    c.metric("Brier score", f"{((predicted - actual) ** 2).mean():.4f}")
                    st.caption("Retrospective evaluation on supplied payment labels. Lower Brier score indicates lower probability error.")

    st.subheader("Staff action coverage")
    staff = selected["staff_actual_action"]
    recorded = staff.isin(STAFF_CHANNELS)
    unknown = staff.ne("") & ~recorded
    column_a, column_b, column_c = st.columns(3)
    column_a.metric("Staff actions recorded", f"{recorded.sum():,}")
    column_b.metric("Staff actions missing", f"{staff.eq('').sum():,}")
    column_c.metric("Coverage", f"{recorded.mean():.1%}")
    if unknown.any():
        st.warning(f"{unknown.sum():,} staff action values need review. Expected call, sms, visit or no_action.")
    if recorded.any():
        comparison = pd.crosstab(
            actions[recorded].map(label).rename("Model recommendation"),
            staff[recorded].map(label).rename("Staff action"),
        )
        st.dataframe(comparison)
    else:
        st.info("Staff action comparison will appear when actual records are available for this selection.")

