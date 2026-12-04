"""Synthetic loan origination and amortization schedule generation."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config


def _month_end(year: int, month: int) -> pd.Timestamp:
    """Return the last calendar day of (year, month)."""
    if month == 12:
        nxt = pd.Timestamp(year=year + 1, month=1, day=1)
    else:
        nxt = pd.Timestamp(year=year, month=month + 1, day=1)
    return nxt - pd.Timedelta(days=1)


def parse_month(ym: str) -> pd.Timestamp:
    """'YYYY-MM' -> month-end Timestamp."""
    y, m = ym.split("-")
    return _month_end(int(y), int(m))


def emi_amount(principal: float, annual_rate_pct: float, tenure_months: int) -> float:
    """Equated monthly instalment (EMI) for a standard amortizing term loan."""
    r = annual_rate_pct / 100.0 / 12.0
    if r == 0:
        return principal / tenure_months
    return principal * r * (1 + r) ** tenure_months / ((1 + r) ** tenure_months - 1)


def amortization_schedule(
    principal: float, annual_rate_pct: float, tenure_months: int,
    disbursement_date: pd.Timestamp,
) -> list[dict]:
    """Build the contractual repayment schedule (one dict per instalment).

    Returns a list with keys: instalment_no, due_date, emi (due amount),
    interest, principal.
    """
    r = annual_rate_pct / 100.0 / 12.0
    emi = emi_amount(principal, annual_rate_pct, tenure_months)
    balance = principal
    schedule = []
    for k in range(1, tenure_months + 1):
        interest = balance * r
        principal_part = emi - interest
        if k == tenure_months:
            principal_part = balance  # final instalment clears residual
            emi_k = interest + principal_part
        else:
            emi_k = emi
        balance -= principal_part
        due_date = disbursement_date + pd.DateOffset(months=k)
        schedule.append({
            "instalment_no": k,
            "due_date": due_date.normalize(),
            "emi": round(emi_k, 2),
            "interest": round(interest, 2),
            "principal": round(principal_part, 2),
        })
    return schedule


def generate_loans(borrowers: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Generate one primary loan per borrower with a coherent amortization schedule."""
    n = len(borrowers)
    first_snapshot = parse_month(config.FIRST_SNAPSHOT_MONTH)
    window_start = first_snapshot - pd.DateOffset(months=config.MAX_VINTAGE_MONTHS)

    # Vintage in months at the first snapshot (1..MAX_VINTAGE_MONTHS).
    vintage_months = rng.integers(1, config.MAX_VINTAGE_MONTHS + 1, size=n)
    # Disburse early in the month (day 1..15) so instalments fall due before the
    # month-end snapshot: a single missed payment then lands in B1 (not B0->B2).
    disbursement_dates = pd.to_datetime([
        (first_snapshot - pd.DateOffset(months=int(v))).replace(day=int(d))
        for v, d in zip(vintage_months, rng.integers(1, 16, size=n))
    ])

    # Tenure: long enough that the loan is still active through the window,
    # plus 0..12 months of remaining tail.
    tail = rng.integers(0, 13, size=n)
    tenure = np.clip(vintage_months + config.N_SNAPSHOT_MONTHS + tail,
                     config.MIN_TENURE_MONTHS, config.MAX_TENURE_MONTHS).astype(int)

    # Sanctioned amount: log-normal, truncated to [MIN, MAX].
    log_lo = np.log(config.MIN_SANCTIONED)
    log_hi = np.log(config.MAX_SANCTIONED)
    mu, sigma = 13.1, 0.95
    amounts = rng.lognormal(mu, sigma, size=n)
    amounts = np.clip(amounts, config.MIN_SANCTIONED, config.MAX_SANCTIONED)
    sanctioned = np.round(amounts, -3)  # round to nearest 1,000

    # Disbursed amount: 90-100% of sanctioned.
    disbursed = np.round(sanctioned * rng.uniform(0.90, 1.0, size=n), -2)

    # Secured status correlates with size: larger loans more likely secured.
    secured_prob = np.clip(0.45 + (sanctioned - config.MIN_SANCTIONED)
                           / (config.MAX_SANCTIONED - config.MIN_SANCTIONED) * 0.45,
                           0.45, 0.90)
    secured = rng.random(n) < secured_prob

    # Interest rate: risk-based. Unsecured/smaller => higher. 9%..24%.
    base_rate = rng.uniform(9.0, 12.0, size=n)
    size_adj = np.clip((config.MAX_SANCTIONED - sanctioned)
                       / (config.MAX_SANCTIONED - config.MIN_SANCTIONED) * 4.0,
                       0.0, 4.0)
    unsec_adj = np.where(secured, 0.0, rng.uniform(2.5, 6.5, size=n))
    rates = np.clip(base_rate + size_adj + unsec_adj, 9.0, 24.0)
    rates = np.round(rates, 2)

    # Product choice driven by size / secured status.
    def _product(i):
        if sanctioned[i] < 300_000:
            return rng.choice([
                "MSME Term Loan - Working Capital",
                "MSME Business Loan (Unsecured)",
            ])
        if sanctioned[i] < 1_000_000:
            return rng.choice([
                "MSME Term Loan - Working Capital",
                "MSME Term Loan - Machinery Purchase",
                "MSME Term Loan - Business Expansion",
            ])
        return rng.choice([
            "MSME Term Loan - Machinery Purchase",
            "MSME Term Loan - Business Expansion",
            "Equipment Finance",
        ])

    products = [_product(i) for i in range(n)]

    rows = []
    for i in range(n):
        sched = amortization_schedule(
            disbursed[i], rates[i], int(tenure[i]), disbursement_dates[i]
        )
        rows.append({
            "loan_id": f"L{i + 1:06d}",
            "borrower_id": f"B{i + 1:06d}",
            "loan_product": products[i],
            "sanctioned_amount": float(sanctioned[i]),
            "disbursed_amount": float(disbursed[i]),
            "interest_rate": float(rates[i]),
            "tenure_months": int(tenure[i]),
            "emi_amount": round(emi_amount(disbursed[i], rates[i], int(tenure[i])), 2),
            "disbursement_date": disbursement_dates[i].date(),
            "maturity_date": sched[-1]["due_date"].date(),
            "secured_status": "Secured" if secured[i] else "Unsecured",
            "repayment_frequency": "Monthly",
            "_schedule": sched,
        })

    df = pd.DataFrame(rows)
    return df
