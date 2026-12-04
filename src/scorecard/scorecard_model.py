"""Logistic-regression behavioural scorecard on WoE-transformed predictors."""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from src import config


class ScorecardModel:
    """WoE + logistic regression with an interpretable scorecard output.

    Probability output and scorecard points are produced separately.

    Scorecard scaling (documented conventions):
      base_score = 600, base_odds = 20:1 (good:bad), PDO = 20.
      score = A - B * logit, where B = PDO / ln(2), A = base_score - B * ln(base_odds).
    """

    def __init__(self, base_score: float = 600.0, base_odds: float = 20.0,
                 pdo: float = 20.0, C: float = 1.0):
        self.base_score = base_score
        self.base_odds = base_odds
        self.pdo = pdo
        self.C = C
        self.model = LogisticRegression(C=C, solver="lbfgs", max_iter=2000)

    def fit(self, X_woe: pd.DataFrame, y: pd.Series) -> "ScorecardModel":
        self.features = list(X_woe.columns)
        self.model.fit(X_woe, y)
        self._build_coefficient_report()
        self._compute_scaling()
        return self

    def _build_coefficient_report(self) -> None:
        coefs = self.model.coef_[0]
        self.coefficient_report = pd.DataFrame({
            "feature": self.features,
            "coefficient": coefs,
            "odds_ratio": np.exp(coefs),
        }).sort_values("coefficient", ascending=False).reset_index(drop=True)

    def _compute_scaling(self) -> None:
        self.B = self.pdo / np.log(2)
        self.A = self.base_score - self.B * np.log(self.base_odds)

    def predict_proba(self, X_woe: pd.DataFrame) -> np.ndarray:
        return self.model.predict_proba(X_woe)[:, 1]

    def score_points(self, X_woe: pd.DataFrame) -> np.ndarray:
        """Scorecard points (higher = safer)."""
        logit = self.model.decision_function(X_woe)
        return self.A - self.B * logit

    @property
    def intercept(self) -> float:
        return float(self.model.intercept_[0])
