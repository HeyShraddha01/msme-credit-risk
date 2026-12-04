# Metric Definitions

All metrics are computed from the SQLite database; no value is hardcoded.
Amounts are INR. "DPD" is the days the oldest unpaid instalment is overdue.

## Portfolio at Risk (PAR)

Exposure-weighted delinquency ratio.

```
PARx = Σ principal_outstanding of accounts with DPD >= x
     / Σ principal_outstanding of all active accounts
```

- **PAR30** — share of gross principal that is 30+ days overdue.
- **PAR60** — 60+ days overdue.
- **PAR90** — 90+ days overdue.

*Denominator:* gross principal outstanding of all accounts in the snapshot.
*Eligibility:* all active accounts on the reporting date.

## GNPA proxy

For this simplified term-loan demonstration, an account is treated as a gross
non-performing asset when its **DPD > 90** (the RBI term-loan convention is
"interest and/or instalment overdue for more than 90 days").

```
GNPA proxy = Σ total_outstanding of accounts with DPD > 90
           / Σ total_outstanding of all accounts (gross advances)
```

This is a **simplification**, not a full regulatory GNPA computation. Actual
applicability depends on the lender, product, regulatory directions and
account-specific rules.

## Roll rates

The share of an opening bucket that reaches a worse bucket over an observation
window (one month).

```
B1 -> B2 roll rate (account-count) = # B1 accounts that reach B2+ next month
                                      / # eligible opening B1 accounts

B1 -> B2 roll rate (exposure-weighted) = Σ principal of B1 accounts that reach B2+
                                          / Σ principal of opening B1 accounts
```

`B0 -> B1` is defined analogously. Accounts without a complete future window
(the final snapshot month) are excluded from the denominator.

## Cure rate

```
Cure rate = # B1 accounts that return to B0 next month / # opening B1 accounts
```

## Collection efficiency

```
Collection efficiency = cash collected during the period (by payment date)
                       / contractual dues falling due in the period (by due date)
```

Each instalment is a single payment allocation, so no rupee is counted twice.
The ratio may exceed 100% when arrears from earlier months are recovered.

## Promise-to-pay (PTP) fulfilment rate

```
PTP fulfilment rate = fulfilled promises / total promises-to-pay
```

A promise is fulfilled when the borrower pays at least the promised amount by
the promised date.

## Contact success rate

```
Contact success rate = successful contacts / total collection interactions
```

## Average payment delay

Mean of `payment_delay_days` over paid instalments (payment date − due date).

## Priority categories

Collections priority is a **business rule**, not a model output:

- **Critical** — predicted roll probability ≥ 60%, or DPD ≥ 61, or high exposure
  with multiple broken promises.
- **High** — probability 35–60%, or DPD 31–60, or ≥ 2 broken promises, or large exposure.
- **Medium** — probability 15–35%.
- **Low** — below 15%.

These thresholds are **internal conventions**, explicitly **not** RBI-prescribed.
