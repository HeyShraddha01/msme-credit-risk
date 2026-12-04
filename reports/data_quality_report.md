# Data Quality Report

## Row counts

- borrowers: 15,000
- loans: 15,000
- monthly_snapshots: 270,000
- payment_history: 441,828
- collections_log: 63,515
- economic_indicators: 8,232

## Primary key uniqueness (duplicate counts, expect 0)

- borrowers: 0
- loans: 0
- payment_history: 0
- collections_log: 0
- monthly_snapshots: 0
- economic_indicators: 0

## Foreign key integrity (orphan counts, expect 0)

- loans->borrowers: 0
- snapshots->loans: 0
- payments->loans: 0
- collections->loans: 0

## Missing values (cell count)

- borrowers: 0
- loans: 0
- monthly_snapshots: 0
- payment_history: 11864
- NULL payment_date rows (missed payments, legitimate): 5,932

## Range validity (expect 0)

- invalid_dpd: 0
- invalid_status: 0
- negative_outstanding: 0
- invalid_buckets: 0

## DPD bucket distribution

- B0: 229,019
- B1: 18,373
- B2: 8,167
- B3: 5,163
- B4: 9,278

## Payment status mix

- Bounced: 9,369
- Missed: 5,230
- Paid: 425,278
- Partial: 1,951

## Numeric summaries

- Payment delay days (paid): min=0, mean=10.2, max=502
- Total outstanding (INR): min=1,679, mean=333,099, max=2,506,125
- Sanctioned amount (INR): min=50,000, mean=709,813, max=2,500,000
