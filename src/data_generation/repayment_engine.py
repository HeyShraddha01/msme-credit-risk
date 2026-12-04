"""Repayment & delinquency simulation engine.

Delinquency (DPD) is NOT assigned directly. It *emerges* from a per-month
payment-decision process driven by a borrower-level latent risk, a
trajectory type (good / transient stress / progressive deterioration),
sector-state economic stress, and idiosyncratic noise.

Payments are allocated FIFO to outstanding instalments. Each instalment records
its *allocations* (payment_date, amount) so that DPD and outstanding balances
can be reconstructed POINT-IN-TIME at any snapshot date — not just at the end
of the simulation. This is essential: a borrower who misses July and catches up
in August must still show DPD > 0 at the July snapshot.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config
from src.data_generation.loans import parse_month


# ---------------------------------------------------------------------------
# Latent risk & trajectory
# ---------------------------------------------------------------------------
def _trajectory_type(rng: np.random.Generator) -> str:
    return rng.choice(["good", "transient", "deteriorating"],
                      p=[0.55, 0.30, 0.15])


def _latent_risk(loan, borrower, rng: np.random.Generator) -> float:
    """Borrower-level latent risk in [0,1] built from observables + noise."""
    sector_w = config.SECTOR_RISK_WEIGHTS.get(borrower["industry_sector"], 0.12)
    cat_w = {"Micro": 0.04, "Small": 0.02, "Medium": -0.02}[borrower["enterprise_category"]]
    vintage_w = np.clip((10 - borrower["business_vintage_years"]) * 0.004, 0.0, 0.04)
    secured_w = -0.03 if loan["secured_status"] == "Secured" else 0.03
    rate_w = (loan["interest_rate"] - 12.0) * 0.006
    # EMI burden proxy: emi vs a rough turnover proxy derived from sanctioned size.
    burden = np.clip(loan["emi_amount"] / max(loan["sanctioned_amount"] * 0.02, 1.0),
                     0.0, 1.5)
    burden_w = burden * 0.05
    z = 0.18 + sector_w * 0.55 + cat_w + vintage_w + secured_w + rate_w + burden_w
    z += rng.normal(0, 0.09)
    return float(np.clip(z, 0.0, 1.0))


def _stress_params(typ: str, z: float, rng: np.random.Generator) -> dict:
    """Return stress-process parameters for a trajectory type.

    Transient borrowers experience short, self-limiting shocks (a missed payment
    that cures within a month or two); deteriorating borrowers have persistent
    positive drift with occasional recovery months.
    """
    if typ == "good":
        base = float(np.clip(z * 0.30 + rng.uniform(0.005, 0.03), 0.005, 0.10))
        return dict(base=base, phi=0.40, sigma=0.015, drift=0.0,
                    p_shock=0.002, shock_lo=0.30, shock_hi=0.50, recovery=0.0)
    if typ == "transient":
        base = float(np.clip(z * 0.45 + rng.uniform(0.04, 0.10), 0.04, 0.18))
        return dict(base=base, phi=0.55, sigma=0.05, drift=0.0,
                    p_shock=0.060, shock_lo=0.40, shock_hi=0.75, recovery=0.0)
    # deteriorating
    base = float(np.clip(z * 0.55 + rng.uniform(0.12, 0.22), 0.12, 0.30))
    return dict(base=base, phi=0.60, sigma=0.04, drift=rng.uniform(0.004, 0.009),
                p_shock=0.020, shock_lo=0.30, shock_hi=0.60, recovery=0.045)


# ---------------------------------------------------------------------------
# Core per-loan simulation
# ---------------------------------------------------------------------------
def simulate_loan(loan, borrower, econ_lookup, rng: np.random.Generator) -> dict:
    """Simulate one loan's repayment history up to the last snapshot date."""
    schedule = loan["_schedule"]
    last_snapshot = parse_month(config.LAST_SNAPSHOT_MONTH)

    typ = _trajectory_type(rng)
    z = _latent_risk(loan, borrower, rng)
    p = _stress_params(typ, z, rng)
    base, phi, sigma, drift = p["base"], p["phi"], p["sigma"], p["drift"]
    p_shock, shock_lo, shock_hi = p["p_shock"], p["shock_lo"], p["shock_hi"]
    recovery = p["recovery"]

    econ_sensitivity = rng.uniform(0.15, 0.40)
    state, sector = borrower["state"], borrower["industry_sector"]

    ledger = []          # one record per instalment (allocations + totals)
    cash_by_month = {}   # (year, month) -> cash received that calendar month
    ar = 0.0

    for k, inst in enumerate(schedule):
        if inst["due_date"] > last_snapshot:
            break

        econ_stress = econ_lookup.get(
            (state, sector, f"{inst['due_date'].year}-{inst['due_date'].month:02d}"),
            0.0,
        )
        econ_term = np.clip((econ_stress - 100.0) / 100.0 * econ_sensitivity,
                            -0.15, 0.25)
        seasonal = 0.02 * np.sin(2 * np.pi * (inst["due_date"].month - 3) / 12.0)

        ar = phi * ar + rng.normal(0, sigma)
        shock = rng.uniform(shock_lo, shock_hi) if rng.random() < p_shock else 0.0
        if recovery > 0 and rng.random() < recovery:
            ar = 0.0
            stress = base * 0.5
        else:
            stress = base + drift * k + ar + shock + econ_term + seasonal
        stress = float(np.clip(stress, 0.0, 1.0))

        # ---- payment decision -------------------------------------------------
        outstanding = sum(max(0.0, i["emi"] - i["paid_total"]) for i in ledger)
        current_due = inst["emi"]
        total_due = outstanding + current_due

        dstress = float(np.clip(stress + rng.normal(0, 0.06), 0.0, 1.0))

        if dstress < 0.25:
            amount = round(total_due, 2)          # clears arrears + current
            delay = int(rng.integers(0, 4))
            mode = "full"
        elif dstress < 0.45:
            amount = round(current_due, 2)        # current only, arrears roll
            delay = int(rng.integers(3, 20))
            mode = "current"
        elif dstress < 0.70:
            amount = round(current_due * rng.uniform(0.40, 0.85), 2)
            delay = int(rng.integers(15, 45))
            mode = "partial"
        else:
            if rng.random() < 0.25:
                amount = round(current_due * rng.uniform(0.10, 0.35), 2)
                delay = int(rng.integers(30, 90))
                mode = "partial"
            else:
                amount = 0.0
                delay = 0
                mode = "miss"

        bounced = False
        if amount > 0:
            bounce_prob = float(np.clip(0.12 * stress + (0.05 if delay > 20 else 0.0),
                                        0.0, 0.18))
            if rng.random() < bounce_prob:
                bounced = True

        payment_date = inst["due_date"] + pd.DateOffset(days=delay)
        cash = 0.0 if bounced else amount

        cur_allocations = []
        if cash > 0:
            pm = (payment_date.year, payment_date.month)
            cash_by_month[pm] = cash_by_month.get(pm, 0.0) + cash
            remaining = cash
            # FIFO: oldest unpaid instalments first.
            for i in ledger:
                if remaining <= 0:
                    break
                need = round(i["emi"] - i["paid_total"], 2)
                if need <= 0:
                    continue
                pay = min(need, remaining)
                i["allocations"].append((payment_date, pay))
                i["paid_total"] = round(i["paid_total"] + pay, 2)
                remaining = round(remaining - pay, 2)
            cur_pay = round(min(inst["emi"], remaining), 2)
            if cur_pay > 0:
                cur_allocations.append((payment_date, cur_pay))
        else:
            cur_pay = 0.0

        ledger.append({
            "instalment_no": inst["instalment_no"],
            "due_date": inst["due_date"],
            "emi": inst["emi"],
            "interest": inst["interest"],
            "principal": inst["principal"],
            "allocations": cur_allocations,
            "paid_total": round(cur_pay, 2),
            "bounced": bounced,
            "bounce_date": payment_date if bounced else None,
            "_stress": stress,
            "_mode": mode,
        })

    return {
        "loan_id": loan["loan_id"],
        "ledger": ledger,
        "cash_by_month": cash_by_month,
        "latent_risk": z,
        "trajectory": typ,
    }


