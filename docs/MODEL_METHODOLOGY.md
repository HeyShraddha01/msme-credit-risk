# Model Methodology

## Target construction

**Primary problem.** Given an account currently in **B1** (1–30 DPD), estimate
the probability it reaches **B2 or worse** (DPD ≥ 31) within the next 30 days
(operationally: by the next monthly snapshot).

```
target = 1  if next snapshot dpd_bucket ∈ {B2, B3, B4}
target = 0  if next snapshot dpd_bucket ∈ {B0, B1}
```

Accounts that cure or remain in B1 are non-events. Observations without a
complete 30-day future window (the final snapshot month) are excluded from
supervised training and evaluation. This is **not** loan-default prediction.

**Secondary problem.** An early-warning model for **B0** accounts: probability
of transitioning to B1+ within 30 days. Kept entirely separate.

## Feature engineering

Point-in-time features (see `FEATURE_DICTIONARY.md`) across payment behaviour,
delinquency, exposure, business and collections. Two leakage safeguards are
central:

1. Payment-behaviour features are materialised **inside the repayment engine**
   using the per-instalment allocation ledger, so a payment made *after* the
   snapshot can never influence the feature.
2. A broken promise is only counted once its promise date has passed by the
   snapshot.

## Weight of Evidence (WoE) and Information Value (IV)

For each predictor, observations are binned (quantile bins for numeric,
natural levels for categorical). Within a bin:

```
dist_good = # non-events in bin / # non-events overall
dist_bad  = # events in bin / # events overall
WoE = ln(dist_good / dist_bad)          # higher WoE => safer
IV  = Σ (dist_good - dist_bad) · WoE
```

- "good" = non-event (target 0), "bad" = event (target 1).
- Zero-event / zero-non-event bins are smoothed with +0.5 (Laplace).
- A **higher WoE** means the bin is dominated by non-delinquent accounts (safer).
- IV ranks predictive association; it is not proof of causality and is not used
  as the sole model-input selection rule.

## Logistic regression (primary model)

A logistic regression is fit on the **WoE-transformed** predictors:

```
logit = ln(P(bad) / P(good)) = β₀ + Σ βᵢ · WoEᵢ
```

Coefficients and odds ratios (e^β) give an interpretable, monotonic
relationship per feature. The probability output is kept **separate** from the
scorecard points.

### Scorecard points

```
B = PDO / ln(2)                     # PDO = 20
A = base_score − B · ln(base_odds)  # base_score = 600, base_odds = 20:1
score = A − B · logit
```

Higher score = safer. Base score, base odds and PDO are documented conventions.

## Challenger models

Random Forest and XGBoost are trained on the same features (one-hot encoded
categoricals) as challengers. They are evaluated on identical splits and are
*not* assumed to be better merely because they are more complex.

## Model validation

**Chronological splitting** — earlier months train, middle months validate, the
latest eligible months test out-of-time:

| Split | Snapshot months |
|---|---|
| train | ≤ 2024-01-31 |
| validation | 2024-02-01 … 2024-05-31 |
| test (out-of-time) | 2024-06-01 … 2024-09-30 |

The final month (2024-10-31) has no 30-day outcome and is excluded. All
preprocessing (WoE bins, one-hot encoding, scaling) is fit on **training data
only** and applied unchanged to validation and test. The test set is never used
for tuning.

Because every borrower spans the full panel, the same borrower can appear in
more than one period — this is standard and correct for a behavioural scorecard
(the model predicts a borrower's future from their own past). The anti-leakage
guarantee is **temporal**, not cross-sectional: no feature uses future
information, and no identifier is a predictor.

### Metrics

ROC-AUC; Gini = 2·AUC − 1; KS = max separation between the cumulative event and
non-event distributions; precision/recall/F1 (at a base-rate threshold);
confusion matrix; Brier score; calibration; precision and recall at the top-risk
decile; lift and cumulative gains. Accuracy is reported but never the headline
metric (imbalanced classes).

## Population Stability Index (PSI)

PSI compares the score distribution of a reference (training) population with a
scoring population using **fixed bins derived from the reference only**.

```
PSI = Σ (actual%ᵢ − expected%ᵢ) · ln(actual%ᵢ / expected%ᵢ)
```

Warning thresholds (0.10 warning, 0.25 alert) are **internal monitoring
conventions**, not universal regulatory standards.

## SHAP

SHAP decomposes an individual prediction into per-feature contributions
(TreeExplainer for XGBoost, LinearExplainer / coefficient decomposition for the
scorecard). It explains a prediction; it is **not** causal evidence.

## Interpreting coefficients: conditional vs marginal

A logistic coefficient is the effect of a feature *holding the others fixed*, not
its raw bivariate direction. Because the delinquency features are collinear
(current_dpd, previous_month_dpd, dpd_change_3m, maximum_dpd_6m all derive from
one DPD series), and because some features carry conditional meaning
(bounce_frequency_3m is a *payment attempt*, so its sign is negative), the
coefficient report must be read jointly — see the "Reading coefficient signs"
note in `FEATURE_DICTIONARY.md`. Do not overstate a simple monotonic direction
for every feature.

## Model selection

The logistic-regression scorecard is selected operationally for
**interpretability, stability and usability**, accepting a small discrimination
gap versus the Random Forest. See `MODEL_VALIDATION_REPORT.md` for the numbers
and rationale.
