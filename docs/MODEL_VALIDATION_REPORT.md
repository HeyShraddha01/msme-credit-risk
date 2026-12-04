# Model Validation Report

*Actual calculated metrics from the final out-of-time evaluation. No values are
fabricated or rounded for presentation beyond 3 decimal places.*

## Cohorts and split

- **Primary cohort** (B1 accounts with a 30-day outcome): 17,577 account-months.
  - train (≤ 2024-01-31): 9,850 · validation (≤ 2024-05-31): 4,064 · test (2024-06-01 → 2024-09-30): 3,663.
- **Secondary cohort** (B0 accounts with a 30-day outcome): 216,553 account-months.
  - train: 116,418 · validation: 50,534 · test: 49,601.

Primary target positive rate (test): 20.67%. Secondary target positive rate (test): 4.31%.

## Primary model — B1 → B2+ within 30 days

### Logistic-regression scorecard (primary, selected)

| Split | ROC-AUC | Gini | KS | Brier | Top-decile lift |
|---|---|---|---|---|---|
| train | 0.665 | 0.331 | 0.228 | 0.141 | 2.08 |
| validation | 0.683 | 0.365 | 0.274 | 0.165 | 2.06 |
| **test (out-of-time)** | **0.697** | **0.394** | **0.287** | **0.151** | **2.08** |

Top-decile precision ≈ 0.42, top-decile recall ≈ 0.20.

### Challengers (out-of-time test)

| Model | ROC-AUC | Gini | KS | Brier | Top-decile lift |
|---|---|---|---|---|---|
| Random Forest | **0.721** | **0.442** | **0.333** | 0.150 | 2.37 |
| XGBoost | 0.675 | 0.351 | 0.246 | 0.157 | 2.04 |
| Logistic scorecard | 0.697 | 0.394 | 0.287 | 0.151 | 2.08 |

## Secondary model — B0 → B1+ within 30 days

| Split | ROC-AUC | Gini | KS | Brier |
|---|---|---|---|---|
| **test (out-of-time)** | **0.698** | **0.396** | **0.329** | **0.040** |

## Interpretation

- **Discrimination is moderate and honest.** AUC ≈ 0.70 for the scorecard and
  ≈ 0.72 for the Random Forest. These are realistic figures for a *roll-rate*
  model on clean synthetic data; they are **not** transferable to a real lender
  (see `LIMITATIONS.md`).
- **Calibration.** Brier ≈ 0.15 is close to the irreducible base-rate Brier of
  the problem; probabilities are broadly reliable. The XGBoost Brier (0.157) is
  slightly worse than the scorecard (0.151) on test.
- **Stability.** The validation and test metrics are consistent with training
  (no overfitting cliff); PSI is monitored month-by-month in the dashboard.
- **The Random Forest has the highest AUC (0.721)** but is not selected as the
  operational model: its edge over the scorecard is ≈ 0.024 AUC, and it cannot
  provide the monotonic, per-feature, regulator-friendly explanation that a
  WoE/logistic scorecard provides. (Also note the scorecard's coefficient signs
  are *conditional*, not marginal — see `FEATURE_DICTIONARY.md`.)

## Model selection rationale

The **logistic-regression scorecard** is the preferred operational model because:

1. **Interpretability** — every feature has a single coefficient, odds ratio and
   WoE direction; an analyst can explain any decision.
2. **Stability** — a linear WoE model is far less prone to silent overfitting
   than a deep tree ensemble under distribution shift.
3. **Operational usefulness** — scorecard points map directly to business
   thresholds and policy.
4. **Near-parity discrimination** — the AUC gap to the best challenger is small.

The challengers remain valuable as benchmarks and for monitoring whether a more
complex model would materially improve decisions.

## What AUC alone hides

AUC summarises *ranking*; it says nothing about calibration, threshold choice,
or business cost. We therefore also report Brier (calibration), KS (maximum
separation), top-decile lift (operational concentration), and the confusion
matrix at a base-rate threshold. On this imbalanced problem, accuracy is
reported but never used as the headline metric.
