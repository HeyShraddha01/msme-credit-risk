# Limitations

## Synthetic-data limitations

- The portfolio is **simulated**. Relationships between features and delinquency
  are real *within* the simulation, but the simulation's distributions, stress
  dynamics and noise levels are design choices — not calibrated to a real lender.
- **Model performance is not transferable.** An out-of-time AUC of ≈ 0.68–0.72 on
  this synthetic data is not a prediction of performance on real accounts. Real
  MSME roll-rate models can perform worse (more noise, thinner data) or
  differently (different feature availability).

## No real-lender validation

- No comparison against actual lender outcomes, no champion/challenger history,
  no production monitoring data. This is a demonstration, not a validated
  production model.

## Model generalizability

- The scorecard is a **behavioural** model: it predicts a borrower's near-term
  transition from their *own* recent behaviour. It does not predict first-time
  default of new-to-credit borrowers well, and it is not an origination model.
- Trained on one synthetic vintage range and one macro scenario; it would need
  re-validation under materially different economic conditions.

## Regulatory limitations

- The **GNPA proxy** uses a simplified "DPD > 90" term-loan convention. A real
  GNPA computation depends on the lender, product, regulatory directions and
  account-specific rules (e.g., the 90-day overdue test for term loans vs the
  out-of-order test for cash-credit). This project is **not** a compliance system.
- **Priority thresholds and PSI thresholds are internal conventions**, not RBI-
  prescribed values.

## Potential segment bias

- The synthetic sector/state risk weights are assumptions; they could embed
  biases that would not hold in reality. A real deployment requires fairness and
  segment-bias review, especially across states and enterprise categories.

## Prediction uncertainty

- Probabilities are point estimates with no calibrated uncertainty bands.
- The 30-day horizon is coarse (monthly snapshots); intra-month transitions are
  approximated by the next snapshot.
- Features are snapshots of behaviour; sudden events (natural disaster, single
  large order loss) are only indirectly captured.

## Human-oversight requirements

- The application is **human-supervised decision support**. It does not — and
  must not be used to — automatically initiate calls, penalize borrowers or make
  adverse lending decisions.
- Every recommended action (manual review, follow-up, reminder, monitoring) is
  presented to an operator; the model never acts on its own.

## Engineering scope

This is a **demonstration / portfolio artefact**, not an operational deployment.
Concretely:

- **No git history or commits** — the repository was built in one pass without
  version-control history, so there is no commit-level evidence trail.
- **No CI/CD** — tests run locally only (`python run.py test`).
- **Unpinned dependencies** — `requirements.txt` uses `>=` ranges, not a lockfile;
  a fresh install may resolve newer versions than those it was built against.
- **Single-machine SQLite/Pandas** — scaling to several million accounts would
  require a columnar store, an ML serving layer and automated drift monitoring.
- **No authentication or multi-tenancy** — the dashboard assumes one local
  analyst; there are no roles, login or audit controls.

These are deliberate scope choices for a reproducible local project, not defects,
but they must not be mistaken for production readiness.

