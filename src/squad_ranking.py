def rank_squad_candidates(post_due, significant_due, visit_cost, capacity):
    if significant_due <= 0 or visit_cost <= 0 or capacity < 0:
        raise ValueError("Use positive amount and cost, and non-negative capacity.")

    eligible = post_due.loc[
        post_due["allowed_for_squad"].eq(True)
        & post_due["days_past_due"].gt(0)
        & post_due["overdue_unpaid_amount"].ge(significant_due)
    ].copy()

    eligible["squad_priority"] = (
        eligible["p_unpaid_at_60d"] * eligible["overdue_unpaid_amount"] / visit_cost
    )

    return eligible.sort_values(
        ["squad_priority", "bill_id"], ascending=[False, True]
    ).head(capacity)