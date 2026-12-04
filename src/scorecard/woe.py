"""Weight of Evidence (WoE) and Information Value (IV) binning.

Conventions (credit-scoring standard):
  * "good" = non-event (target 0), "bad" = event (target 1).
  * WoE = ln( dist_good / dist_bad ) within a bin. Higher WoE => safer.
  * IV  = sum( (dist_good - dist_bad) * WoE ).
Zero-event / zero-non-event bins are smoothed with Laplace (+0.5) counts.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src import config


class WoEBinner:
    """Fits bins on training data and transforms any frame to WoE values."""

    def __init__(self, n_bins: int = 5, min_bin_size: float = 0.02,
                 smoothing: float = 0.5):
        self.n_bins = n_bins
        self.min_bin_size = min_bin_size
        self.smoothing = smoothing
        self.bins: dict[str, dict] = {}     # feature -> bin spec
        self.iv_table: pd.DataFrame = None

    # ------------------------------------------------------------------ fit
    def fit(self, df: pd.DataFrame, y: pd.Series, numeric: list[str],
            categorical: list[str]) -> "WoEBinner":
        self.numeric = list(numeric)
        self.categorical = list(categorical)
        records = []

        for feat in numeric:
            x = pd.to_numeric(df[feat], errors="coerce")
            n_unique = x.nunique(dropna=True)
            if n_unique <= 1:
                continue
            edges = self._numeric_edges(x, n_unique)
            if edges is None or len(edges) <= 2:
                continue
            binned = pd.cut(x, bins=edges, duplicates="drop")
            table = self._bin_table(feat, binned, y, is_numeric=True)
            self.bins[feat] = {"type": "numeric", "edges": edges, "table": table}
            records.append(self._iv_record(feat, table))

        for feat in categorical:
            binned = df[feat].astype(str).fillna("MISSING")
            table = self._bin_table(feat, binned, y, is_numeric=False)
            self.bins[feat] = {"type": "categorical", "table": table}
            records.append(self._iv_record(feat, table))

        self.iv_table = pd.DataFrame(records).sort_values("iv", ascending=False)
        return self

    def _numeric_edges(self, x: pd.Series, n_unique: int):
        """Robust bin edges. Low-cardinality features get natural bins on their
        unique values (a binary feature becomes two bins, not one [-inf, inf]
        bin); otherwise quantile bins. Bins smaller than min_bin_size are merged
        into a neighbour so no bin is degenerate."""
        uniq = np.sort(x.dropna().unique())
        if n_unique <= self.n_bins:
            mids = (uniq[:-1] + uniq[1:]) / 2.0
            edges = np.concatenate([[-np.inf], mids, [np.inf]])
        else:
            try:
                edges = pd.qcut(x, q=self.n_bins, duplicates="drop", retbins=True)[1].astype(float)
            except ValueError:
                edges = np.unique(np.quantile(x.dropna(), np.linspace(0, 1, self.n_bins + 1)))
            edges[0] = -np.inf
            edges[-1] = np.inf
        return self._enforce_min_bin_size(x, np.asarray(edges))

    def _enforce_min_bin_size(self, x: pd.Series, edges: np.ndarray) -> np.ndarray:
        """Merge interior bins with fewer than min_bin_size share of rows."""
        edges = list(edges)
        min_count = self.min_bin_size * len(x)
        while len(edges) > 2:
            labels = pd.cut(x, bins=edges)
            counts = labels.value_counts()
            merged = False
            for i in range(1, len(edges) - 1):
                cat = labels.cat.categories[i - 1]
                if int(counts.get(cat, 0)) < min_count:
                    del edges[i]
                    merged = True
                    break
            if not merged:
                break
        return np.asarray(edges)

    def _bin_table(self, feat, binned, y, is_numeric) -> pd.DataFrame:
        frame = pd.DataFrame({"bin": binned, "y": y.astype(int)})
        g = frame.groupby("bin", observed=False)["y"].agg(
            n_bad="sum", n_good=lambda s: (s == 0).sum()
        ).reset_index()
        g["n_bad"] = g["n_bad"].astype(float) + self.smoothing
        g["n_good"] = g["n_good"].astype(float) + self.smoothing
        g["n"] = g["n_bad"] + g["n_good"]
        g["dist_good"] = g["n_good"] / g["n_good"].sum()
        g["dist_bad"] = g["n_bad"] / g["n_bad"].sum()
        g["woe"] = np.log(g["dist_good"] / g["dist_bad"])
        g["iv"] = (g["dist_good"] - g["dist_bad"]) * g["woe"]
        return g

    @staticmethod
    def _iv_record(feat, table: pd.DataFrame) -> dict:
        return {
            "feature": feat,
            "iv": float(table["iv"].sum()),
            "n_bins": int(len(table)),
            "woe_min": float(table["woe"].min()),
            "woe_max": float(table["woe"].max()),
        }

    # -------------------------------------------------------------- transform
    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        out = df.copy()
        for feat, spec in self.bins.items():
            table = spec["table"]
            if spec["type"] == "numeric":
                binned = pd.cut(pd.to_numeric(out[feat], errors="coerce"),
                                bins=spec["edges"], duplicates="drop")
            else:
                binned = out[feat].astype(str).fillna("MISSING")
            woe_map = dict(zip(table["bin"].astype(str), table["woe"]))
            out[f"WOE_{feat}"] = binned.astype(str).map(woe_map).fillna(0.0)
        return out

    @property
    def woe_columns(self) -> list[str]:
        return [f"WOE_{f}" for f in self.bins]


def save_iv_table(binner: WoEBinner, path=None) -> str:
    """Persist the IV ranking table to reports/woe_iv_analysis.csv."""
    path = path or (config.REPORTS_DIR / "woe_iv_analysis.csv")
    binner.iv_table.to_csv(path, index=False)
    return str(path)
