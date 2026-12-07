# -*- coding: utf-8 -*-
"""
context.py — контекст приложения: поиск и загрузка артефактов
(модели, скейлер, признаки, датасет), выполнение прогноза,
расчёт метрик и важности признаков.

Файлы моделей и данных ищутся сначала рядом с приложением (desktop/),
затем в папке trainmodel/ проекта — так приложение работает из любой папки.
"""

import os

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score, mean_squared_error

from app.theme import (
    AVAILABLE_MODELS, LEGACY_MODEL_FILE, DEFAULT_MODEL,
    NUMERIC_FEATURES, FALLBACK_REGIONS, WORLD_MEAN_FALLBACK,
)

# Пути проекта
APP_PKG_DIR = os.path.dirname(os.path.abspath(__file__))   # desktop/app
ROOT_DIR = os.path.dirname(APP_PKG_DIR)                    # desktop/
PROJECT_DIR = os.path.dirname(ROOT_DIR)                    # Курсовая ЯИИ/
TRAINMODEL_DIR = os.path.join(PROJECT_DIR, "trainmodel")

# Каталоги, в которых ищутся артефакты (модели, данные, PNG-графики)
GRAPHS_DIR = os.path.join(PROJECT_DIR, "graphs")   # отдельная папка для PNG-графиков
ARTIFACT_DIRS = [ROOT_DIR, TRAINMODEL_DIR, GRAPHS_DIR]


def find_artifact(filename):
    """Возвращает полный путь к файлу артефакта или None."""
    for d in ARTIFACT_DIRS:
        path = os.path.join(d, filename)
        if os.path.exists(path):
            return path
    return None


class AppContext:
    """Загружает все доступные модели, скейлер, признаки и датасет."""

    def __init__(self):
        self.models = {}                 # отображаемое имя -> модель
        self.current_model_name = None
        self.scaler = None
        self.features = None
        self.df = None
        self.errors = []
        self.world_mean = WORLD_MEAN_FALLBACK
        self._metrics_cache = {}

        # ---- Загрузка всех доступных моделей ----
        for name, filename in AVAILABLE_MODELS.items():
            path = find_artifact(filename)
            if path is None:
                continue
            try:
                self.models[name] = joblib.load(path)
            except Exception as e:
                self.errors.append(f"Ошибка загрузки {filename}: {e}")

        # ---- Резерв: модель из старой версии trainmodel.py ----
        if not self.models:
            path = find_artifact(LEGACY_MODEL_FILE)
            if path is not None:
                try:
                    self.models["Сохранённая модель"] = joblib.load(path)
                except Exception as e:
                    self.errors.append(f"Ошибка загрузки {LEGACY_MODEL_FILE}: {e}")
            else:
                self.errors.append("Не найдены файлы моделей: запустите trainmodel/trainmodel.py")

        # Модель по умолчанию — лучшая по версии пояснительной записки
        if self.models:
            if DEFAULT_MODEL in self.models:
                self.current_model_name = DEFAULT_MODEL
            else:
                self.current_model_name = next(iter(self.models))

        # ---- Скейлер и список признаков ----
        scaler_path = find_artifact("happiness_scaler.joblib")
        features_path = find_artifact("happiness_features.joblib")
        try:
            if scaler_path:
                self.scaler = joblib.load(scaler_path)
            else:
                self.errors.append("Не найден happiness_scaler.joblib")
            if features_path:
                self.features = joblib.load(features_path)
            else:
                self.errors.append("Не найден happiness_features.joblib")
        except Exception as e:
            self.errors.append(f"Ошибка загрузки скейлера/признаков: {e}")

        # ---- Датасет ----
        data_path = find_artifact("worldhappiness.csv")
        try:
            if data_path:
                self.df = pd.read_csv(data_path)
                if "Happiness_Score" in self.df.columns:
                    self.world_mean = float(self.df["Happiness_Score"].mean())
            else:
                self.errors.append("Не найден worldhappiness.csv (запустите preprocessing/preprocessing.py)")
        except Exception as e:
            self.errors.append(f"Ошибка чтения worldhappiness.csv: {e}")

        if self.features is None:
            self.features = NUMERIC_FEATURES + [f"Region_{r}" for r in FALLBACK_REGIONS]

        self.regions = sorted(f[len("Region_"):] for f in self.features if f.startswith("Region_"))

    # --------------------------------------------------------
    # Свойства
    # --------------------------------------------------------
    @property
    def ready(self):
        return bool(self.models) and self.scaler is not None and self.features is not None

    @property
    def model(self):
        return self.models.get(self.current_model_name)

    @property
    def model_name(self):
        return self.current_model_name or "не загружена"

    @property
    def available_models(self):
        return list(self.models.keys())

    @property
    def saved_metrics(self):
        """Метрики текущей модели на тестовой выборке 2018–2019."""
        if self.current_model_name is None:
            return None
        if self.current_model_name not in self._metrics_cache:
            self._metrics_cache[self.current_model_name] = self._compute_metrics(
                self.current_model_name)
        return self._metrics_cache[self.current_model_name]

    # --------------------------------------------------------
    # Управление моделями
    # --------------------------------------------------------
    def set_model(self, name):
        """Переключает активную модель. Возвращает True при успехе."""
        if name in self.models and name != self.current_model_name:
            self.current_model_name = name
            return True
        return False

    def _compute_metrics(self, name):
        model = self.models.get(name)
        if model is None or self.df is None or self.scaler is None:
            return None
        try:
            test = self.df[self.df["Year"] > 2017]
            X = self.scaler.transform(test[self.features])
            pred = model.predict(X)
            y = test["Happiness_Score"].values
            return {
                "mae": float(mean_absolute_error(y, pred)),
                "r2": float(r2_score(y, pred)),
                "rmse": float(np.sqrt(mean_squared_error(y, pred))),
                "n_test": len(test),
            }
        except Exception as e:
            self.errors.append(f"Не удалось оценить модель {name}: {e}")
            return None

    # --------------------------------------------------------
    # Прогноз и интерпретация
    # --------------------------------------------------------
    def predict(self, values, region):
        row = dict(values)
        for f in self.features:
            if f.startswith("Region_"):
                row[f] = 1.0 if f == f"Region_{region}" else 0.0
        X = pd.DataFrame([row])[self.features]
        Xs = self.scaler.transform(X)
        return float(self.model.predict(Xs)[0])

    def importances(self):
        """Нормированный вклад признаков текущей модели (топ-10)."""
        if self.model is None:
            return None
        if hasattr(self.model, "feature_importances_"):
            imp = np.asarray(self.model.feature_importances_, dtype=float)
        elif hasattr(self.model, "coef_"):
            imp = np.abs(np.asarray(self.model.coef_, dtype=float))
        else:
            return None
        total = imp.sum()
        if total <= 0:
            return None
        imp = imp / total
        return sorted(zip(self.features, imp), key=lambda x: -x[1])[:10]
