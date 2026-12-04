# Data Generation

The dataset is a **reproducible, synthetic** Indian MSME lending portfolio. It is
*not* a generic consumer-credit default dataset and *not* random columns with
random labels. Delinquency **emerges** from a coherent repayment simulation.

All generation is seeded (`SEED = 42` in `src/config.py`) so the exact same
dataset is reproduced on any machine.

## Portfolio specification

- 15,000 borrowers, one primary loan each.
- 18 monthly snapshots per loan = 270,000 account-months.
- Loan amounts ₹50,000 – ₹25,00,000; tenure 24–60 months; 9–24% APR.
- 14 Indian states and 14 industry sectors.

## Step 1 — borrowers

Fictional businesses with a name, ownership/registration type, enterprise
category (Micro/Small/Medium), industry sector, state/district, and business
vintage. Enterprise category and registration type are correlated for coherence.

## Step 2 — loans & schedules

Each borrower receives one term loan with a sanctioned amount (log-normal,
truncated), a disbursed amount, a risk-based interest rate (higher for
unsecured/smaller loans), a tenure, and a standard amortization schedule
(equated monthly instalment). Disbursement is spread over the 24 months before
the panel window, so vintage varies; tenure is chosen so every loan remains
active across the full 18-month window.

## Step 3 — repayment engine (the core)

Each borrower is assigned a latent risk score built from observable
characteristics (sector, category, vintage, security, rate, EMI burden) plus
idiosyncratic noise, and one of three **trajectories**:

- **good** (~55%) — low, stable stress; pays on time.
- **transient** (~30%) — occasional short cash-flow shocks that cause a missed
  payment, then recover.
- **deteriorating** (~15%) — persistent drift upward, with occasional recovery
  months.

Each month the borrower's **stress** = base + drift + AR(1) noise + a transient
shock + the contemporaneous economic stress index + seasonality. Stress drives a
banded payment decision:

| Stress | Payment behaviour |
|---|---|
| < 0.25 | full payment (clears arrears) → cure |
| 0.25–0.45 | current EMI only (arrears roll forward) |
| 0.45–0.70 | partial payment |
| ≥ 0.70 | miss (occasionally a token partial) |

Late payments can **bounce** (fail to credit), a leading indicator of stress.

Payments are allocated **FIFO** to the oldest unpaid instalments. Each instalment
records its allocations `(payment_date, amount)`, so DPD and outstanding balances
can be reconstructed **point-in-time** at any snapshot date — a borrower who
misses July and catches up in August still shows DPD > 0 at the July snapshot.

## Step 4 — monthly snapshots

For each of the 18 month-end dates, the engine computes from the ledger:
principal/interest/total outstanding, EMI due, **DPD** (days since the oldest
unpaid instalment), the DPD bucket (B0–B4), account status (Current / Overdue /
NPA), utilization ratio, payment-to-due ratio, missed-EMI counts, and the
point-in-time payment-behaviour features.

## Step 5 — collections log

For months in which an account is delinquent, collection interactions are
generated (call/SMS/field visit/email/WhatsApp) with an outcome, a
promise-to-pay (amount tied to instalment size, 0.5–2 EMIs, due in ~2 weeks),
and fulfilment checked against the *actual* ledger. Contact success correlates
inversely with the borrower's latent risk.

## Step 6 — economic indicators

Synthetic state×sector×month indices (demand, cost pressure, cash-flow stress)
generated from fixed effects + seasonality + an AR(1) trend. These are
**simulated contextual variables**, not real government or market statistics.
They feed the repayment stress process, so they genuinely influence delinquency
and are usable as contemporaneous predictors.

## Delinquency calibration

The parameters are tuned so the emergent portfolio is realistic and the models
have signal:

- DPD buckets: B0 ≈ 85%, B1 ≈ 7%, B2 ≈ 3%, B3 ≈ 2%, B4 ≈ 3%.
- PAR30 ≈ 17%, PAR90 ≈ 10% (a deliberately stressed scenario).
- B1 → B2 30-day roll rate ≈ 20%; B0 → B1 rate ≈ 5%.

Delinquency is never assigned independently of the simulated repayment
behaviour, and no artificial identifier or direct label leakage is introduced.
