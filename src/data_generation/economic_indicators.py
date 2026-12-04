"""Synthetic economic contextual indicators (state x sector x month).

These are SIMULATED contextual variables, not actual government or market
statistics. They feed the repayment-stress process so that the behavioural
stress index genuinely influences delinquency (and can be used as a
contemporaneous predictor without leakage).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config
from src.data_generation.loans import parse_month


def _month_sequence(start_ym: str, n_months: int) -> list[pd.Timestamp]:
    start = parse_month(start_ym)
    return [start + pd.DateOffset(months=k) for k in range(n_months)]


def generate_economic_indicators(rng: np.random.Generator) -> pd.DataFrame:
    """Generate synthetic demand/cost/stress indices for every (month, state, sector).

    The indicator window covers the loan-origination window plus the snapshot
    window so every snapshot month has a contemporaneous indicator.
    """
    # Cover disbursement window + snapshot window.
    start = parse_month(config.FIRST_SNAPSHOT_MONTH) - pd.DateOffset(
        months=config.MAX_VINTAGE_MONTHS
    )
    months = [start + pd.DateOffset(months=k)
              for k in range(config.MAX_VINTAGE_MONTHS + config.N_SNAPSHOT_MONTHS)]

    sectors = config.INDUSTRY_SECTORS
    states = config.STATES

    # Fixed effects: state/sector base levels for each index.
    state_fe = {s: rng.uniform(-8, 8) for s in states}
    sector_demand_fe = {s: rng.uniform(-10, 10) for s in sectors}
    sector_cost_fe = {s: rng.uniform(-8, 8) for s in sectors}

    # Seasonality by month-of-year (1..12) for demand and cost.
    month_of_year = [d.month for d in months]
    seasonal_demand = {m: rng.uniform(-6, 6) for m in range(1, 13)}
    seasonal_cost = {m: rng.uniform(-4, 4) for m in range(1, 13)}

    n_months = len(months)
    # AR(1) innovations shared per sector (so a sector trends together).
    ar_phi = 0.85
    rows = []
    for sector in sectors:
        demand_state = rng.normal(0, 4)
        cost_state = rng.normal(0, 3)
        for t, d in enumerate(months):
            demand_state = ar_phi * demand_state + rng.normal(0, 4)
            cost_state = ar_phi * cost_state + rng.normal(0, 3)
            for state in states:
                demand = (100 + state_fe[state] + sector_demand_fe[sector]
                          + seasonal_demand[d.month] + demand_state)
                cost = (100 + state_fe[state] * 0.5 + sector_cost_fe[sector]
                        + seasonal_cost[d.month] + cost_state)
                # Cashflow stress is a nonlinear blend: higher cost + lower demand.
                stress = 100 + (cost - 100) * 0.7 - (demand - 100) * 0.6 \
                    + rng.normal(0, 3)
                rows.append({
                    "observation_date": d.date(),
                    "state": state,
                    "industry_sector": sector,
                    "synthetic_demand_index": round(demand, 2),
                    "synthetic_cost_pressure_index": round(cost, 2),
                    "synthetic_cashflow_stress_index": round(stress, 2),
                })
    return pd.DataFrame(rows)