def _paid_as_of(inst: dict, snap: pd.Timestamp) -> float:
    return sum(a for d, a in inst["allocations"] if d <= snap)


def _last_pay_date_as_of(inst: dict, snap: pd.Timestamp):
    dates = [d for d, _ in inst["allocations"] if d <= snap]
    return max(dates) if dates else None


# ---------------------------------------------------------------------------
# Ledger -> payment history & snapshots
# ---------------------------------------------------------------------------
def build_payment_history(loans: pd.DataFrame, results: dict) -> pd.DataFrame:
    """One payment_history row per simulated instalment."""
    rows = []
    for i, loan in loans.iterrows():
        lid = loan["loan_id"]
        ledger = results[lid]["ledger"]
        for inst in ledger:
            paid = inst["paid_total"]
            due = inst["emi"]
            if inst["bounced"]:
                status = "Bounced"
            elif paid >= due - 0.005:
                status = "Paid"
            elif paid > 0:
                status = "Partial"
            else:
                status = "Missed"
            pdate = None
            if inst["allocations"]:
                pdate = max(d for d, _ in inst["allocations"])
            delay = None
            if pdate is not None and paid > 0:
                delay = (pdate - inst["due_date"]).days
            rows.append({
                "payment_id": f"P{i + 1:06d}-{inst['instalment_no']:02d}",
                "loan_id": lid,
                "due_date": inst["due_date"].date(),
                "payment_date": pdate.date() if pdate is not None else None,
                "due_amount": round(due, 2),
                "amount_paid": round(paid, 2),
                "payment_status": status,
                "payment_delay_days": delay,
                "bounce_indicator": int(inst["bounced"]),
                "partial_payment_indicator": int(0 < paid < due - 0.005),
            })
    return pd.DataFrame(rows)


def _dpd_bucket(dpd: int) -> str:
    if dpd == 0:
        return "B0"
    if dpd <= 30:
        return "B1"
    if dpd <= 60:
        return "B2"
    if dpd <= 90:
        return "B3"
    return "B4"


