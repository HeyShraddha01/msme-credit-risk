"""Data generation orchestrator.

Runs the full synthetic portfolio simulation and writes the six relational
datasets as CSV files under data/raw/.
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from src import config
from src.data_generation import borrowers as bmod
from src.data_generation import loans as lmod
from src.data_generation import economic_indicators as emod
from src.data_generation import repayment_engine as rmod
from src.data_generation import collections as cmod


def _build_econ_lookup(econ: pd.DataFrame) -> dict:
    """(state, sector, 'YYYY-MM') -> synthetic_cashflow_stress_index."""
    econ = econ.copy()
    econ["ym"] = pd.to_datetime(econ["observation_date"]).dt.strftime("%Y-%m")
    return {
        (r.state, r.industry_sector, r.ym): r.synthetic_cashflow_stress_index
        for r in econ.itertuples()
    }


def generate_all(seed: int = config.SEED, verbose: bool = True) -> dict:
    """Generate all datasets. Returns a dict of DataFrames keyed by table name."""
    rng = np.random.default_rng(seed)
    t0 = time.time()

    if verbose:
        print("Generating borrowers ...")
    borrowers = bmod.generate_borrowers(config.N_BORROWERS, rng)

    if verbose:
        print("Generating loans & amortization schedules ...")
    loans = lmod.generate_loans(borrowers, rng)

    if verbose:
        print("Generating economic indicators ...")
    econ = emod.generate_economic_indicators(rng)
    econ_lookup = _build_econ_lookup(econ)

    if verbose:
        print("Simulating repayments (this is the slow step) ...")
    results = {}
    for i, loan in loans.iterrows():
        results[loan["loan_id"]] = rmod.simulate_loan(
            loan, borrowers.iloc[i], econ_lookup, rng
        )

    if verbose:
        print("Building payment history ...")
    payment_history = rmod.build_payment_history(loans, results)

    if verbose:
        print("Building monthly snapshots ...")
    snapshots = rmod.build_monthly_snapshots(loans, results)

    if verbose:
        print("Generating collections log ...")
    collections = cmod.generate_collections_log(snapshots, payment_history, results, rng)

    # Drop internal schedule column from loans before persisting.
    loans_out = loans.drop(columns=["_schedule"])

    datasets = {
        "borrowers": borrowers,
        "loans": loans_out,
        "monthly_snapshots": snapshots,
        "payment_history": payment_history,
        "collections_log": collections,
        "economic_indicators": econ,
    }

    for name, df in datasets.items():
        path = config.DATA_RAW_DIR / f"{name}.csv"
        df.to_csv(path, index=False)

    if verbose:
        print(f"Done in {time.time() - t0:.1f}s. "
              f"Snapshots: {len(snapshots):,} rows across "
              f"{snapshots['loan_id'].nunique():,} loans.")
    return datasets


if __name__ == "__main__":
    generate_all()
