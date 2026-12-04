"""Target construction and chronological split.

Primary problem:  given an account currently in B1, will it roll to B2 or worse
(DPD >= 31) within the next 30 days / next monthly snapshot?
    target = 1 if next snapshot dpd_bucket in {B2, B3, B4}, else 0.

Secondary problem: given an account in B0, will it roll to B1+ within 30 days?

Observations without a complete 30-day future window (the final snapshot month)
are excluded from supervised training/evaluation. Splits are chronological.
"""
from __future__ import annotations

import pandas as pd

from src import config


def add_targets(df: pd.DataFrame) -> pd.DataFrame:
    """Add next_bucket, primary_target and secondary_target."""
    df = df.sort_values(["loan_id", "snapshot_date"]).reset_index(drop=True)
    df["next_bucket"] = df.groupby("loan_id")["dpd_bucket"].shift(-1)

    # Primary: B1 cohort only.
    df["primary_target"] = pd.NA
    b1 = df["dpd_bucket"] == "B1"
    df.loc[b1 & df["next_bucket"].notna(), "primary_target"] = (
        df.loc[b1 & df["next_bucket"].notna(), "next_bucket"].isin(["B2", "B3", "B4"]).astype(int)
    )

    # Secondary: B0 cohort only.
    df["secondary_target"] = pd.NA
    b0 = df["dpd_bucket"] == "B0"
    df.loc[b0 & df["next_bucket"].notna(), "secondary_target"] = (
        df.loc[b0 & df["next_bucket"].notna(), "next_bucket"].ne("B0").astype(int)
    )
    return df


def assign_split(df: pd.DataFrame) -> pd.DataFrame:
    """Chronological train / validation / test split by snapshot month."""
    df = df.copy()
    df["split"] = "excluded"
    df.loc[df["snapshot_date"] <= pd.Timestamp(config.SPLIT_TRAIN_END), "split"] = "train"
    df.loc[(df["snapshot_date"] > pd.Timestamp(config.SPLIT_TRAIN_END))
           & (df["snapshot_date"] <= pd.Timestamp(config.SPLIT_VAL_END)), "split"] = "validation"
    df.loc[(df["snapshot_date"] > pd.Timestamp(config.SPLIT_VAL_END))
           & (df["snapshot_date"] <= pd.Timestamp(config.SPLIT_TEST_END)), "split"] = "test"
    return df


def primary_cohort(df: pd.DataFrame) -> pd.DataFrame:
    """Rows eligible for the primary (B1 -> B2+) model, with a valid outcome."""
    m = df["primary_target"].notna()
    return df[m].reset_index(drop=True)


def secondary_cohort(df: pd.DataFrame) -> pd.DataFrame:
    """Rows eligible for the secondary (B0 -> B1+) model, with a valid outcome."""
    m = df["secondary_target"].notna()
    return df[m].reset_index(drop=True)


if __name__ == "__main__":
    from src.database.schema import connect
    from src.feature_engineering.build_features import build_features
    conn = connect()
    df = add_targets(build_features(conn))
    df = assign_split(df)
    p = primary_cohort(df)
    s = secondary_cohort(df)
    print("primary cohort:", len(p), "| positive rate:",
          round(p["primary_target"].mean(), 4))
    print("secondary cohort:", len(s), "| positive rate:",
          round(s["secondary_target"].mean(), 4))
    print("split sizes (primary):", p["split"].value_counts().to_dict())
    conn.close()
