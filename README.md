# Consumer Payment Risk

Start with `reports/Consumer_Payment_Risk_Final_Report.docx`. The report covers the data audit, model evaluation, shadow comparison, controlled pilot design and intervention analysis. The supplied data supports verified offline results. Live staff actions, pilot outcomes and measured uplift require observed field data.

## Run the dashboard

From the extracted project directory:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run dashboard.py
```

The dashboard uses the included `reports/shadow_comparison.csv`. The chart, billing-month filter, bill lookup and staff-action coverage work from that file. The worklist and Bill lookup use src/collection_actions.py and src/squad_ranking.py with raw bills, payments, eligibility, customer status and disputes. The two examples in reports/squad_review_examples.csv are notebook illustrations only.

## Decision replay

Select a review date up to 16 Dec 2025 (last receipt date, assumed coverage). The default view uses all issued shadow bills. Search C004602-36 for a proposed squad visit, C000003-36 for a call, or C000009-36 for SMS. Historical shadow comparison retains original issue decisions. Labels never drive the replay.

The replay reuses the bill-issue risk, updates balances and reapplies rules. There is no separately trained post-due probability. Payments must match both customer and bill from issue through review. Uncertain allocations require review. Older overdue cases defer to the latest overdue bill to avoid counting carried balances twice. Mobile contact requires valid details. High risk (>=30%) below the balance threshold gets SMS plus call. SMS cases still open at five days overdue escalate to call. Thresholds are editable assumptions except for the original model cutoffs.

High-risk accounts with a significant balance strictly past due enter the squad queue subject to available checks. Default minimum INR 2,000, visit cost INR 200 and 50 slots are illustrative. Priority is risk times estimated balance divided by cost, assuming equal visit effectiveness across consumers. Filtering by month does not reallocate slots. At default settings 1,721 candidates include 50 proposed visits and 1,671 waitlisted. Verify current ledger, any medical protections, instalment plans, disputes, legal permissions and prior contact before acting. This offline replay cannot establish live eligibility, actual actions or incremental recovery.

## Fairness audit

The dashboard compares unique consumers across Rural and Urban areas and across socio-economic groups. It joins audit attributes after the final decisions. The review date, billing month and policy settings control the audit. A month filter keeps the full queue ranking.

Run `python -m src.final_fairness` from this directory to reproduce the 16 December 2025 default snapshot. See [group rates](reports/final_action_fairness.csv) and [risk and balance comparisons](reports/final_fairness_by_risk_balance.csv). Call and SMS rates include combined recommendations and use all consumers in each group. Squad selection divides shortlisted consumers by ranked candidates. Blank rates indicate zero candidates. Each consumer counts once per channel per group and once per applicable band. Avoid summing across bands or across demographic dimensions.

## Reproduce the analysis

The supplied CSVs are included under data/raw/. Evaluation labels are stored under data/hidden_truth/. Open the extracted project directory in VS Code and run `notebooks/data_reading.ipynb` from a clean kernel using the installed Python environment. The notebook writes its generated outputs to `reports/`.

Run `python src/compare_shadow_actions.py reports/shadow_comparison.csv` for the shadow summary. Run `python src/analyze_controlled_pilot.py completed_pilot_log.csv pilot_results.csv` once verified pilot outcomes exist.

The included dataset contains bill-level data and evaluation labels. Share this package only with authorized project reviewers.
