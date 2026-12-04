"""Categorical feature encoding shared across training and inference."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.preprocessing import OneHotEncoder

from src.feature_engineering.build_features import CATEGORICAL_FEATURES, NUMERIC_FEATURES


class FeatureEncoder:
    """One-hot encode categoricals (fit on train only) for tree models."""

    def __init__(self):
        self.ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False)

    def fit(self, df: pd.DataFrame):
        self.ohe.fit(df[CATEGORICAL_FEATURES])
        return self

    def transform(self, df: pd.DataFrame) -> np.ndarray:
        num = df[NUMERIC_FEATURES].astype(float).to_numpy()
        cat = self.ohe.transform(df[CATEGORICAL_FEATURES])
        return np.hstack([num, cat])

    def feature_names(self) -> list[str]:
        ohe_names = list(self.ohe.get_feature_names_out(self.ohe.feature_names_in_))
        return NUMERIC_FEATURES + ohe_names
