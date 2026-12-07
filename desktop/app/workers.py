# -*- coding: utf-8 -*-
"""
workers.py — фоновый поток обучения и сравнения 5 моделей
(чтобы интерфейс не «зависал» во время расчётов).
"""

import numpy as np
from PySide6.QtCore import QThread, Signal
from sklearn.linear_model import LinearRegression, Ridge, Lasso, ElasticNet
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score, mean_squared_error


class CompareWorker(QThread):
    done = Signal(list)
    fail = Signal(str)

    def __init__(self, X_train, y_train, X_test, y_test, parent=None):
        super().__init__(parent)
        self.X_train, self.y_train = X_train, y_train
        self.X_test, self.y_test = X_test, y_test

    def run(self):
        try:
            models = {
                "Linear Regression": LinearRegression(),
                "Ridge Regression": Ridge(alpha=1.0),
                "Lasso Regression": Lasso(alpha=0.05),
                "ElasticNet": ElasticNet(alpha=0.05, l1_ratio=0.5, random_state=42),
                "Random Forest": RandomForestRegressor(n_estimators=100, max_depth=5, random_state=42),
            }
            rows = []
            for name, model in models.items():
                model.fit(self.X_train, self.y_train)
                pred = model.predict(self.X_test)
                rows.append({
                    "name": name,
                    "mae": float(mean_absolute_error(self.y_test, pred)),
                    "r2": float(r2_score(self.y_test, pred)),
                    "rmse": float(np.sqrt(mean_squared_error(self.y_test, pred))),
                })
            self.done.emit(rows)
        except Exception as e:
            self.fail.emit(str(e))
