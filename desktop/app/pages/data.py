# -*- coding: utf-8 -*-
"""
pages/data.py — вкладка «Данные»: таблица датасета с фильтрами,
сортировкой и загрузкой строки в форму прогноза.
"""

import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QComboBox, QLineEdit,
    QTableView, QAbstractItemView, QFrame, QHeaderView,
)

from app.theme import P, NUMERIC_FEATURES, FEATURE_RU, qcol, category_of
from app.widgets import make_card, make_button
from app.icons import make_icon
from app.tablemodel import PandasModel, DataProxy


class DataPage(QWidget):
    def __init__(self, ctx, load_cb, status_cb, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.load_cb = load_cb
        self.status = status_cb

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(12)

        if ctx.df is None:
            card, cl = make_card("Данные не найдены")
            cl.addWidget(QLabel("Файл worldhappiness.csv отсутствует. Запустите preprocessing/preprocessing.py."))
            lay.addWidget(card)
            lay.addStretch(1)
            return

        df = ctx.df
        region_cols = [c for c in df.columns if c.startswith("Region_")]

        def region_of(row):
            for c in region_cols:
                if bool(row[c]):
                    return c[len("Region_"):]
            return "—"

        disp = pd.DataFrame({
            "Year": df["Year"].astype(int),
            "Region": [region_of(r) for _, r in df.iterrows()],
            "Happiness_Score": df["Happiness_Score"].astype(float),
        })
        for f in NUMERIC_FEATURES:
            disp[f] = df[f].astype(float)
        self.disp = disp

        headers = ["Год", "Регион", "Индекс счастья"] + [FEATURE_RU[f] for f in NUMERIC_FEATURES]
        self.model = PandasModel(disp, headers)
        self.proxy = DataProxy()
        self.proxy.setSourceModel(self.model)

        # Панель фильтров
        card, cl = make_card("Набор данных World Happiness Report",
                             f"{len(df)} записей · {df['Year'].nunique()} лет · "
                             f"{len(NUMERIC_FEATURES)} числовых факторов + регион (One-Hot Encoding)")
        lay.addWidget(card)
        tools = QHBoxLayout()
        tools.setSpacing(10)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по региону или году…")
        self.search.addAction(make_icon("search", P["muted"]), QLineEdit.LeadingPosition)
        self.search.setFixedWidth(260)
        tools.addWidget(self.search)
        self.year_combo = QComboBox()
        self.year_combo.addItem("Все годы")
        for y in sorted(df["Year"].unique()):
            self.year_combo.addItem(str(int(y)))
        tools.addWidget(self.year_combo)
        self.region_combo = QComboBox()
        self.region_combo.addItem("Все регионы")
        self.region_combo.addItem("—")
        for r in ctx.regions:
            self.region_combo.addItem(r)
        tools.addWidget(self.region_combo)
        tools.addWidget(make_button("Сбросить фильтры", "ghost", "refresh", self.reset_filters))
        tools.addStretch(1)
        self.count_label = QLabel("")
        self.count_label.setProperty("class", "muted")
        tools.addWidget(self.count_label)
        cl.addLayout(tools)

        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(32)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.Interactive)
        hh.setStretchLastSection(True)
        hh.setSortIndicatorShown(True)
        self.table.setColumnWidth(0, 64)
        self.table.setColumnWidth(1, 230)
        self.table.setColumnWidth(2, 130)
        for c in range(3, 9):
            self.table.setColumnWidth(c, 150)
        self.table.doubleClicked.connect(self._on_double_click)
        lay.addWidget(self.table, 1)

        hint = QLabel("Двойной клик по строке — загрузить значения факторов в форму прогноза. "
                      "Клик по заголовку столбца — сортировка.")
        hint.setProperty("class", "hint")
        lay.addWidget(hint)

        self.search.textChanged.connect(self._apply_filters)
        self.year_combo.currentIndexChanged.connect(self._apply_filters)
        self.region_combo.currentIndexChanged.connect(self._apply_filters)

        self.table.sortByColumn(2, Qt.DescendingOrder)
        self._apply_filters()

    def _apply_filters(self):
        self.proxy.search = self.search.text().strip()
        yt = self.year_combo.currentText()
        self.proxy.year = None if yt == "Все годы" else int(yt)
        rt = self.region_combo.currentText()
        self.proxy.region = None if rt == "Все регионы" else rt
        self.proxy.invalidate()
        self.count_label.setText(f"Показано: {self.proxy.rowCount()} из {self.model.rowCount()}")

    def reset_filters(self):
        self.search.blockSignals(True)
        self.year_combo.blockSignals(True)
        self.region_combo.blockSignals(True)
        self.search.clear()
        self.year_combo.setCurrentIndex(0)
        self.region_combo.setCurrentIndex(0)
        self.search.blockSignals(False)
        self.year_combo.blockSignals(False)
        self.region_combo.blockSignals(False)
        self._apply_filters()
        self.status("Фильтры данных сброшены")

    def _on_double_click(self, index):
        src = self.proxy.mapToSource(index)
        row = self.model.row_values(src.row())
        vals = {f: float(row[f]) for f in NUMERIC_FEATURES}
        region = None if row["Region"] == "—" else str(row["Region"])
        self.load_cb(vals, region)
        self.status(f"Значения за {int(row['Year'])} год загружены в форму прогноза")
