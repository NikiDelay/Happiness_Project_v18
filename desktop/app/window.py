# -*- coding: utf-8 -*-
"""
window.py — главное окно, диалог «О программе» и точка входа.
"""

import sys

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont, QPalette, QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QFrame,
    QVBoxLayout, QHBoxLayout, QStackedWidget, QButtonGroup, QDialog,
)

from app.theme import P, QSS, qcol, elide
from app.icons import make_pixmap, make_icon, ArrowStyle
from app.widgets import SunMark, AuroraHeader, make_button
from app.context import AppContext, TRAINMODEL_DIR
from app.pages.predict import PredictPage
from app.pages.data import DataPage
from app.pages.models import ModelsPage
from app.pages.analytics import AnalyticsPage
from app.pages.help import HelpPage


# ============================================================
# Диалог «О программе»
# ============================================================
class AboutDialog(QDialog):
    def __init__(self, ctx, parent=None):
        super().__init__(parent)
        self.setWindowTitle("О программе")
        self.setFixedSize(480, 430)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(26, 22, 26, 22)
        lay.setSpacing(12)
        top = QHBoxLayout()
        top.addWidget(SunMark(44))
        t = QVBoxLayout()
        title = QLabel("Happiness Predictor")
        title.setProperty("class", "aboutTitle")
        sub = QLabel("Курсовая работа · Вариант 18")
        sub.setProperty("class", "muted")
        t.addWidget(title)
        t.addWidget(sub)
        top.addLayout(t)
        top.addStretch(1)
        lay.addLayout(top)
        desc = QLabel("Разработка приложения на языке программирования Python для прогнозирования "
                      "рейтинга счастья по данным World Happiness Report (2015–2019). "
                      "Задача регрессии: целевая переменная — Happiness_Score (непрерывная, 0–10).")
        desc.setWordWrap(True)
        desc.setProperty("class", "aboutText")
        lay.addWidget(desc)
        pipe = QLabel("Пайплайн:  preprocessing.py → eda.py → trainmodel.py → desktop.py")
        pipe.setProperty("class", "mono")
        lay.addWidget(pipe)
        stack = QLabel("Стек:  PySide6 · pandas · scikit-learn · joblib · numpy")
        stack.setProperty("class", "mono")
        lay.addWidget(stack)
        info = QLabel(f"Модель: {ctx.model_name} · Признаков: {len(ctx.features)} · "
                      f"Записей в данных: {len(ctx.df) if ctx.df is not None else 0}")
        info.setProperty("class", "muted")
        info.setWordWrap(True)
        lay.addWidget(info)
        if ctx.saved_metrics:
            m = ctx.saved_metrics
            met = QLabel(f"Качество на тесте (2018–2019):  MAE {m['mae']:.4f} · R² {m['r2']:.4f}")
            met.setProperty("class", "mono")
            lay.addWidget(met)
        lay.addStretch(1)
        btn = make_button("Закрыть", "primary", handler=self.accept)
        btn.setMinimumHeight(38)
        lay.addWidget(btn)


