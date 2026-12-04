"""Synthetic collections activity log.

Interactions are generated for months in which an account is delinquent.
Promise-to-pay fulfilment is checked against the *actual* repayment ledger so
that collections outcomes stay coherent with simulated payments.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config


_CHANNELS = ["Call", "SMS", "Field Visit", "Email", "WhatsApp"]
_CHANNEL_P = [0.52, 0.26, 0.10, 0.07, 0.05]
_OUTCOMES = [
    "Contacted - Promise to Pay",
    "Contacted - No Promise",
    "Not Contacted",
    "Wrong Number",
    "Dispute Raised",
    "Hardship Request",
]


def generate_collections_log(
    snapshots: pd.DataFrame,
    payment_history: pd.DataFrame,
    results: dict,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Generate collection interactions for delinquent account-months."""
    # payment records per loan for promise fulfilment checks
    pays = payment_history[payment_history["payment_date"].notna()][
        ["loan_id", "payment_date", "amount_paid"]
    ].copy()
    pays["payment_date"] = pd.to_datetime(pays["payment_date"])
    pay_by_loan = {lid: g for lid, g in pays.groupby("loan_id")}

    rows = []
    interaction_counter = 0

    delinq = snapshots[snapshots["dpd"] > 0]
    for (lid, snap_date), grp in delinq.groupby(["loan_id", "snapshot_date"]):
        dpd = int(grp["dpd"].iloc[0])
        risk = results[lid]["latent_risk"]
        # responsiveness: higher risk -> harder to reach / less likely to keep PTP
        responsiveness = float(np.clip(0.9 - risk * 0.6 + rng.normal(0, 0.1), 0.1, 0.95))

        n_int = 1 if dpd <= 30 else rng.integers(1, 4)
        for _ in range(n_int):
            interaction_counter += 1
            day = int(rng.integers(1, 28))
            interaction_date = pd.Timestamp(snap_date).replace(day=1) + pd.DateOffset(days=day - 1)
            channel = rng.choice(_CHANNELS, p=_CHANNEL_P)

            contacted = rng.random() < responsiveness
            if contacted:
                if rng.random() < (0.35 + responsiveness * 0.3):
                    outcome = "Contacted - Promise to Pay"
                else:
                    outcome = rng.choice(["Contacted - No Promise", "Hardship Request"],
                                        p=[0.75, 0.25])
            else:
                outcome = rng.choice(
                    ["Not Contacted", "Wrong Number", "Dispute Raised"],
                    p=[0.7, 0.15, 0.15],
                )

            ptp_date = ptp_amount = None
            fulfilled = None
            if outcome == "Contacted - Promise to Pay":
                # Promise amount tied to instalment size (0.5-2 EMIs), which a
                # stressed borrower can realistically commit to within ~2 weeks.
                emi_due = float(grp["emi_due"].iloc[0])
                ptp_amount = round(emi_due * rng.uniform(0.5, 2.0), 2)
                ptp_date = interaction_date + pd.DateOffset(days=int(rng.integers(3, 16)))
                # fulfilled if the borrower paid >= promised amount by the promise date
                lp = pay_by_loan.get(lid)
                paid_by = 0.0
                if lp is not None:
                    mask = (lp["payment_date"] > interaction_date) & (lp["payment_date"] <= ptp_date)
                    paid_by = float(lp.loc[mask, "amount_paid"].sum())
                fulfilled = int(paid_by >= ptp_amount - 0.01)

            rows.append({
                "interaction_id": f"C{interaction_counter:08d}",
                "loan_id": lid,
                "interaction_date": interaction_date.date(),
                "interaction_channel": channel,
                "interaction_outcome": outcome,
                "promise_to_pay_date": ptp_date.date() if ptp_date is not None else None,
                "promise_to_pay_amount": ptp_amount,
                "promise_fulfilled": fulfilled,
                "contact_success": int(contacted),
            })

    return pd.DataFrame(rows)
