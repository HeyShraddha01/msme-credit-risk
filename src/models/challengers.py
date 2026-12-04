"""Challenger model wrappers (Random Forest, XGBoost)."""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier

from src import config


def train_random_forest(X_train, y_train, seed: int = config.SEED):
    model = RandomForestClassifier(
        n_estimators=300, max_depth=8, min_samples_leaf=50,
        random_state=seed, n_jobs=-1,
    )
    model.fit(X_train, y_train)
    return model


def train_xgboost(X_train, y_train, X_val=None, y_val=None, seed: int = config.SEED):
    model = XGBClassifier(
        n_estimators=400, max_depth=4, learning_rate=0.05,
        subsample=0.9, colsample_bytree=0.9, min_child_weight=10,
        reg_lambda=1.0, objective="binary:logistic", eval_metric="auc",
        random_state=seed, n_jobs=-1, tree_method="hist",
    )
    if X_val is not None and y_val is not None:
        model.fit(
            X_train, y_train,
            eval_set=[(X_val, y_val)],
            verbose=False,
        )
    else:
        model.fit(X_train, y_train)
    return model
