# Feature Dictionary

All engineered features are computed from information available **on or before
the scoring (snapshot) date**. Future payments, future collection outcomes and
future DPD are never used. Identifiers and future-dated columns are excluded
from the model feature set.

Columns in **bold** are categorical (used in one-hot encoding for tree models
and as natural WoE bins for the scorecard). All others are numeric.

## Payment behaviour

| Feature | Definition / formula | Source | Business meaning | Expected relation to delinquency | Leakage notes |
|---|---|---|---|---|---|
| days_since_last_payment | days since the most recent payment credited on/before the snapshot (9999 = never) | ledger (materialised in snapshots) | Recency of repayment | higher ⇒ higher risk | point-in-time; future payments excluded |
| missed_emi_count_3m | # instalments due in the last 3 months still unpaid at the snapshot | monthly_snapshots | Recent misses | higher ⇒ higher risk | point-in-time |
| missed_emi_count_6m | # instalments due in the last 6 months still unpaid | monthly_snapshots | Sustained misses | higher ⇒ higher risk | point-in-time |
| partial_payment_frequency_3m | share of trailing-3m instalments paid partially | ledger | Struggling to pay in full | higher ⇒ higher risk | point-in-time |
| payment_to_due_ratio | cash received in the snapshot month ÷ EMI due | monthly_snapshots | Ability to keep current | lower ⇒ higher risk | contemporaneous |
| payment_delay_mean_3m | mean payment delay (days) of trailing-3m instalments paid as of snapshot | ledger | How late the borrower pays | higher ⇒ higher risk | point-in-time |
| payment_delay_trend | mean delay (latest month) − mean delay (prior month) | ledger | Whether lateness is worsening | positive ⇒ higher risk | point-in-time |
| bounce_frequency_3m | share of trailing-3m instalments whose payment attempt bounced | ledger | Attempted-but-failed payments | **lower** roll risk (a bounce is an attempt to pay — see note) | point-in-time (attempt date filtered) |
| consecutive_missed_payments | consecutive unpaid instalments ending at the most recent due date | ledger | Momentum of default | higher ⇒ higher risk | point-in-time |

## Delinquency behaviour

| Feature | Definition / formula | Source | Business meaning | Expected relation | Leakage notes |
|---|---|---|---|---|---|
| current_dpd | days past due at the snapshot | monthly_snapshots | Current depth of delinquency | higher ⇒ higher risk | contemporaneous |
| previous_month_dpd | DPD one month earlier | monthly_snapshots (lag) | Recent trajectory | higher ⇒ higher risk | lagged |
| dpd_change_3m | DPD − DPD three months earlier | lag | Worsening or improving | positive ⇒ higher risk | lagged |
| maximum_dpd_6m | max DPD over trailing 6 months | lag | Worst recent position | higher ⇒ higher risk | lagged |
| number_of_bucket_transitions_6m | # bucket changes in trailing 6 months | lag | Volatility | higher ⇒ higher risk | lagged |
| previous_cure_frequency_6m | # times the account returned to B0 from B1+ in trailing 6m | lag | History of recovery | higher ⇒ lower risk | lagged |

## Exposure & loan characteristics

| Feature | Definition / formula | Source | Business meaning | Expected relation | Leakage notes |
|---|---|---|---|---|---|
| principal_outstanding | principal still owed | monthly_snapshots | Exposure | higher ⇒ higher exposure risk | contemporaneous |
| sanctioned_amount | original limit | loans | Loan size | higher ⇒ varies by segment | static |
| disbursed_amount | amount disbursed | loans | Draw size | — | static |
| interest_rate | annual rate | loans | Risk-based price | higher ⇒ higher risk | static |
| tenure_months | original term | loans | Contract length | varies | static |
| emi_amount | monthly instalment | loans | Repayment burden | higher (relative to income) ⇒ higher risk | static |
| utilization_ratio | principal_outstanding ÷ sanctioned_amount | loans + snapshots | How much of the limit is still drawn | lower ⇒ nearer repayment | contemporaneous |
| loan_vintage_months | months since disbursement | loans + snapshot | Seasoning | varies (seasoned ⇒ lower risk) | derived |
| loan_tenure_remaining | tenure_months − vintage | loans + snapshot | Remaining obligation | varies | derived |
| secured_flag | 1 if secured | loans | Collateral | 0 ⇒ higher risk | static |

