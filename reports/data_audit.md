# Consumer Payment Risk Data Audit

## Scope and findings

- The supplied supervised data contains 142,270 labeled bills with predefined train, embargo, validation, and test splits. Issue dates are ordered across the splits. Train ended on 18 November 2024 and validation began on 4 February 2025.
- The notebook checked missing values, duplicate bill IDs, and due-date consistency. The 111,690 train and validation bills had no rows labeled both paid by due date and unpaid at 60 days.
- Of 174,677 payment rows, 166,019 had a populated bill reference. All populated references matched a bill ID, and 8,658 references were blank. A matching reference alone does not establish how money was allocated to outstanding balances.
- Three sampled label cases were consistent with the observed billing and payment timelines. The zero-opening-arrears case had a full, unreversed payment on its due date. For the two arrears cases, observed receipts supported the stored labels, but ledger-level allocation and exact settlement dates were not independently verified.
- The payment-history value examined in the one-bill spot check could not be independently reproduced. That feature was excluded from the revised models.

## Timing correction

The latest training bill's 60-day outcome cutoff was 7 February 2025, three days after validation began. A conservative eligibility rule excludes training rows whose 60-day outcome window ends on or after the first validation issue date. This excluded 131 rows and retained 93,049. Refitting the same logistic models made little difference to raw validation metrics. The revised models use the time-safe subset.

## Sign-off and next phase

The supplied fields and labels support an offline prototype. Formal data audit sign-off remains pending discom approval of the paid/settled definition, treatment of partial and unlinked payments, handling of adjustments and reversals, thresholds and costs. Confirm these against the authoritative payment-allocation ledger if independently reconstructed labels are required.

Offline model and shadow work includes model comparison, revised frozen models, integrated guardrail checks, fairness reports, and the revised shadow export. Its live exit requires staff action logs and comparison over the agreed billing cycles, approved operating thresholds and capacity, and discom authorization before the controlled pilot.
