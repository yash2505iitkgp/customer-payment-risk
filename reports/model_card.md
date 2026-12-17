# Consumer Payment Risk — Revised model card

## Intended use

Bill-issue decision support for discom staff. Scores estimate whether a bill will still be unpaid 60 days after its due date or will be fully paid by its due date. The system recommends call, SMS, no action, or review. Staff retain the final decision.

## Data and timing

The revised models use 93,049 supplied training bills. An additional 131 training bills were excluded because their 60-day outcome windows ended on or after the first validation issue date (4 February 2025). Inputs are arrears amount, current charges, units billed and prior bill count. The unresolved payment-history feature was excluded. Socio-economic and location attributes are audit inputs only.

## Model selection

- **Unpaid at 60 days:** time-safe logistic regression with raw scores. On the same 1,962-slot later-validation comparison, logistic identified 1,753 unpaid bills and the boosted tree identified 1,748. The tree had better overall validation ranking, but gave no gain at the tested workload. The provisional call cutoff is 0.30.
- **Paid by due date:** raw histogram gradient-boosted tree. On 4,722 later validation bills, Brier score was 0.0413 versus 0.0557 for calibrated logistic. At the provisional 0.50 SMS trigger, the tree missed 196 late bills versus 237 and flagged 31 on-time bills versus 32. SMS follows the call rule in priority and requires valid contact details.

## Guardrails and revised output

Eligibility checks precede phone-based actions. Checks covered protected, disputed, instalment, missing due date, missing eligibility, and eligible bills with and without a valid mobile number. Review branches go to staff.

The revised shadow export contains 11,637 bills. It recommends 5,817 calls, 2,588 SMS, 2,600 no actions and 632 contact reviews. Sixteen bill-level recommendations changed relative to baseline: 9 no-action to SMS, 2 SMS to call, and 5 SMS to no-action.

## Evaluation limits

The prior final test and pending truth results describe the earlier baseline. The revised model was selected using validation results, and an untouched billing cycle is needed for fresh final evaluation. Recheck probability calibration, subgroup errors and action rates on that cycle. The provisional cutoffs are not approved capacity or cost settings. Live shadow comparison requires staff action logs. Squad recommendations additionally require a verified post-due overdue balance, current guardrail status and approved operating parameters.

## Revised action-rate audit

On 4,722 later validation bills, the revised bill-issue policy recommended calls for 41.42% of rural bills and 36.99% of urban bills. The corresponding percentages among bills ultimately paid within 60 days were 6.56% and 7.17%.

For low, middle and high socio-economic bands, call recommendation rates were 45.64%, 37.05% and 30.19%. Among bills ultimately paid within 60 days, those rates were 10.07%, 5.53% and 5.58%. A difference also remained within the broad INR 2,000–5,000 arrears band: 45 of 133 low-band bills (33.83%), 43 of 193 middle-band bills (22.28%), and 19 of 97 high-band bills (19.59%). These groups vary on inputs within each arrears band. Treat these differences as a targeted monitoring item in shadow review, without inferring a cause or an intervention effect from the offline table.
