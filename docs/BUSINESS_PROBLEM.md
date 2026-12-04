# Business Problem

## The lending context

An Indian **MSME lender** (micro, small and medium enterprises) extends
short-to-medium-term term loans to small businesses — textile units, food
processors, retailers, fabricators, logistics firms and others. Each loan has a
fixed EMI schedule; borrowers repay monthly.

When a small business hits a cash-flow problem, it usually does not stop paying
abruptly. It first **delays** a payment, then pays **partially**, then begins to
**miss** instalments. An account passes through progressively worse stages of
delinquency:

```
On time  ->  1–30 DPD (B1)  ->  31–60 DPD (B2)  ->  61–90 DPD (B3)  ->  90+ DPD (B4 / NPA)
```

DPD ("days past due") is the number of days the oldest unpaid instalment is
overdue. The buckets B0–B4 are the standard way of reading this ladder.

## Why it matters

- **Early intervention is cheaper.** Reaching a borrower who is 15 days late is
  far more effective than pursuing one who is 150 days late. By B3/B4, recovery
  probability has collapsed and provisioning cost has risen.
- **Collections capacity is scarce.** A collections team cannot call every
  account daily. Effort must be concentrated on accounts where risk and
  outstanding exposure are both high.
- **Regulators watch the book.** The RBI's prudential norms require lenders to
  recognise bad assets and provide for them. Management needs early visibility
  of stress to steer the portfolio before it shows up in provisioning.

## The three decisions the product supports

1. **Portfolio health** — "How healthy is our book, and where is stress
   emerging?" (sector, state, bucket, trend).
2. **Early warning** — "Which B1 accounts are most likely to roll to B2 or worse
   in the next 30 days, and why?"
3. **Collections prioritization** — "Of the accounts we could work today, which
   ones should we call first?"

## What the product is *not*

- It is **not** a regulatory compliance / provisioning engine. The 90+ DPD GNPA
  proxy is a simplified term-loan convention for demonstration.
- It does **not** make lending or collection decisions automatically. Every
  recommended action is presented to a human operator.
- It predicts **roll-forward to a worse bucket**, not loan default, and not
  lifetime loss. The probability output is one input to a business decision,
  never the decision itself.

## Data foundation

The product is built on a **synthetic but behaviourally coherent** portfolio
(see `DATA_GENERATION.md`): loans, repayments, delinquency and collections are
simulated together so that the relationships the models learn are real
*within* the simulation, even though the records themselves are not real
borrowers.
