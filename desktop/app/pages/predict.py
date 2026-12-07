# -*- coding: utf-8 -*-
"""
pages/predict.py — вкладка «Прогноз»: ввод факторов, живой расчёт,
выбор модели, история прогнозов, экспорт (CSV / JSON / SQLite)
и импорт результатов (JSON / SQLite).
"""

import csv
import json
import os
import random
import sqlite3
from datetime import datetime

import numpy as np
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation
from PySide6.QtGui import QFont, QShortcut, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QFrame, QDoubleSpinBox, QSlider, QComboBox,
    QGridLayout, QVBoxLayout, QHBoxLayout, QSplitter, QScrollArea, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QMessageBox, QFileDialog,
)

from app.context import ROOT_DIR, TRAINMODEL_DIR
from app.theme import (
    P, PRESETS, NUMERIC_FEATURES, FEATURE_RU, FEATURE_MAX, FEATURE_DEFAULT,
    category_of, qcol,
)
from app.widgets import (
    GaugeWidget, make_card, make_button, make_glow,
)


# Короткие имена столбцов SQLite (в порядке NUMERIC_FEATURES)
SQL_COLUMNS = ["gdp", "social", "health", "freedom", "generosity", "corruption"]


class PredictPage(QWidget):
    def __init__(self, ctx, status_cb, model_cb=None, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.status = status_cb
        self.model_cb = model_cb
        self.history = []
        self._last_score = None
        self._neighbor_rows = []

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        root.addWidget(splitter)

        # ---------- Левая панель: параметры ----------
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setFrameShape(QFrame.NoFrame)
        left_scroll.setMinimumWidth(392)
        left_wrap = QWidget()
        left = QVBoxLayout(left_wrap)
        left.setContentsMargins(20, 18, 10, 18)
        left.setSpacing(12)
        left_scroll.setWidget(left_wrap)
        splitter.addWidget(left_scroll)

        self.banner = QFrame()
        self.banner.setProperty("class", "banner")
        bl = QVBoxLayout(self.banner)
        bl.setContentsMargins(14, 12, 14, 12)
        bt = QLabel("Модель не загружена")
        bt.setProperty("class", "bannerTitle")
        self.banner_text = QLabel("")
        self.banner_text.setWordWrap(True)
        self.banner_text.setProperty("class", "bannerText")
        bl.addWidget(bt)
        bl.addWidget(self.banner_text)
        left.addWidget(self.banner)
        self.banner.setVisible(not ctx.ready)
        if not ctx.ready:
            self.banner_text.setText(
                "Запустите trainmodel/trainmodel.py, чтобы создать файлы моделей:\n"
                + TRAINMODEL_DIR)

        card, cl = make_card("Параметры страны",
                             "Факторы World Happiness Report. Прогноз обновляется автоматически при изменении значений.")
        left.addWidget(card)

        self.spins = {}
        self.sliders = {}
        defaults = dict(FEATURE_DEFAULT)
        if ctx.df is not None:
            for f in NUMERIC_FEATURES:
                if f in ctx.df.columns:
                    defaults[f] = float(ctx.df[f].median())

        for f in NUMERIC_FEATURES:
            block = QVBoxLayout()
            block.setSpacing(4)
            top = QHBoxLayout()
            name = QLabel(FEATURE_RU[f])
            name.setProperty("class", "fieldLabel")
            en = QLabel(f)
            en.setProperty("class", "fieldEn")
            spin = QDoubleSpinBox()
            spin.setDecimals(3)
            spin.setSingleStep(0.01)
            spin.setRange(0.0, FEATURE_MAX[f])
            spin.setValue(defaults[f])
            spin.setButtonSymbols(QDoubleSpinBox.NoButtons)
            spin.setFixedWidth(88)
            spin.setAlignment(Qt.AlignRight)
            names = QVBoxLayout()
            names.setSpacing(0)
            names.addWidget(name)
            names.addWidget(en)
            top.addLayout(names)
            top.addStretch(1)
            top.addWidget(spin)
            block.addLayout(top)

            slider = QSlider(Qt.Horizontal)
            slider.setRange(0, int(FEATURE_MAX[f] * 1000))
            slider.setValue(int(defaults[f] * 1000))
            block.addWidget(slider)
            cl.addLayout(block)

            self.spins[f] = spin
            self.sliders[f] = slider
            spin.valueChanged.connect(lambda v, ff=f: self._spin_changed(ff, v))
            slider.valueChanged.connect(lambda v, ff=f: self._slider_changed(ff, v))

        # Выбор модели (переключение между 5 обученными моделями)
        model_label = QLabel("Модель")
        model_label.setProperty("class", "fieldLabel")
        cl.addWidget(model_label)
        self.model_combo = QComboBox()
        for name in ctx.available_models:
            self.model_combo.addItem(name)
        if ctx.current_model_name:
            idx = self.model_combo.findText(ctx.current_model_name)
            if idx >= 0:
                self.model_combo.setCurrentIndex(idx)
        self.model_combo.setEnabled(bool(ctx.available_models))
        self.model_combo.currentTextChanged.connect(self._model_changed)
        cl.addWidget(self.model_combo)
        if not ctx.available_models:
            hint_model = QLabel("Модели не найдены — запустите trainmodel/trainmodel.py")
            hint_model.setProperty("class", "hint")
            hint_model.setWordWrap(True)
            cl.addWidget(hint_model)

        reg_label = QLabel("Регион")
        reg_label.setProperty("class", "fieldLabel")
        cl.addWidget(reg_label)
        self.region_combo = QComboBox()
        self.region_combo.addItem("Не указан")
        for r in ctx.regions:
            self.region_combo.addItem(r)
        self.region_combo.currentIndexChanged.connect(self._schedule_live)
        cl.addWidget(self.region_combo)

        # Пресеты
        preset_label = QLabel("Быстрые примеры")
        preset_label.setProperty("class", "fieldLabel")
        cl.addWidget(preset_label)
        grid = QGridLayout()
        grid.setSpacing(8)
        for i, (pname, pdata) in enumerate(PRESETS.items()):
            b = make_button(pname, "chipbtn", handler=lambda _, pn=pname: self.apply_preset(pn))
            grid.addWidget(b, i // 2, i % 2)
        mean_btn = make_button("Среднее по миру", "chipbtn", handler=self.apply_world_mean)
        grid.addWidget(mean_btn, 1, 1)
        cl.addLayout(grid)

        tools = QHBoxLayout()
        tools.setSpacing(8)
        tools.addWidget(make_button("Случайно", "ghost", "dice", self.randomize,
                                    "Случайные правдоподобные значения факторов"))
        tools.addWidget(make_button("Сброс", "ghost", "refresh", self.reset_inputs,
                                    "Вернуть медианные значения датасета"))
        tools.addStretch(1)
        cl.addLayout(tools)

        self.predict_btn = make_button("  Рассчитать прогноз", "primary", "play", self.commit,
                                       "Добавить результат в историю (Ctrl+Enter)")
        self.predict_btn.setMinimumHeight(46)
        self.predict_btn.setEnabled(ctx.ready)
        left.addWidget(self.predict_btn)
        hint = QLabel("Ctrl+Enter — рассчитать и сохранить в историю")
        hint.setProperty("class", "hint")
        hint.setAlignment(Qt.AlignCenter)
        left.addWidget(hint)
        left.addStretch(1)

        # ---------- Правая панель: результат ----------
        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setFrameShape(QFrame.NoFrame)
        right_wrap = QWidget()
        right = QVBoxLayout(right_wrap)
        right.setContentsMargins(10, 18, 20, 18)
        right.setSpacing(12)
        right_scroll.setWidget(right_wrap)
        splitter.addWidget(right_scroll)
        splitter.setSizes([430, 640])
        splitter.setStretchFactor(1, 1)

        self.result_card, rl = make_card("Прогноз индекса счастья")
        live = QLabel("● обновляется автоматически")
        live.setStyleSheet(f"color: {P['teal']}; font-size: 11px;")
        self.result_card._title_row.addWidget(live)
        self.model_chip = QLabel("")
        self.model_chip.setProperty("class", "hint")
        self.result_card._title_row.addWidget(self.model_chip)
        copy_btn = make_button("", "iconbtn", "copy", self.copy_result, "Скопировать результат")
        self.result_card._title_row.addWidget(copy_btn)
        right.addWidget(self.result_card)

        self.glow = make_glow(P["amber"], 150)
        self.result_card.setGraphicsEffect(self.glow)

        self.gauge = GaugeWidget()
        rl.addWidget(self.gauge)

        cat_row = QHBoxLayout()
        cat_row.setSpacing(10)
        self.cat_chip = QLabel("—")
        self.cat_chip.setProperty("class", "catchip")
        self.cat_chip.setAlignment(Qt.AlignCenter)
        self.delta_label = QLabel("")
        self.delta_label.setProperty("class", "muted")
        cat_row.addStretch(1)
        cat_row.addWidget(self.cat_chip)
        cat_row.addWidget(self.delta_label)
        cat_row.addStretch(1)
        rl.addLayout(cat_row)
        self.gauge.valueChanged.connect(self._refresh_category)

        # О целевой переменной (справка о показателе + динамическая заметка)
        info_card, il = make_card(
            "О целевой переменной",
            "Happiness_Score — непрерывный показатель от 0 до 10 по шкале Кантрила "
            "(опросы Gallup World Poll). Модель предсказывает его по шести "
            "социально-экономическим факторам и региону.")
        right.addWidget(info_card)
        self.target_note = QLabel("")
        self.target_note.setProperty("class", "muted")
        self.target_note.setWordWrap(True)
        il.addWidget(self.target_note)

        # Похожие наблюдения
        self.nb_card, nl = make_card("Похожие записи в данных",
                                     "Три наблюдения с ближайшими значениями факторов. Клик — загрузить в форму.")
        right.addWidget(self.nb_card)
        self.nb_layout = nl
        self.nb_buttons = []
        if ctx.df is None:
            self.nb_card.setVisible(False)

        # История
        hist_card, hl = make_card("История прогнозов")
        right.addWidget(hist_card)
        self.hist_table = QTableWidget(0, 4)
        self.hist_table.setHorizontalHeaderLabels(["Время", "Регион", "Прогноз", "Δ к среднему"])
        self.hist_table.verticalHeader().setVisible(False)
        self.hist_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.hist_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.hist_table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.hist_table.setShowGrid(False)
        hh = self.hist_table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.hist_table.setMinimumHeight(170)
        hl.addWidget(self.hist_table)
        hbtns = QHBoxLayout()
        hbtns.setSpacing(8)
        hbtns.addWidget(make_button("Удалить запись", "ghost", "x", self.delete_history_row))
        hbtns.addStretch(1)
        hbtns.addWidget(make_button("Очистить", "danger", "trash", self.clear_history))
        hl.addLayout(hbtns)

        # Экспорт / импорт результатов
        io_card, il = make_card("Сохранение и загрузка результатов",
                                "Экспорт истории прогнозов и повторный импорт из файлов JSON / SQLite.")
        right.addWidget(io_card)
        io_row1 = QHBoxLayout()
        io_row1.setSpacing(8)
        io_row1.addWidget(make_button("Экспорт CSV", "ghost", "download", self.export_csv,
                                      "Сохранить историю в таблицу CSV"))
        io_row1.addWidget(make_button("Экспорт JSON", "ghost", "download", self.export_json,
                                      "Сохранить историю в файл JSON"))
        io_row1.addWidget(make_button("Экспорт SQLite", "ghost", "download", self.export_sqlite,
                                      "Сохранить историю в базу SQLite"))
        io_row1.addStretch(1)
        il.addLayout(io_row1)
        io_row2 = QHBoxLayout()
        io_row2.setSpacing(8)
        io_row2.addWidget(make_button("Импорт JSON", "ghost", "upload", self.import_json,
                                      "Загрузить историю из файла JSON"))
        io_row2.addWidget(make_button("Импорт SQLite", "ghost", "upload", self.import_sqlite,
                                      "Загрузить историю из базы SQLite"))
        io_row2.addStretch(1)
        il.addLayout(io_row2)

        # Живой пересчёт с дебаунсом
        self._live_timer = QTimer(self)
        self._live_timer.setSingleShot(True)
        self._live_timer.setInterval(60)
        self._live_timer.timeout.connect(self._live_predict)

        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.commit)
        QShortcut(QKeySequence("Ctrl+Enter"), self, activated=self.commit)

        # Стартовое состояние: живой прогноз + два примера в истории
        self._live_predict(duration=900)
        self._update_model_chip()
        self.update_neighbors()
        if ctx.ready:
            for pn in ("Финляндия · 2019", "Южный Судан · 2019"):
                pdta = PRESETS[pn]
                try:
                    score = ctx.predict(pdta["values"], pdta["region"])
                    self._add_history(score, pdta["region"], tag=pn)
                except Exception:
                    pass
            self.hist_table.clearSelection()

    # ---- синхронизация slider <-> spin ----
    def _spin_changed(self, f, v):
        s = self.sliders[f]
        iv = int(round(v * 1000))
        if s.value() != iv:
            s.blockSignals(True)
            s.setValue(iv)
            s.blockSignals(False)
        self._schedule_live()

    def _slider_changed(self, f, v):
        sp = self.spins[f]
        fv = v / 1000.0
        if abs(sp.value() - fv) > 1e-9:
            sp.blockSignals(True)
            sp.setValue(fv)
            sp.blockSignals(False)
        self._schedule_live()

    def _schedule_live(self):
        self._live_timer.start()

    def current_values(self):
        return {f: float(self.spins[f].value()) for f in NUMERIC_FEATURES}

    def current_region(self):
        t = self.region_combo.currentText()
        return None if t == "Не указан" else t

    def fill(self, values, region, block=True):
        widgets = list(self.spins.values()) + list(self.sliders.values()) + [self.region_combo]
        if block:
            for w in widgets:
                w.blockSignals(True)
        for f in NUMERIC_FEATURES:
            if f in values:
                self.spins[f].setValue(float(values[f]))
                self.sliders[f].setValue(int(round(float(values[f]) * 1000)))
        idx = self.region_combo.findText(region) if region else 0
        self.region_combo.setCurrentIndex(max(0, idx))
        if block:
            for w in widgets:
                w.blockSignals(False)
        self._live_predict()

    # ---- выбор модели ----
    def _model_changed(self, name):
        if not self.ctx.set_model(name):
            return
        self._live_predict(duration=550)
        self.update_neighbors()
        self._update_model_chip()
        self.status(f"Активная модель: {name}")
        if self.model_cb:
            self.model_cb()

    def _update_model_chip(self):
        m = self.ctx.saved_metrics
        if m:
            # Короткий текст: полная строка выталкивала кнопку копирования
            # за край заголовка. Имя модели показывает combo на левой панели.
            self.model_chip.setText(f"MAE {m['mae']:.3f} · R² {m['r2']:.2f}")
        else:
            self.model_chip.setText(f"модель: {self.ctx.model_name}")

    # ---- прогноз ----
    def _live_predict(self, duration=260):
        if not self.ctx.ready:
            return
        try:
            vals = self.current_values()
            score = self.ctx.predict(vals, self.current_region())
            self._last_score = score
            self.gauge.animate_to(score, duration)
            self._update_target_note(vals)
        except Exception as e:
            self.status(f"Ошибка прогнозирования: {e}")

    def _update_target_note(self, vals):
        """Динамическая заметка: два наиболее «наполненных» фактора."""
        try:
            top = sorted(vals.items(),
                         key=lambda kv: -kv[1] / max(1e-9, FEATURE_MAX.get(kv[0], 1.0)))[:2]
            names = " и ".join(FEATURE_RU.get(k, k).lower() for k, _ in top)
            self.target_note.setText(
                f"Наибольшие относительные значения среди введённых факторов: {names}. "
                "Все показатели нормированы авторами отчёта и сравнимы между странами.")
        except Exception:
            self.target_note.setText("")

    def _refresh_category(self, v):
        name, color = category_of(v)
        self.cat_chip.setText(name)
        self.cat_chip.setStyleSheet(
            f"background: {color}; color: {P['bg0']}; border-radius: 11px; "
            f"padding: 4px 14px; font-weight: 600; font-size: 12px;")
        delta = v - self.ctx.world_mean
        sign = "+" if delta >= 0 else "−"
        dcolor = P["teal"] if delta >= 0 else P["red"]
        self.delta_label.setText(
            f'<span style="color:{dcolor}; font-weight:600;">{sign}{abs(delta):.2f}</span>'
            f' к среднему по миру ({self.ctx.world_mean:.2f})')

    def commit(self):
        if not self.ctx.ready:
            QMessageBox.warning(self, "Модель не загружена",
                                "Сначала выполните trainmodel.py, чтобы создать артефакты модели.")
            return
        self._live_timer.stop()
        self._live_predict(duration=700)
        if self._last_score is None:
            return
        self._add_history(self._last_score, self.current_region() or "Не указан")
        self.update_neighbors()
        self._pulse()
        self.status(f"Прогноз {self._last_score:.3f} добавлен в историю "
                    f"(модель: {self.ctx.model_name})")

    def _pulse(self):
        self._pulse_anim = QPropertyAnimation(self.glow, b"blurRadius", self)
        self._pulse_anim.setDuration(650)
        self._pulse_anim.setKeyValueAt(0.0, 0)
        self._pulse_anim.setKeyValueAt(0.35, 30)
        self._pulse_anim.setKeyValueAt(1.0, 0)
        self._pulse_anim.start()

    # ---- история ----
    def _add_history(self, score, region, tag=None):
        delta = score - self.ctx.world_mean
        rec = {
            "time": datetime.now().strftime("%H:%M:%S"),
            "region": region,
            "score": score,
            "delta": delta,
            "values": self.current_values() if tag is None else dict(PRESETS[tag]["values"]),
            "tag": tag,
            "model": self.ctx.model_name,
        }
        self._append_record(rec)

    def _append_record(self, rec):
        """Добавляет запись в память и в таблицу истории (сверху)."""
        self.history.insert(0, rec)
        self.hist_table.insertRow(0)
        items = [
            QTableWidgetItem(rec["time"] + (f"  ·  {rec['tag']}" if rec.get("tag") else "")),
            QTableWidgetItem(str(rec.get("region") or "Не указан")),
            QTableWidgetItem(f"{rec['score']:.3f}"),
            QTableWidgetItem(f"{'+' if rec['delta'] >= 0 else '−'}{abs(rec['delta']):.2f}"),
        ]
        items[2].setForeground(qcol(category_of(rec["score"])[1]))
        f = QFont("Consolas", 9, QFont.Bold)
        f.setStyleHint(QFont.Monospace)
        items[2].setFont(f)
        items[3].setForeground(qcol(P["teal"] if rec["delta"] >= 0 else P["red"]))
        for c, it in enumerate(items):
            if c >= 2:
                it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.hist_table.setItem(0, c, it)
        self.hist_table.setRowHeight(0, 32)

    def delete_history_row(self):
        row = self.hist_table.currentRow()
        if row < 0:
            self.status("Выберите запись в истории для удаления")
            return
        self.hist_table.removeRow(row)
        del self.history[row]
        self.status("Запись удалена из истории")

    def clear_history(self):
        if not self.history:
            return
        res = QMessageBox.question(self, "Очистить историю?",
                                   f"Будет удалено записей: {len(self.history)}. Продолжить?",
                                   QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if res == QMessageBox.Yes:
            self.history.clear()
            self.hist_table.setRowCount(0)
            self.status("История прогнозов очищена")

    # =========================================================
    # Экспорт результатов
    # =========================================================
    def export_csv(self):
        if not self.history:
            QMessageBox.information(self, "История пуста", "Сначала рассчитайте хотя бы один прогноз.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт истории прогнозов",
                                              os.path.join(ROOT_DIR, "predictions_history.csv"),
                                              "CSV (*.csv)")
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as fh:
                w = csv.writer(fh, delimiter=";")
                w.writerow(["time", "region", "model"] + NUMERIC_FEATURES +
                           ["predicted_score", "delta_to_world_mean"])
                for rec in self.history:
                    w.writerow([rec["time"], rec.get("region", ""), rec.get("model", "")] +
                               [f"{rec['values'].get(f, 0.0):.3f}" for f in NUMERIC_FEATURES] +
                               [f"{rec['score']:.3f}", f"{rec['delta']:.3f}"])
            self.status(f"История экспортирована в CSV: {path}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка экспорта", str(e))

    def export_json(self):
        if not self.history:
            QMessageBox.information(self, "История пуста", "Сначала рассчитайте хотя бы один прогноз.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт истории в JSON",
                                              os.path.join(ROOT_DIR, "predictions_history.json"),
                                              "JSON (*.json)")
        if not path:
            return
        try:
            payload = {
                "app": "Happiness Predictor",
                "created": datetime.now().isoformat(timespec="seconds"),
                "model_default": self.ctx.model_name,
                "world_mean": self.ctx.world_mean,
                "count": len(self.history),
                "predictions": list(reversed(self.history)),
            }
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
            self.status(f"История экспортирована в JSON: {path}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка экспорта", str(e))

    def export_sqlite(self):
        if not self.history:
            QMessageBox.information(self, "История пуста", "Сначала рассчитайте хотя бы один прогноз.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Экспорт истории в SQLite",
                                              os.path.join(ROOT_DIR, "predictions_history.db"),
                                              "SQLite (*.db)")
        if not path:
            return
        try:
            conn = sqlite3.connect(path)
            c = conn.cursor()
            c.execute("DROP TABLE IF EXISTS predictions")
            c.execute(f"""
                CREATE TABLE predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    time TEXT,
                    region TEXT,
                    model TEXT,
                    tag TEXT,
                    score REAL,
                    delta REAL,
                    {', '.join(f'{col} REAL' for col in SQL_COLUMNS)}
                )""")
            cols = ", ".join(SQL_COLUMNS)
            placeholders = ", ".join(["?"] * (5 + len(SQL_COLUMNS)))
            for rec in reversed(self.history):
                values = [rec.get(f, 0.0) for f in NUMERIC_FEATURES]
                c.execute(
                    f"INSERT INTO predictions (time, region, model, tag, score, delta, {cols}) "
                    f"VALUES ({placeholders})",
                    [rec.get("time", ""), str(rec.get("region", "")),
                     str(rec.get("model", "")), str(rec.get("tag") or ""),
                     float(rec["score"]), float(rec["delta"])] + values,
                )
            conn.commit()
            conn.close()
            self.status(f"История экспортирована в SQLite: {path}")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка экспорта", str(e))

    # =========================================================
    # Импорт результатов
    # =========================================================
    def import_json(self):
        path, _ = QFileDialog.getOpenFileName(self, "Импорт истории из JSON",
                                              ROOT_DIR, "JSON (*.json)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка импорта", f"Не удалось прочитать файл:\n{e}")
            return
        if isinstance(data, dict):
            data = data.get("predictions", data.get("history", data.get("records", [])))
        if not isinstance(data, list):
            QMessageBox.warning(self, "Импорт", "В файле не найден список прогнозов.")
            return
        added = 0
        for raw in data:
            rec = self._normalize_record(raw)
            if rec:
                self._append_record(rec)
                added += 1
        if added:
            self.hist_table.clearSelection()
            self.status(f"Импортировано записей из JSON: {added}")
        else:
            QMessageBox.warning(self, "Импорт", "Не удалось распознать ни одной записи.")

    def import_sqlite(self):
        path, _ = QFileDialog.getOpenFileName(self, "Импорт истории из SQLite",
                                              ROOT_DIR, "SQLite (*.db)")
        if not path:
            return
        try:
            conn = sqlite3.connect(path)
            conn.row_factory = sqlite3.Row
            c = conn.cursor()
            c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='predictions'")
            if c.fetchone() is None:
                conn.close()
                QMessageBox.warning(self, "Импорт", "В базе нет таблицы predictions.")
                return
            c.execute("SELECT * FROM predictions ORDER BY id ASC")
            rows = [dict(r) for r in c.fetchall()]
            conn.close()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка импорта", f"Не удалось прочитать базу:\n{e}")
            return
        added = 0
        for raw in rows:
            rec = self._normalize_record(raw)
            if rec:
                self._append_record(rec)
                added += 1
        if added:
            self.hist_table.clearSelection()
            self.status(f"Импортировано записей из SQLite: {added}")
        else:
            QMessageBox.warning(self, "Импорт", "Не удалось распознать ни одной записи.")

    def _normalize_record(self, raw):
        """Приводит запись из JSON/SQLite к формату истории приложения."""
        if not isinstance(raw, dict):
            return None
        try:
            score = raw.get("score", raw.get("predicted_score"))
            if score is None:
                return None
            score = float(score)

            values = raw.get("values")
            if not isinstance(values, dict):
                # Поддержка плоской структуры (столбцы SQLite / CSV)
                values = {}
                aliases = dict(zip(SQL_COLUMNS, NUMERIC_FEATURES))
                for key, feature in aliases.items():
                    if key in raw:
                        values[feature] = float(raw[key])
                for f in NUMERIC_FEATURES:
                    if f in raw and f not in values:
                        values[f] = float(raw[f])
            normalized = {}
            for f in NUMERIC_FEATURES:
                try:
                    normalized[f] = float(values.get(f, FEATURE_DEFAULT[f]))
                except (TypeError, ValueError):
                    normalized[f] = FEATURE_DEFAULT[f]

            region = raw.get("region") or "Не указан"
            if str(region) in ("", "None", "—"):
                region = "Не указан"

            time_str = str(raw.get("time") or "")
            if not time_str:
                ts = str(raw.get("timestamp") or raw.get("created") or "")
                time_str = ts.split("T")[-1][:8] if ts else datetime.now().strftime("%H:%M:%S")

            delta = raw.get("delta")
            if delta is None:
                try:
                    delta = float(raw.get("delta_to_world_mean"))
                except (TypeError, ValueError):
                    delta = score - self.ctx.world_mean

            return {
                "time": time_str,
                "region": str(region),
                "score": score,
                "delta": float(delta),
                "values": normalized,
                "tag": raw.get("tag") or None,
                "model": raw.get("model") or None,
            }
        except (TypeError, ValueError):
            return None

    def copy_result(self):
        if self._last_score is None:
            return
        name, _ = category_of(self._last_score)
        vals = ", ".join(f"{FEATURE_RU[f]}: {v:.3f}" for f, v in self.current_values().items())
        text = (f"Прогноз индекса счастья: {self._last_score:.3f} из 10 ({name}). "
                f"Модель: {self.ctx.model_name}. Регион: {self.current_region() or 'не указан'}. "
                f"Факторы: {vals}.")
        QApplication.clipboard().setText(text)
        self.status("Результат скопирован в буфер обмена")

    # ---- пресеты / случайные / сброс ----
    def apply_preset(self, pname):
        pdata = PRESETS[pname]
        self.fill(pdata["values"], pdata["region"])
        self.status(f"Загружен пример: {pname}")

    def apply_world_mean(self):
        vals = dict(FEATURE_DEFAULT)
        if self.ctx.df is not None:
            for f in NUMERIC_FEATURES:
                if f in self.ctx.df.columns:
                    vals[f] = float(self.ctx.df[f].mean())
        self.fill(vals, None)
        self.status("Загружены средние значения факторов по всем странам")

    def randomize(self):
        vals = {}
        for f in NUMERIC_FEATURES:
            if self.ctx.df is not None and f in self.ctx.df.columns:
                lo, hi = float(self.ctx.df[f].min()), float(self.ctx.df[f].max())
            else:
                lo, hi = 0.0, FEATURE_MAX[f] * 0.8
            vals[f] = round(random.uniform(lo, hi), 3)
        region = random.choice([None] + self.ctx.regions)
        self.fill(vals, region)
        self.status("Сгенерированы случайные значения факторов")

    def reset_inputs(self):
        vals = dict(FEATURE_DEFAULT)
        if self.ctx.df is not None:
            for f in NUMERIC_FEATURES:
                if f in self.ctx.df.columns:
                    vals[f] = float(self.ctx.df[f].median())
        self.fill(vals, None)
        self.status("Значения сброшены к медианам датасета")

    # ---- похожие наблюдения ----
    def update_neighbors(self):
        if self.ctx.df is None:
            return
        for b in self.nb_buttons:
            b.setParent(None)
            b.deleteLater()
        self.nb_buttons = []
        df = self.ctx.df
        try:
            M = df[NUMERIC_FEATURES].values.astype(float)
            std = M.std(axis=0)
            std[std == 0] = 1.0
            x = np.array([self.current_values()[f] for f in NUMERIC_FEATURES])
            dist = np.sqrt((((M - x) / std) ** 2).sum(axis=1))
            idx = np.argsort(dist)[:3]
            region_cols = [c for c in df.columns if c.startswith("Region_")]
            for i in idx:
                row = df.iloc[int(i)]
                region = "—"
                for c in region_cols:
                    if bool(row[c]):
                        region = c[len("Region_"):]
                        break
                label = (f"{int(row['Year'])} · {region} · "
                         f"{row['Happiness_Score']:.3f}  (дист. {dist[i]:.2f})")
                b = make_button(label, "neighbor", handler=lambda _, ii=int(i): self._load_neighbor(ii))
                self.nb_layout.addWidget(b)
                self.nb_buttons.append(b)
        except Exception:
            pass

    def _load_neighbor(self, i):
        row = self.ctx.df.iloc[i]
        vals = {f: float(row[f]) for f in NUMERIC_FEATURES}
        region = None
        for c in self.ctx.df.columns:
            if c.startswith("Region_") and bool(row[c]):
                region = c[len("Region_"):]
                break
        self.fill(vals, region)
        self.status(f"Загружено наблюдение из данных (строка {i + 1})")

    def load_from_data(self, values, region):
        self.fill(values, region)
