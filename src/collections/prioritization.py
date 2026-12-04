"""Collections prioritization engine.

A transparent business-decision layer that is deliberately separate from the
model. The predicted roll-forward probability is ONE input to priority — it is
NOT the same thing as collection priority. Priority is a documented rule-based
combination of risk, exposure, DPD urgency, broken promises and contact history.

Thresholds are internal business conventions, NOT RBI-prescribed values.
"""
from __future__ import annotations

import sqlite3

import joblib
import numpy as np
import pandas as pd

from src import config

# (threshold, category) — probability bands (highest first).
PROBABILITY_BANDS = [(0.60, "Critical"), (0.35, "High"), (0.15, "Medium"), (0.0, "Low")]
_LEVEL = {"Low": 0, "Medium": 1, "High": 2, "Critical": 3}

RECOMMENDED_ACTION = {
    "Critical": "Immediate manual review",
    "High": "Priority collection follow-up",
    "Medium": "Scheduled reminder",
    "Low": "Routine monitoring",
}

HIGH_EXPOSURE_THRESHOLD = 1_500_000  # INR


def base_band(roll_prob: float) -> str:
    for thr, label in PROBABILITY_BANDS:
        if roll_prob >= thr:
            return label
    return "Low"


def assign_priority(roll_prob, dpd: int, outstanding: float,
                    broken_promises: int, contact_success_rate: float,
                    model_source: str) -> tuple:
    """Return (priority_category, reasons list).

    ``model_source`` disambiguates the three prediction problems the queue
    otherwise mixes:
      * 'primary'        — B1 account, primary-model roll probability.
      * 'secondary'      — B0 account, secondary early-warning probability.
      * 'already_rolled' — B2/B3/B4 account: no roll-forward probability is
                           predicted (it has already rolled); DPD drives priority.
    """
    reasons = []

    if model_source == "already_rolled":
        level = 3 if dpd >= 61 else 2
        reasons.append(f"DPD {dpd} days — already rolled to B2+")
    elif dpd >= 1:
        # B1 account: probability bands apply (may escalate further below).
        level = _LEVEL[base_band(roll_prob)]
        reasons.append(f"B1 roll probability {roll_prob:.0%}")
    else:
        # B0 account: early-warning signal only — never Critical/High by itself.
        level = max(0, _LEVEL[base_band(roll_prob)] - 1)
        reasons.append(f"B0 early-warning probability {roll_prob:.0%}")

    if outstanding >= HIGH_EXPOSURE_THRESHOLD and level < 3:
        level += 1
        reasons.append("Large exposure (>= ₹15 lakh)")
    if broken_promises >= 2 and level < 3:
        level += 1
        reasons.append("2+ broken promises to pay")
    if dpd > 0 and contact_success_rate == 0:
        reasons.append("Unreachable (0% contact success)")

    return ["Low", "Medium", "High", "Critical"][level], reasons


def _score_latest(conn: sqlite3.Connection, features: pd.DataFrame) -> pd.DataFrame:
    """Score the latest snapshot with the primary (B1) and secondary (B0) models."""
    latest = features["snapshot_date"].max()
    frame = features[features["snapshot_date"] == latest].copy()

    prim = joblib.load(config.MODELS_DIR / "primary_scorecard.joblib")
    sec = joblib.load(config.MODELS_DIR / "secondary_scorecard.joblib")

    p_binner, p_model = prim["binner"], prim["scorecard"]
    s_binner, s_model = sec["binner"], sec["scorecard"]

    b1 = frame["dpd_bucket"] == "B1"
    b0 = frame["dpd_bucket"] == "B0"
    b2plus = frame["dpd_bucket"].isin(["B2", "B3", "B4"])

    prob = pd.Series(np.nan, index=frame.index)
    source = pd.Series("", index=frame.index, dtype=object)
    if b1.any():
        woe = p_binner.transform(frame.loc[b1])[p_binner.woe_columns]
        prob.loc[b1] = p_model.predict_proba(woe)
        source.loc[b1] = "primary"
    if b0.any():
        woe = s_binner.transform(frame.loc[b0])[s_binner.woe_columns]
        prob.loc[b0] = s_model.predict_proba(woe)
        source.loc[b0] = "secondary"
    if b2plus.any():
        # already rolled: leave probability NaN (not a predicted roll-forward).
        source.loc[b2plus] = "already_rolled"

    frame["predicted_roll_probability"] = prob
    frame["model_source"] = source
    return frame


def build_collection_queue(conn: sqlite3.Connection, features: pd.DataFrame) -> pd.DataFrame:
    """Build the prioritized collection queue for the latest snapshot."""
    frame = _score_latest(conn, features)

    # lifetime broken promises per loan (from collections log)
    coll = pd.read_sql_query(
        "SELECT loan_id, promise_fulfilled, interaction_outcome FROM collections_log "
        "WHERE interaction_outcome = 'Contacted - Promise to Pay'", conn)
    broken = coll[coll["promise_fulfilled"] == 0].groupby("loan_id").size()
    frame["broken_promise_count"] = frame["loan_id"].map(broken).fillna(0).astype(int)

    # borrower attributes (frame already carries sector/state; only add name)
    b = pd.read_sql_query("SELECT borrower_id, business_name FROM borrowers", conn)
    frame = frame.merge(b, on="borrower_id", how="left")

    rows = []
    for _, r in frame.iterrows():
        prob = r["predicted_roll_probability"]
        prob = float(prob) if pd.notna(prob) else None
        prio, reasons = assign_priority(
            prob if prob is not None else 0.0,
            int(r["dpd"]),
            float(r["total_outstanding"]),
            int(r["broken_promise_count"]),
            float(r.get("contact_success_rate_3m", 0.0)),
            str(r["model_source"]),
        )
        rows.append({
            "loan_id": r["loan_id"],
            "borrower_id": r["borrower_id"],
            "business_name": r["business_name"],
            "industry_sector": r["industry_sector"],
            "state": r["state"],
            "snapshot_date": r["snapshot_date"],
            "dpd": int(r["dpd"]),
            "dpd_bucket": r["dpd_bucket"],
            "outstanding": float(r["total_outstanding"]),
            "predicted_roll_probability": prob,
            "model_source": str(r["model_source"]),
            "priority": prio,
            "broken_promise_count": int(r["broken_promise_count"]),
            "contact_success_rate_3m": float(r.get("contact_success_rate_3m", 0.0)),
            "recommended_action": RECOMMENDED_ACTION[prio],
            "reason": "; ".join(reasons),
        })
    queue = pd.DataFrame(rows)
    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    queue["_porder"] = queue["priority"].map(order)
    queue = queue.sort_values(["_porder", "dpd", "predicted_roll_probability", "outstanding"],
                              ascending=[True, False, False, False]).drop(columns="_porder")
    return queue.reset_index(drop=True)


def save_queue(queue: pd.DataFrame) -> str:
    path = config.REPORTS_DIR / "collection_queue.csv"
    queue.to_csv(path, index=False)
    return str(path)


if __name__ == "__main__":
    from src.database.schema import connect
    from src.models.train import _load_features
    conn = connect()
    features = _load_features(conn)
    queue = build_collection_queue(conn, features)
    print("queue size:", len(queue))
    print(queue["priority"].value_counts().to_dict())
    print("saved:", save_queue(queue))
    conn.close()
