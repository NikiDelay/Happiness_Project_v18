# -*- coding: utf-8 -*-
"""
pages/analytics.py — вкладка «Аналитика»: сетка (Grid 2×2) из четырёх
PNG-графиков аналитического пайплайна (eda.py / trainmodel.py).
Клик по графику открывает отдельное окно с зумом (увеличение/уменьшение,
вписывание, 100%, колесо мыши, Esc).
"""

import os

from PySide6.QtCore import Qt, QUrl, QSize
from PySide6.QtGui import QPixmap, QDesktopServices, QWheelEvent
from PySide6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QGridLayout, QScrollArea,
    QFrame, QDialog, QPushButton, QSizePolicy,
)

from app.theme import P, qcol
from app.widgets import make_card, make_button
from app.context import find_artifact, ROOT_DIR, GRAPHS_DIR


# ============================================================
# Окно просмотра одного графика с масштабированием
# ============================================================
class ChartDialog(QDialog):
    """Увеличенный просмотр PNG: вписать / 100% / − / + / колесо мыши."""

    def __init__(self, title, pixmap, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(1100, 760)
        self.setMinimumSize(640, 460)
        self._src = pixmap
        self._fit = True
        self._zoom = 1.0

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        top = QHBoxLayout()
        lbl = QLabel(title)
        lbl.setProperty("class", "cardTitle")
        top.addWidget(lbl)
        top.addStretch(1)
        self.btn_fit = make_button("Вписать", "ghost", handler=lambda: self._set_mode(True))
        self.btn_100 = make_button("100%", "ghost", handler=lambda: self._set_mode(False, 1.0))
        top.addWidget(self.btn_fit)
        top.addWidget(self.btn_100)
        top.addWidget(make_button("−", "ghost", handler=lambda: self._step_zoom(0.8),
                                  tip="Уменьшить"))
        top.addWidget(make_button("+", "ghost", handler=lambda: self._step_zoom(1.25),
                                  tip="Увеличить"))
        top.addWidget(make_button("Закрыть (Esc)", "ghost", self.reject))
        lay.addLayout(top)

        self.scroll = QScrollArea()
        self.scroll.setAlignment(Qt.AlignCenter)
        self.scroll.setWidgetResizable(False)
        self.view = QLabel()
        self.view.setAlignment(Qt.AlignCenter)
        self.scroll.setWidget(self.view)
        lay.addWidget(self.scroll, 1)

        self.note = QLabel(f"{pixmap.width()}×{pixmap.height()} px")
        self.note.setProperty("class", "hint")
        self.note.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.note)

        self._set_mode(True)

    # ---- масштаб ----
    def _set_mode(self, fit, zoom=1.0):
        self._fit = fit
        self._zoom = zoom
        self._render()

    def _step_zoom(self, k):
        if self._fit:
            self._zoom = self._current_fit_scale() or 1.0
        self._fit = False
        self._zoom = max(0.2, min(6.0, self._zoom * k))
        self._render()

    def _current_fit_scale(self):
        vw = max(100, self.scroll.viewport().width() - 12)
        vh = max(100, self.scroll.viewport().height() - 12)
        return min(vw / max(1, self._src.width()), vh / max(1, self._src.height()))

    def _render(self):
        if self._src is None or self._src.isNull():
            return
        if self._fit:
            w = max(100, self.scroll.viewport().width() - 12)
            h = max(100, self.scroll.viewport().height() - 12)
            pm = self._src.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self._zoom = pm.width() / max(1, self._src.width())
        else:
            pm = self._src.scaledToWidth(max(1, int(self._src.width() * self._zoom)),
                                         Qt.SmoothTransformation)
        self.view.setPixmap(pm)
        self.view.resize(pm.size())
        mode = "вписано" if self._fit else f"масштаб {self._zoom * 100:.0f}%"
        self.note.setText(f"{self._src.width()}×{self._src.height()} px · {mode}")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self._fit:
            self._render()

    def wheelEvent(self, e: QWheelEvent):
        # колесо мыши — увеличение/уменьшение (Ctrl не обязателен)
        if e.angleDelta().y() > 0:
            self._step_zoom(1.15)
        elif e.angleDelta().y() < 0:
            self._step_zoom(1 / 1.15)
        else:
            super().wheelEvent(e)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.reject()
        elif e.key() in (Qt.Key_Plus, Qt.Key_Equal):
            self._step_zoom(1.25)
        elif e.key() in (Qt.Key_Minus, Qt.Key_Underscore):
            self._step_zoom(0.8)
        else:
            super().keyPressEvent(e)