## Business characteristics

| Feature | Definition | Source | Business meaning | Expected relation | Leakage notes |
|---|---|---|---|---|---|
| **industry_sector** | MSME sector | borrowers | Sector risk profile | construction/hospitality ⇒ higher | static |
| **enterprise_category** | Micro / Small / Medium | borrowers | Firm size | Micro ⇒ higher | static |
| business_vintage_years | years in business | borrowers | Maturity | newer ⇒ higher | static |
| **state** | state of operation | borrowers | Regional conditions | varies | static |
| synthetic_cashflow_stress_index | simulated state×sector×month stress | economic_indicators | Macro/business stress | higher ⇒ higher risk | contemporaneous, simulated |
| synthetic_cost_pressure_index | simulated cost pressure | economic_indicators | Input-cost stress | higher ⇒ higher risk | contemporaneous, simulated |
| synthetic_demand_index | simulated demand | economic_indicators | Demand conditions | lower ⇒ higher risk | contemporaneous, simulated |

## Collections behaviour

| Feature | Definition / formula | Source | Business meaning | Expected relation | Leakage notes |
|---|---|---|---|---|---|
| contact_success_rate_3m | share of trailing-3m interactions that reached the borrower | collections_log | Reachability | lower ⇒ higher risk | only interactions before snapshot |
| previous_promise_to_pay_count | total promises-to-pay made on/before snapshot | collections_log | Engagement / past promises | higher ⇒ mixed (stressed but engaged) | point-in-time |
| broken_promise_count_3m | trailing-3m promises broken (promise date passed and unpaid) | collections_log | Unreliability | higher ⇒ higher risk | only counted once promise date ≤ snapshot |
| days_since_last_successful_contact | days since last successful contact (9999 = never) | collections_log | Recency of reach | higher ⇒ higher risk | point-in-time |

## Reading coefficient signs (conditional, not marginal)

The sign of a logistic-regression coefficient is the effect of that feature
**holding every other feature fixed** — it is not the raw bivariate direction.
Two features illustrate this:

- **`bounce_frequency_3m` has a *negative* coefficient.** Naively, a bounced
  payment looks like stress. But a bounce is a *payment attempt* that failed at
  the bank, versus accounts that never attempted to pay at all. Empirically, B1
  accounts with a bounce roll to B2+ at **11.6%**, while B1 accounts with no
  bounce roll at **23.1%** — an attempt to pay (even a failed one) is a signal of
  willingness and partial liquidity, so higher bounce frequency is associated
  with *lower* roll risk once other stress features are controlled for.
- **`previous_month_dpd` has a *positive* coefficient, and the delinquency
  features are collinear.** `current_dpd`, `previous_month_dpd`, `dpd_change_3m`
  and `maximum_dpd_6m` are all derived from the same DPD series, so their
  coefficients must be read jointly, not one at a time. Chronically delinquent
  B1 accounts (previous DPD > 0) roll at **25.0%** versus **16.4%** for accounts
  newly entering B1 (previous DPD = 0) — consistent with the positive sign, but
  the magnitude is shared across the collinear family.

Conclusion: do **not** claim that every feature has a monotonic, intuitively
signed direction. Explain the coefficient signs jointly and against the
underlying business behaviour.

## Excluded from modelling (leakage-prone)

`loan_id`, `borrower_id`, `business_name`, `snapshot_date`, `dpd_bucket`,
`dpd` (raw, replaced by `current_dpd`), `next_bucket`, `primary_target`,
`secondary_target`, and any future-dated payment/collection fields.

> **Note on IV**: Information Value measures *predictive association*, not
> causality or business value. A high-IV feature is not automatically the best
> operational feature, and a low-IV feature is not automatically useless.
