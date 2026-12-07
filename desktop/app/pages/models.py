# -*- coding: utf-8 -*-
"""
pages/models.py — вкладка «Модели»: метрики активной модели,
фоновое сравнение 5 алгоритмов и важность признаков.
"""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QScrollArea, QFrame,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QProgressBar, QMessageBox,
)

from app.theme import P, FEATURE_RU, MODEL_COLORS, gauge_color, qcol
from app.widgets import make_card, make_button, metric_card, BarChartWidget
from app.workers import CompareWorker


class ModelsPage(QWidget):
    def __init__(self, ctx, status_cb, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.status = status_cb
        self._worker = None
        self._auto_started = False

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        wrap = QWidget()
        scroll.setWidget(wrap)
        lay = QVBoxLayout(wrap)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(12)

        # ---- Карточки метрик текущей модели (обновляются при переключении) ----
        cards = QHBoxLayout()
        cards.setSpacing(12)
        f1, self.mae_val = metric_card("MAE · текущая модель", "—", P["amber"],
                                       "средняя абсолютная ошибка, баллы")
        f2, self.r2_val = metric_card("R² · текущая модель", "—", P["teal"],
                                      "доля объяснённой дисперсии")
        f3, self.rmse_val = metric_card("RMSE · текущая модель", "—", P["blue"],
                                        "корень из средней квадратичной ошибки")
        f4, self.model_val = metric_card("Модель", "—", P["violet"],
                                         "тест: 2018–2019 · переключение на вкладке «Прогноз»")
        for c in (f1, f2, f3, f4):
            cards.addWidget(c)
        lay.addLayout(cards)
        self.refresh_metrics()

        # ---- Сравнение моделей ----
        cmp_card, cl = make_card("Сравнение регрессионных моделей",
                                 "Хронологическое разделение: обучение на 2015–2017 гг., тест на 2018–2019 гг. "
                                 "Параметры алгоритмов совпадают с trainmodel.py.")
        lay.addWidget(cmp_card)
        row = QHBoxLayout()
        self.compare_btn = make_button("  Обучить и сравнить 5 моделей", "primary", "bars",
                                       self.start_compare)
        self.compare_btn.setEnabled(ctx.df is not None)
        row.addWidget(self.compare_btn)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(5)
        self.progress.setVisible(False)
        row.addWidget(self.progress, 1)
        cl.addLayout(row)

        self.cmp_table = QTableWidget(0, 4)
        self.cmp_table.setHorizontalHeaderLabels(["Модель", "MAE ↓", "R² ↑", "RMSE ↓"])
        self.cmp_table.verticalHeader().setVisible(False)
        self.cmp_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.cmp_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.cmp_table.setShowGrid(False)
        ch = self.cmp_table.horizontalHeader()
        ch.setSectionResizeMode(0, QHeaderView.Stretch)
        for c in (1, 2, 3):
            ch.setSectionResizeMode(c, QHeaderView.ResizeToContents)
        self.cmp_table.setVisible(False)
        cl.addWidget(self.cmp_table)

        charts = QHBoxLayout()
        charts.setSpacing(16)
        self.mae_chart_box, mcl = make_card("MAE по моделям", "меньше — лучше")
        self.r2_chart_box, rcl = make_card("R² по моделям", "ближе к 1 — лучше")
        self.mae_chart = BarChartWidget()
        self.r2_chart = BarChartWidget()
        mcl.addWidget(self.mae_chart)
        rcl.addWidget(self.r2_chart)
        self.mae_chart_box.setVisible(False)
        self.r2_chart_box.setVisible(False)
        charts.addWidget(self.mae_chart_box)
        charts.addWidget(self.r2_chart_box)
        cl.addLayout(charts)
        self.cmp_note = QLabel("")
        self.cmp_note.setProperty("class", "hint")
        cl.addWidget(self.cmp_note)

        # ---- Важность признаков (перестраивается при смене модели) ----
        imp_card, il = make_card("Важность признаков · текущая модель",
                                 "Нормированный вклад факторов (feature_importances_ для деревьев, "
                                 "|coef_| для линейных моделей).")
        lay.addWidget(imp_card)
        self.imp_container = QWidget()
        imp_lay = QVBoxLayout(self.imp_container)
        imp_lay.setContentsMargins(0, 0, 0, 0)
        imp_lay.setSpacing(6)
        il.addWidget(self.imp_container)
        self.refresh_importance()

        # ---- Пайплайн ----
        pipe, pl = make_card("Пайплайн проекта")
        lay.addWidget(pipe)
        for line in [
            "preprocessing/preprocessing.py  →  worldhappiness.csv",
            "preprocessing/eda.py  →  graphs/correlation_heatmap.png, graphs/scatter_plots.png",
            "trainmodel/trainmodel.py  →  5 моделей, скейлер, метрики, графики в graphs/",
            "desktop/desktop.py  →  десктопное приложение (пакет desktop/app)",
        ]:
            lb = QLabel(line)
            lb.setProperty("class", "mono")
            pl.addWidget(lb)
        lay.addStretch(1)

    # --------------------------------------------------------
    # Обновление при переключении модели
    # --------------------------------------------------------
    def refresh_metrics(self):
        m = self.ctx.saved_metrics
        self.mae_val.setText(f"{m['mae']:.4f}" if m else "—")
        self.r2_val.setText(f"{m['r2']:.4f}" if m else "—")
        self.rmse_val.setText(f"{m['rmse']:.4f}" if m else "—")
        self.model_val.setText(self.ctx.model_name)

    def refresh_importance(self):
        lay = self.imp_container.layout()
        while lay.count():
            item = lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        pairs = self.ctx.importances()
        if pairs:
            chart = BarChartWidget()
            rows = []
            n = len(pairs)
            for i, (feat, val) in enumerate(pairs):
                label = FEATURE_RU.get(feat, feat.replace("Region_", "Регион: "))
                color = gauge_color(1.0 - i / max(1, n - 1)).name()
                rows.append((label, val, color, i == 0))
            chart.set_rows(rows, fmt="{:.1%}")
            lay.addWidget(chart)
        else:
            lbl = QLabel("Модель не загружена — важность признаков недоступна.")
            lbl.setProperty("class", "muted")
            lay.addWidget(lbl)

    def showEvent(self, e):
        super().showEvent(e)
        # Метрики и важность пересчитываются под текущую модель
        self.refresh_metrics()
        self.refresh_importance()
        if not self._auto_started and self.ctx.df is not None:
            self._auto_started = True
            QTimer.singleShot(150, self.start_compare)

    # --------------------------------------------------------
    # Фоновое сравнение 5 моделей
    # --------------------------------------------------------
    def start_compare(self):
        if self.ctx.df is None:
            return
        if self._worker is not None and self._worker.isRunning():
            return
        try:
            df = self.ctx.df
            train = df[df["Year"] <= 2017]
            test = df[df["Year"] > 2017]
            Xtr, Xte = train[self.ctx.features], test[self.ctx.features]
            from sklearn.preprocessing import StandardScaler
            scaler = self.ctx.scaler if self.ctx.scaler is not None else StandardScaler().fit(Xtr)
            Xtr_s = scaler.transform(Xtr)
            Xte_s = scaler.transform(Xte)
            ytr = train["Happiness_Score"].values
            yte = test["Happiness_Score"].values
        except Exception as e:
            QMessageBox.critical(self, "Ошибка подготовки данных", str(e))
            return
        self.compare_btn.setEnabled(False)
        self.progress.setVisible(True)
        self.cmp_note.setText("Обучение моделей в фоновом потоке…")
        self._worker = CompareWorker(Xtr_s, ytr, Xte_s, yte)
        self._worker.done.connect(self._on_compared)
        self._worker.fail.connect(self._on_compare_fail)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _on_compared(self, rows):
        self.progress.setVisible(False)
        self.compare_btn.setEnabled(True)
        self.compare_btn.setText("  Пересчитать сравнение")
        best = min(range(len(rows)), key=lambda i: rows[i]["mae"])
        self.cmp_table.setRowCount(len(rows))
        mono = QFont("Consolas", 9)
        mono.setStyleHint(QFont.Monospace)
        for i, r in enumerate(rows):
            name = ("★ " if i == best else "") + r["name"]
            items = [QTableWidgetItem(name),
                     QTableWidgetItem(f"{r['mae']:.4f}"),
                     QTableWidgetItem(f"{r['r2']:.4f}"),
                     QTableWidgetItem(f"{r['rmse']:.4f}")]
            for c, it in enumerate(items):
                if c > 0:
                    it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    it.setFont(mono)
                if i == best:
                    f = it.font()
                    f.setBold(True)
                    it.setFont(f)
                    it.setForeground(qcol(P["amber"]))
                self.cmp_table.setItem(i, c, it)
            self.cmp_table.setRowHeight(i, 34)
        self.cmp_table.setVisible(True)
        self.mae_chart.set_rows([(r["name"], r["mae"], MODEL_COLORS[i % len(MODEL_COLORS)], i == best)
                                 for i, r in enumerate(rows)])
        self.r2_chart.set_rows([(r["name"], r["r2"], MODEL_COLORS[i % len(MODEL_COLORS)], i == best)
                                for i, r in enumerate(rows)])
        self.mae_chart_box.setVisible(True)
        self.r2_chart_box.setVisible(True)
        df = self.ctx.df
        ntr = int((df["Year"] <= 2017).sum())
        nte = int((df["Year"] > 2017).sum())
        self.cmp_note.setText(f"Лучшая модель: {rows[best]['name']} (MAE {rows[best]['mae']:.4f}). "
                              f"Обучение: {ntr} записей (2015–2017) · Тест: {nte} записей (2018–2019).")
        self.status("Сравнение моделей завершено")
        self._worker = None

    def _on_compare_fail(self, msg):
        self.progress.setVisible(False)
        self.compare_btn.setEnabled(True)
        self.cmp_note.setText("Ошибка: " + msg)
        self.status("Ошибка при сравнении моделей")
        self._worker = None