# ============================================================
# Карточка-миниатюра графика в сетке
# ============================================================
class ChartThumb(QFrame):
    """Миниатюра PNG в сетке; клик открывает окно с зумом."""

    def __init__(self, fname, title, script, parent=None):
        super().__init__(parent)
        self.fname = fname
        self.title = title
        self.script = script
        self.setProperty("class", "thumb")
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._src = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 10)
        lay.setSpacing(8)

        head = QHBoxLayout()
        t = QLabel(title)
        t.setProperty("class", "cardTitle")
        head.addWidget(t)
        head.addStretch(1)
        self.badge = QLabel("")
        self.badge.setProperty("class", "hint")
        head.addWidget(self.badge)
        lay.addLayout(head)

        self.image = QLabel()
        self.image.setAlignment(Qt.AlignCenter)
        self.image.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.image.setMinimumHeight(180)
        lay.addWidget(self.image, 1)

        self.note = QLabel("")
        self.note.setProperty("class", "hint")
        self.note.setWordWrap(True)
        lay.addWidget(self.note)

        self.load()

    def load(self):
        path = find_artifact(self.fname)
        if path:
            pm = QPixmap(path)
            if not pm.isNull():
                self._src = pm
                self.image.setText("")
                self.image.setStyleSheet("")
                self.badge.setText("клик — увеличить")
                self._rescale()
                self.note.setText(f"{self.fname} · {pm.width()}×{pm.height()} px")
                return
        self._src = None
        self.badge.setText("")
        self.image.setText(f"Файл {self.fname} не найден.\n"
                           f"Создайте его: python {self.script}")
        self.image.setStyleSheet(f"color: {P['faint']}; font-size: 10pt;")
        self.note.setText("")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._rescale()

    def _rescale(self):
        if self._src is None or self._src.isNull():
            return
        w = max(120, self.image.width() - 4)
        h = max(120, self.image.height() - 4)
        pm = self._src.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.image.setPixmap(pm)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self._src is not None:
            dlg = ChartDialog(self.title, self._src, self)
            dlg.exec()
        else:
            super().mousePressEvent(e)


# ============================================================
# Страница «Аналитика»
# ============================================================
class AnalyticsPage(QWidget):
    ARTIFACTS = [
        ("correlation_heatmap.png", "Корреляционная матрица", "preprocessing/eda.py"),
        ("scatter_plots.png", "Диаграммы рассеяния", "preprocessing/eda.py"),
        ("model_comparison_metrics.png", "Сравнение метрик моделей",
         "trainmodel/trainmodel.py"),
        ("feature_importance.png", "Важность признаков", "trainmodel/trainmodel.py"),
    ]
    # Все PNG хранятся в отдельной папке graphs/ (рядом с desktop/ и trainmodel/)

    def __init__(self, ctx, status_cb, parent=None):
        super().__init__(parent)
        self.status = status_cb
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(14)

        card, cl = make_card(
            "Графики пайплайна",
            "Сетка артефактов eda.py и trainmodel.py. "
            "Нажмите на график, чтобы открыть его с увеличением.")
        lay.addWidget(card, 1)

        tools = QHBoxLayout()
        tools.addStretch(1)
        tools.addWidget(make_button("Открыть папку", "ghost", "folder",
                                    self.open_folder))
        cl.addLayout(tools)

        grid_host = QScrollArea()
        grid_host.setWidgetResizable(True)
        grid_host.setFrameShape(QFrame.NoFrame)
        grid_host.setAttribute(Qt.WA_TranslucentBackground)
        inner = QWidget()
        inner.setAttribute(Qt.WA_TranslucentBackground)
        self.grid = QGridLayout(inner)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(14)
        grid_host.setWidget(inner)
        cl.addWidget(grid_host, 1)

        self.thumbs = []
        missing = []
        for i, (fname, title, script) in enumerate(self.ARTIFACTS):
            th = ChartThumb(fname, title, script)
            self.grid.addWidget(th, i // 2, i % 2)
            self.thumbs.append(th)
            if th._src is None:
                missing.append(fname)

        if len(missing) == len(self.ARTIFACTS):
            self.status("PNG-графики не найдены в папке graphs/ — "
                        "запустите preprocessing/eda.py и trainmodel/trainmodel.py.")
        else:
            self.status(f"Графиков в сетке: {len(self.ARTIFACTS) - len(missing)} из "
                        f"{len(self.ARTIFACTS)}. Клик по графику открывает зум.")

    def open_folder(self):
        # PNG-графики складываются в отдельную папку graphs/
        for fname, _, _ in self.ARTIFACTS:
            path = find_artifact(fname)
            if path:
                QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(path)))
                return
        QDesktopServices.openUrl(QUrl.fromLocalFile(GRAPHS_DIR or ROOT_DIR))