# ============================================================
# Главное окно
# ============================================================
class MainWindow(QMainWindow):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.setWindowTitle("Happiness Predictor — прогнозирование рейтинга счастья")
        self.setWindowIcon(QIcon(make_pixmap("sun", P["green"], 32)))
        self.resize(1280, 820)
        self.setMinimumSize(1060, 700)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- Сайдбар ----
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(232)
        sl = QVBoxLayout(sidebar)
        sl.setContentsMargins(16, 18, 16, 14)
        sl.setSpacing(6)
        sl.addSpacing(14)

        self.stack = QStackedWidget()
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_items = []
        nav_defs = [
            ("Прогноз", "sun"),
            ("Данные", "table"),
            ("Модели", "bars"),
            ("Аналитика", "image"),
            ("Справка", "help"),
        ]
        for i, (text, icon) in enumerate(nav_defs):
            b = QPushButton("  " + text)
            b.setProperty("class", "nav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setIcon(make_icon(icon, P["muted"]))
            b.setIconSize(QSize(18, 18))
            b.setMinimumHeight(44)
            self.nav_group.addButton(b, i)
            sl.addWidget(b)
            self.nav_items.append((b, icon))
        self.nav_group.idToggled.connect(self._nav_changed)
        sl.addStretch(1)

        model_chip = QFrame()
        model_chip.setProperty("class", "sidecard")
        mc = QVBoxLayout(model_chip)
        mc.setContentsMargins(12, 10, 12, 10)
        mc.setSpacing(3)
        self.side_model = QLabel("")
        self.side_model.setProperty("class", "sidecardTitle")
        self.side_note = QLabel(f"{len(ctx.features)} признаков · "
                                f"{len(ctx.df) if ctx.df is not None else 0} записей")
        self.side_note.setProperty("class", "sidecardNote")
        mc.addWidget(self.side_model)
        mc.addWidget(self.side_note)
        sl.addWidget(model_chip)
        sl.addWidget(make_button("О программе", "ghost", "info", self.show_about))
        ver = QLabel("v1.1 · PySide6 · курсовая работа")
        ver.setProperty("class", "version")
        ver.setAlignment(Qt.AlignCenter)
        sl.addWidget(ver)
        root.addWidget(sidebar)

        # ---- Правая часть ----
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        right.addWidget(AuroraHeader())

        self.predict_page = PredictPage(ctx, self.show_status, self.refresh_model_info)
        self.data_page = DataPage(ctx, self.load_into_predict, self.show_status)
        self.models_page = ModelsPage(ctx, self.show_status)
        self.analytics_page = AnalyticsPage(ctx, self.show_status)
        self.help_page = HelpPage(ctx, self.show_status)
        for pg in (self.predict_page, self.data_page, self.models_page,
                   self.analytics_page, self.help_page):
            self.stack.addWidget(pg)
        right.addWidget(self.stack, 1)
        rw = QWidget()
        rw.setLayout(right)
        root.addWidget(rw, 1)

        # ---- Статусбар ----
        sb = self.statusBar()
        sb.setSizeGripEnabled(False)
        data_chip = QLabel(f"Данные: {len(ctx.df)}×{len(ctx.df.columns)}" if ctx.df is not None
                           else "Данные: не загружены")
        data_chip.setProperty("class", "sbchip")
        self.sb_model = QLabel("")
        self.sb_model.setProperty("class", "sbchip")
        sb.addPermanentWidget(data_chip)
        sb.addPermanentWidget(self.sb_model)
        self.refresh_model_info()
        if ctx.errors:
            self.show_status("Внимание: " + ctx.errors[0])
        else:
            self.show_status("Готово. Модель и данные загружены. Изменяйте параметры — прогноз обновляется автоматически.")

        self.nav_items[0][0].setChecked(True)
        self._nav_changed(0, True)

    # --------------------------------------------------------
    def _nav_changed(self, idx, checked):
        if not checked:
            return
        self.stack.setCurrentIndex(idx)
        for i, (b, icon) in enumerate(self.nav_items):
            b.setIcon(make_icon(icon, P["amber"] if i == idx else P["muted"]))

    def refresh_model_info(self):
        """Обновляет чипы активной модели в сайдбаре и статусбаре."""
        ctx = self.ctx
        dot = P["teal"] if ctx.ready else P["red"]
        name = elide(ctx.model_name, 150, QFont("Segoe UI", 9))
        self.side_model.setText(f'<span style="color:{dot};">●</span>  {name}')
        self.sb_model.setText(f"Модель: {ctx.model_name}")
        self.models_page.refresh_metrics()
        self.models_page.refresh_importance()

    def show_status(self, msg):
        self.statusBar().showMessage(msg, 8000)

    def load_into_predict(self, values, region):
        self.predict_page.load_from_data(values, region)
        self.nav_items[0][0].setChecked(True)
        self.stack.setCurrentIndex(0)

    def show_about(self):
        AboutDialog(self.ctx, self).exec()

    def closeEvent(self, e):
        w = getattr(self.models_page, "_worker", None)
        if w is not None and w.isRunning():
            w.wait(2500)
        e.accept()


# ============================================================
# Точка входа
# ============================================================
def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Happiness Predictor")
    app.setStyle("Fusion")
    app.setStyle(ArrowStyle())
    app.setFont(QFont("Segoe UI", 10))

    pal = QPalette()
    pal.setColor(QPalette.Window, qcol(P["bg1"]))
    pal.setColor(QPalette.WindowText, qcol(P["text"]))
    pal.setColor(QPalette.Base, qcol(P["bg0"]))
    pal.setColor(QPalette.AlternateBase, qcol(P["surface"]))
    pal.setColor(QPalette.Text, qcol(P["text"]))
    pal.setColor(QPalette.Button, qcol(P["surface2"]))
    pal.setColor(QPalette.ButtonText, qcol(P["text"]))
    pal.setColor(QPalette.Highlight, qcol(P["amber"]))
    pal.setColor(QPalette.HighlightedText, qcol(P["onAccent"]))
    pal.setColor(QPalette.ToolTipBase, qcol(P["surface2"]))
    pal.setColor(QPalette.ToolTipText, qcol(P["text"]))
    pal.setColor(QPalette.PlaceholderText, qcol(P["faint"]))
    app.setPalette(pal)
    app.setStyleSheet(QSS)

    ctx = AppContext()
    win = MainWindow(ctx)
    win.show()
    sys.exit(app.exec())
