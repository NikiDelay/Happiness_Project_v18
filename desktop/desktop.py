# -*- coding: utf-8 -*-
"""
desktop.py — Happiness Predictor (PySide6 Desktop)
Курсовая работа, вариант 18: прогнозирование рейтинга счастья
(World Happiness Report 2015–2019).

Этот файл — только точка входа. Весь код приложения разнесён
по модулям пакета app/ (рядом с этим файлом):

    desktop/
    ├── desktop.py          ← запуск: python desktop/desktop.py
    └── app/
        ├── theme.py        ← палитра, константы, таблица стилей QSS
        ├── icons.py        ← векторные иконки, кастомные стрелки
        ├── widgets.py      ← спидометр, «аврора», карточки, кнопки
        ├── context.py      ← загрузка моделей/данных, прогноз, метрики
        ├── tablemodel.py   ← модель данных таблицы + фильтры
        ├── workers.py      ← фоновое обучение моделей (QThread)
        ├── window.py       ← главное окно и диалог «О программе»
        └── pages/
            ├── predict.py   ← вкладка «Прогноз» (+ экспорт/импорт)
            ├── data.py      ← вкладка «Данные»
            ├── models.py    ← вкладка «Модели»
            ├── analytics.py ← вкладка «Аналитика»
            └── help.py      ← вкладка «Справка»

Установка:  pip install PySide6 pandas scikit-learn joblib numpy
Запуск:     python desktop/desktop.py
"""

import os
import sys

# Пакет app/ лежит рядом с этим файлом — добавляем его каталог в path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.window import main  # noqa: E402

if __name__ == "__main__":
    main()