def build_monthly_snapshots(loans: pd.DataFrame, results: dict) -> pd.DataFrame:
    """Build 18 monthly snapshot rows per loan, computed point-in-time."""
    first = parse_month(config.FIRST_SNAPSHOT_MONTH)
    snapshot_dates = [first + pd.DateOffset(months=k)
                      for k in range(config.N_SNAPSHOT_MONTHS)]

    rows = []
    for i, loan in loans.iterrows():
        lid = loan["loan_id"]
        ledger = results[lid]["ledger"]
        cash = results[lid]["cash_by_month"]
        disbursed = loan["disbursed_amount"]
        sanctioned = loan["sanctioned_amount"]
        emi = loan["emi_amount"]

        for snap in snapshot_dates:
            paid_principal = 0.0
            interest_out = 0.0
            dpd = 0
            earliest_unpaid = None
            m3 = m6 = 0
            consec = 0
            last_pay = None
            cut1 = snap - pd.DateOffset(months=1)
            cut2 = snap - pd.DateOffset(months=2)
            cut3 = snap - pd.DateOffset(months=3)
            cut6 = snap - pd.DateOffset(months=6)
            # payment-feature accumulators over the trailing 3-month window
            n3 = 0
            n_partial3 = 0.0
            n_bounce3 = 0.0
            delay3 = []   # delays (days) of instalments paid as of snap
            delay1 = []
            delay2 = []

            for inst in ledger:
                if inst["due_date"] > snap:
                    break
                paid = _paid_as_of(inst, snap)
                paid_int = min(inst["interest"], paid)
                paid_princ = max(0.0, paid - inst["interest"])
                paid_principal += paid_princ
                unpaid = paid < inst["emi"] - 0.005
                if unpaid:
                    interest_out += max(0.0, inst["interest"] - paid_int)
                    if earliest_unpaid is None:
                        earliest_unpaid = inst["due_date"]
                    if inst["due_date"] > cut3:
                        m3 += 1
                    if inst["due_date"] > cut6:
                        m6 += 1
                    consec += 1
                else:
                    consec = 0

                lpd = _last_pay_date_as_of(inst, snap)
                if lpd is not None:
                    last_pay = lpd
                delay = (lpd - inst["due_date"]).days if (lpd is not None and paid > 0) else None

                if inst["due_date"] > cut3:
                    n3 += 1
                    if 0 < paid < inst["emi"] - 0.005:
                        n_partial3 += 1
                    # a bounce only counts if the failed attempt happened on or
                    # before the snapshot (point-in-time: no future attempts).
                    if inst["bounce_date"] is not None and inst["bounce_date"] <= snap:
                        n_bounce3 += 1
                    if delay is not None:
                        delay3.append(delay)
                if inst["due_date"] > cut1:
                    if delay is not None:
                        delay1.append(delay)
                elif inst["due_date"] > cut2:
                    if delay is not None:
                        delay2.append(delay)

            if earliest_unpaid is not None:
                dpd = max(0, int((snap - earliest_unpaid).days))

            principal_out = round(disbursed - paid_principal, 2)
            total_out = round(principal_out + interest_out, 2)

            ym = (snap.year, snap.month)
            paid_month = cash.get(ym, 0.0)
            ptr = round(min(paid_month / emi, 2.0), 4) if emi > 0 else 0.0

            dslp = (snap - last_pay).days if last_pay is not None else 9999
            partial_freq = round(n_partial3 / n3, 4) if n3 else 0.0
            bounce_freq = round(n_bounce3 / n3, 4) if n3 else 0.0
            delay_mean = round(float(np.mean(delay3)), 2) if delay3 else 0.0
            m_cur = float(np.mean(delay1)) if delay1 else 0.0
            m_prev = float(np.mean(delay2)) if delay2 else 0.0
            delay_trend = round(m_cur - m_prev, 2)

            if dpd == 0:
                status = "Current"
            elif dpd >= config.GNPA_DPD_THRESHOLD:
                status = "NPA"
            else:
                status = "Overdue"

            rows.append({
                "loan_id": lid,
                "borrower_id": loan["borrower_id"],
                "snapshot_date": snap.date(),
                "principal_outstanding": principal_out,
                "interest_outstanding": round(interest_out, 2),
                "total_outstanding": total_out,
                "emi_due": round(emi, 2),
                "dpd": dpd,
                "dpd_bucket": _dpd_bucket(dpd),
                "account_status": status,
                "utilization_ratio": round(principal_out / sanctioned, 6),
                "payment_to_due_ratio": ptr,
                "missed_emi_count_3m": m3,
                "missed_emi_count_6m": m6,
                # point-in-time payment-behaviour features
                "days_since_last_payment": int(dslp),
                "payment_delay_mean_3m": delay_mean,
                "payment_delay_trend": delay_trend,
                "partial_payment_frequency_3m": partial_freq,
                "bounce_frequency_3m": bounce_freq,
                "consecutive_missed_payments": int(consec),
            })

    return pd.DataFrame(rows)
