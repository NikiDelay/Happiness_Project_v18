"""
Happiness Predictor — прогнозирование рейтинга счастья.
Курсовая работа, вариант 18. World Happiness Report 2015-2019.
"""

import os
import sys
import math
import random

import numpy as np
import pandas as pd
import joblib

from PySide6.QtCore import (Qt, QRectF, QPointF, QVariantAnimation, QEasingCurve,
                            QThread, Signal)
from PySide6.QtGui import QFont, QColor, QPainter, QPen, QPixmap, QPalette
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QLabel, QPushButton,
    QComboBox, QDoubleSpinBox, QSlider, QFrame, QVBoxLayout, QHBoxLayout,
    QScrollArea, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QAbstractSpinBox, QProgressBar, QMessageBox,
    QSizePolicy, QDialog, QGridLayout,
)
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression, Ridge, Lasso, ElasticNet
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score, mean_squared_error

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(CURRENT_DIR, 'worldhappiness.csv')

FEATURES = {
    'GDP_per_capita': ('ВВП на душу населения', 2.2),
    'Social_support': ('Социальная поддержка', 1.8),
    'Healthy_life_expectancy': ('Продолжительность здоровой жизни', 1.3),
    'Freedom': ('Свобода жизненного выбора', 0.9),
    'Generosity': ('Щедрость', 1.0),
    'Corruption': ('Восприятие коррупции', 0.7),
}

PRESETS = {
    'Финляндия': (dict(GDP_per_capita=1.340, Social_support=1.587,
                       Healthy_life_expectancy=0.986, Freedom=0.596,
                       Generosity=0.153, Corruption=0.393), 'Western Europe'),
    'Россия': (dict(GDP_per_capita=1.183, Social_support=1.452,
                    Healthy_life_expectancy=0.726, Freedom=0.334,
                    Generosity=0.082, Corruption=0.031), 'Central and Eastern Europe'),
    'Южный Судан': (dict(GDP_per_capita=0.306, Social_support=0.575,
                         Healthy_life_expectancy=0.295, Freedom=0.010,
                         Generosity=0.202, Corruption=0.091), 'Sub-Saharan Africa'),
}

CHARTS = {
    'Корреляционная матрица': ('correlation_heatmap.png', 'preprocessing/eda.py'),
    'Диаграммы рассеяния': ('scatter_plots.png', 'preprocessing/eda.py'),
    'Сравнение моделей': ('model_comparison_metrics.png', 'trainmodel/trainmodel.py'),
    'Важность признаков': ('feature_importance.png', 'trainmodel/trainmodel.py'),
}

C = {
    'bg': '#0A1614', 'surface': '#10221F', 'surface2': '#17302B',
    'line': '#24473F', 'track': '#1B3831', 'row_alt': '#142925',
    'text': '#E8F5F0', 'muted': '#8FB3A9', 'faint': '#648A80', 'lime': '#8FD455',
    'accent': '#E8B33C', 'accent2': '#FFD470', 'accent_hi': '#FFE09A',
    'mint': '#3ED9A4', 'blue': '#56B8E8', 'violet': '#9C8CE0',
    'red': '#F2635C', 'orange': '#F59340', 'lime': '#8FD455',
    'on_accent': '#1C1405', 'on_band': '#0A1614',
}

BANDS = [(4.0, 'Низкий', '#F2635C'), (5.0, 'Ниже среднего', '#F59340'),
         (5.8, 'Средний', '#E8B33C'), (6.8, 'Выше среднего', '#8FD455'),
         (7.5, 'Высокий', '#3ED9A4'), (99.0, 'Очень высокий', '#5FE8C4')]

ARC = [(0.0, '#F2635C'), (0.4, '#F59340'), (0.6, '#E8B33C'),
       (0.8, '#8FD455'), (1.0, '#3ED9A4')]

MODEL_HUES = ['#56B8E8', '#E8B33C', '#9C8CE0', '#F59340', '#3ED9A4']


def band(score):
    for limit, name, color in BANDS:
        if score < limit:
            return name, color
    return BANDS[-1][1], BANDS[-1][2]


def qcol(hex_color, alpha=255):
    c = QColor(hex_color)
    c.setAlpha(alpha)
    return c


def arc_color(t):
    t = max(0.0, min(1.0, t))
    for i in range(len(ARC) - 1):
        t0, c0 = ARC[i]
        t1, c1 = ARC[i + 1]
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            a, b = QColor(c0), QColor(c1)
            return QColor(int(a.red() + (b.red() - a.red()) * k),
                          int(a.green() + (b.green() - a.green()) * k),
                          int(a.blue() + (b.blue() - a.blue()) * k))
    return QColor(ARC[-1][1])


QSS = f"""
QWidget {{
    background: {C['bg']}; color: {C['text']};
    font-family: "Segoe UI"; font-size: 10pt;
}}
QToolTip {{
    background: {C['surface2']}; color: {C['text']};
    border: 1px solid {C['line']}; padding: 6px 9px;
}}

#Header {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 #10221F, stop:0.55 #17302B, stop:1 #1C3A33);
    border-bottom: 1px solid {C['line']};
}}
#Header QLabel {{ background: transparent; }}
#Title {{ font-size: 17pt; font-weight: 700; color: {C['text']}; }}
#TitleAccent {{ font-size: 17pt; font-weight: 700; color: {C['accent']}; }}
#Subtitle {{ font-size: 9pt; color: {C['muted']}; }}
#Chip {{
    background: rgba(232,179,60,26); border: 1px solid rgba(232,179,60,90);
    border-radius: 13px; padding: 6px 15px; font-size: 9pt; color: {C['accent2']};
}}

QTabWidget::pane {{ border: none; }}
QTabBar {{ background: {C['surface']}; }}
QTabBar::tab {{
    background: transparent; color: {C['muted']};
    padding: 12px 26px; border-bottom: 2px solid transparent; font-size: 10.5pt;
}}
QTabBar::tab:selected {{
    color: {C['text']}; border-bottom: 2px solid {C['accent']}; font-weight: 600;
}}
QTabBar::tab:hover {{ color: {C['text']}; }}

QFrame[class="card"] {{
    background: {C['surface']}; border: 1px solid {C['line']}; border-radius: 12px;
}}
QFrame[class="card"] QLabel {{ background: transparent; }}
QLabel[class="title"] {{ font-size: 11.5pt; font-weight: 700; }}
QLabel[class="muted"] {{ color: {C['muted']}; font-size: 9pt; }}
QLabel[class="hint"] {{ color: {C['faint']}; font-size: 8.5pt; }}
QLabel[class="field"] {{ font-weight: 600; }}
QLabel[class="en"] {{ color: {C['faint']}; font-size: 8pt; font-family: "Consolas"; }}
QLabel[class="live"] {{ color: {C['mint']}; font-size: 9pt; }}
QLabel[class="mono"] {{ font-family: "Consolas"; color: {C['blue']}; font-size: 9.5pt; }}

QFrame[class="metric"] {{
    background: {C['surface']}; border: 1px solid {C['line']}; border-radius: 12px;
}}
QFrame[class="metric"] QLabel {{ background: transparent; }}
QLabel[class="mname"] {{ color: {C['muted']}; font-size: 8.5pt; }}
QLabel[class="mval"] {{ font-family: "Consolas"; font-size: 17pt; font-weight: 700; }}
QLabel[class="mnote"] {{ color: {C['faint']}; font-size: 8pt; }}

QFrame[class="warn"] {{
    background: rgba(242,99,92,26); border: 1px solid {C['red']}; border-radius: 10px;
}}
QFrame[class="warn"] QLabel {{ background: transparent; }}

QComboBox {{
    background: {C['bg']}; border: 1px solid {C['line']}; border-radius: 7px;
    padding: 8px 11px; padding-right: 28px; color: {C['text']};
}}
QComboBox:hover {{ border-color: {C['faint']}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{
    background: {C['surface2']}; border: 1px solid {C['line']};
    selection-background-color: {C['accent']}; selection-color: {C['on_accent']};
    padding: 4px;
}}
QComboBox QAbstractItemView::item {{ padding: 7px 10px; }}

QSlider {{ background: transparent; }}
QSlider::groove:horizontal {{
    height: 6px; background: {C['track']}; border-radius: 3px;
}}
QSlider::sub-page:horizontal {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 #F2635C, stop:0.4 #F59340, stop:0.6 #E8B33C,
        stop:0.8 #8FD455, stop:1 #3ED9A4);
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    width: 16px; height: 16px; margin: -5px 0; border-radius: 8px;
    background: {C['text']}; border: 2px solid {C['accent']};
}}
QSlider::handle:horizontal:hover {{
    background: {C['accent_hi']}; border-color: {C['accent_hi']};
}}

QPushButton[class="primary"] {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 {C['accent']}, stop:1 {C['accent2']});
    color: {C['on_accent']}; border: none; border-radius: 9px;
    font-weight: 700; font-size: 11pt; padding: 13px 20px;
}}
QPushButton[class="primary"]:hover {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 {C['accent2']}, stop:1 {C['accent_hi']});
}}
QPushButton[class="primary"]:disabled {{ background: {C['track']}; color: {C['faint']}; }}
QPushButton[class="ghost"] {{
    background: transparent; border: 1px solid {C['line']}; border-radius: 7px;
    color: {C['muted']}; padding: 8px 14px; font-size: 9.5pt;
}}
QPushButton[class="ghost"]:hover {{
    border-color: {C['accent']}; color: {C['text']}; background: {C['surface2']};
}}
QPushButton[class="ghost"]:disabled {{ color: {C['faint']}; border-color: {C['track']}; }}
QPushButton[class="mini"] {{
    background: transparent; border: 1px solid {C['line']}; border-radius: 6px;
    color: {C['muted']}; padding: 4px 11px; font-size: 8.5pt;
}}
QPushButton[class="mini"]:hover {{
    border-color: {C['accent']}; color: {C['text']}; background: {C['surface2']};
}}
QPushButton[class="chip"] {{
    background: {C['bg']}; border: 1px solid {C['line']}; border-radius: 7px;
    color: {C['text']}; padding: 9px 10px; font-size: 9pt;
}}
QPushButton[class="chip"]:hover {{ border-color: {C['mint']}; background: {C['surface2']}; }}

QTableWidget {{
    background: {C['surface']}; alternate-background-color: {C['row_alt']};
    border: 1px solid {C['line']}; border-radius: 10px; gridline-color: transparent;
    selection-background-color: rgba(232,179,60,55); selection-color: {C['text']};
}}
QTableWidget::item {{ padding: 5px 8px; border: none; }}
QHeaderView::section {{
    background: {C['surface2']}; color: {C['muted']}; border: none;
    border-bottom: 1px solid {C['line']}; padding: 9px 8px;
    font-weight: 600; font-size: 9pt;
}}
QHeaderView::section:hover {{ color: {C['text']}; }}
QTableCornerButton::section {{ background: {C['surface2']}; border: none; }}

QProgressBar {{ background: {C['track']}; border: none; border-radius: 5px; height: 10px; }}
QProgressBar::chunk {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
        stop:0 {C['violet']}, stop:1 {C['mint']});
    border-radius: 5px;
}}
QProgressBar[class="busy"]::chunk {{ background: {C['accent']}; border-radius: 2px; }}

QFrame[class="thumb"] {{
    background: {C['surface']}; border: 1px solid {C['line']}; border-radius: 12px;
}}
QFrame[class="thumb"]:hover {{ border: 1px solid {C['accent']}; }}
QFrame[class="thumb"] QLabel {{ background: transparent; }}

QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: {C['bg']}; width: 11px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {C['line']}; border-radius: 5px; min-height: 34px; }}
QScrollBar::handle:vertical:hover {{ background: {C['accent']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ background: {C['bg']}; height: 11px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {C['line']}; border-radius: 5px; min-width: 34px; }}
QScrollBar::handle:horizontal:hover {{ background: {C['accent']}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; }}

QStatusBar {{
    background: {C['surface']}; border-top: 1px solid {C['line']};
    color: {C['lime']}; font-size: 11pt;
}}
QDialog {{ background: {C['bg']}; }}
QMessageBox {{ background: {C['surface']}; }}
QMessageBox QPushButton {{
    background: {C['surface2']}; border: 1px solid {C['line']};
    border-radius: 6px; color: {C['text']}; padding: 7px 18px; min-width: 72px;
}}
QMessageBox QPushButton:hover {{ border-color: {C['accent']}; }}
"""


class Gauge(QWidget):

    def __init__(self):
        super().__init__()
        self._value = 0.0
        self._anim = None
        self.setMinimumSize(300, 246)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)

    def animate_to(self, target, duration=400):
        if self._anim is not None:
            self._anim.stop()
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(duration)
        self._anim.setStartValue(self._value)
        self._anim.setEndValue(float(max(0.0, min(10.0, target))))
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._step)
        self._anim.start()

    def _step(self, v):
        self._value = float(v)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h - 58.0
        r = min(w / 2.0 - 44, h - 92)
        if r < 30:
            p.end()
            return
        rect = QRectF(cx - r, cy - r, 2 * r, 2 * r)
        frac = self._value / 10.0

        p.setPen(QPen(qcol(C['track']), 12, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(rect, 180 * 16, -180 * 16)

        steps = 80
        for i in range(int(steps * frac)):
            p.setPen(QPen(arc_color((i + 0.5) / steps), 12, Qt.SolidLine, Qt.FlatCap))
            start = 180.0 - 180.0 * i / steps
            p.drawArc(rect, int(start * 16), int(-180.0 / steps * 16 - 10))

        if frac > 0.001:
            a = math.radians(180.0 - 180.0 * frac)
            tip = QPointF(cx + math.cos(a) * r, cy - math.sin(a) * r)
            p.setPen(QPen(qcol(C['surface']), 3))
            p.setBrush(qcol(band(self._value)[1]))
            p.drawEllipse(tip, 7.0, 7.0)

        p.setFont(QFont('Segoe UI', 8))
        for i in range(11):
            a = math.radians(180.0 - 18.0 * i)
            p.setPen(QPen(qcol(C['faint']), 1.4))
            p.drawLine(QPointF(cx + math.cos(a) * (r + 10), cy - math.sin(a) * (r + 10)),
                       QPointF(cx + math.cos(a) * (r + 16), cy - math.sin(a) * (r + 16)))
            if i % 2 == 0:
                p.setPen(qcol(C['muted']))
                tx = cx + math.cos(a) * (r + 27)
                ty = cy - math.sin(a) * (r + 27)
                p.drawText(QRectF(tx - 12, ty - 8, 24, 16), Qt.AlignCenter, str(i))

        a = math.radians(180.0 - 180.0 * frac)
        p.setPen(QPen(qcol(C['text'], 235), 3, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(cx, cy),
                   QPointF(cx + math.cos(a) * (r - 20), cy - math.sin(a) * (r - 20)))
        p.setPen(QPen(qcol(C['line']), 2))
        p.setBrush(qcol(C['surface2']))
        p.drawEllipse(QPointF(cx, cy), 6.5, 6.5)

        mono = QFont('Consolas', 28, QFont.Bold)
        mono.setStyleHint(QFont.Monospace)
        p.setFont(mono)
        p.setPen(qcol(band(self._value)[1]))
        p.drawText(QRectF(cx - 120, cy + 6, 240, 40), Qt.AlignCenter, f'{self._value:.3f}')
        p.setFont(QFont('Segoe UI', 8))
        p.setPen(qcol(C['faint']))
        p.drawText(QRectF(cx - 60, cy + 44, 120, 14), Qt.AlignCenter, 'из 10 баллов')
        p.end()


class ChartDialog(QDialog):

    def __init__(self, title, pixmap, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.resize(1100, 760)
        self._src = pixmap
        self._fit = True
        self._zoom = 1.0

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        top = QHBoxLayout()
        lbl = QLabel(title)
        lbl.setProperty('class', 'title')
        top.addWidget(lbl)
        top.addStretch()
        self.btn_one = btn('100%', 'mini', lambda: self._set_mode(True))
        top.addWidget(self.btn_one)
        top.addWidget(btn('−', 'mini', lambda: self._step_zoom(0.8)))
        top.addWidget(btn('+', 'mini', lambda: self._step_zoom(1.25)))
        top.addWidget(btn('Закрыть (Esc)', 'ghost', self.reject))
        lay.addLayout(top)

        self.scroll = QScrollArea()
        self.scroll.setAlignment(Qt.AlignCenter)
        self.view = QLabel()
        self.view.setAlignment(Qt.AlignCenter)
        self.scroll.setWidget(self.view)
        lay.addWidget(self.scroll, 1)

        self.note = QLabel(f'{pixmap.width()}×{pixmap.height()} px')
        self.note.setProperty('class', 'hint')
        self.note.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.note)

        self._set_mode(True)

    def _set_mode(self, fit):
        self._fit = fit
        self.btn_one.setStyleSheet(f"color: {C['text'] if not fit else C['muted']};")
        self._render()

    def _step_zoom(self, k):
        self._fit = False
        self._zoom = max(0.2, min(4.0, self._zoom * k))
        self.btn_one.setStyleSheet(f"color: {C['text']};")
        self._render()

    def _render(self):
        if self._src is None or self._src.isNull():
            return
        if self._fit:
            w = max(100, self.scroll.viewport().width() - 12)
            h = max(100, self.scroll.viewport().height() - 12)
            pm = self._src.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self._zoom = pm.width() / max(1, self._src.width())
        else:
            pm = self._src.scaledToWidth(int(self._src.width() * self._zoom),
                                         Qt.SmoothTransformation)
        self.view.setPixmap(pm)
        self.view.resize(pm.size())
        self.note.setText(f'{self._src.width()}×{self._src.height()} px · '
                          f'масштаб {self._zoom * 100:.0f}%')

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self._fit:
            self._render()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.reject()
        else:
            super().keyPressEvent(e)


class ChartThumb(QFrame):

    def __init__(self, title, filename, script, parent=None):
        super().__init__(parent)
        self.title = title
        self.filename = filename
        self.script = script
        self.setProperty('class', 'thumb')
        self.setCursor(Qt.PointingHandCursor)
        self._src = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 10)
        lay.setSpacing(8)

        head = QHBoxLayout()
        t = QLabel(title)
        t.setProperty('class', 'title')
        head.addWidget(t)
        head.addStretch()
        head.addWidget(btn('Открыть', 'mini'))
        lay.addLayout(head)

        self.image = QLabel()
        self.image.setAlignment(Qt.AlignCenter)
        self.image.setFixedHeight(250)
        self.image.setMinimumWidth(320)
        lay.addWidget(self.image)

        self.note = QLabel('')
        self.note.setProperty('class', 'hint')
        lay.addWidget(self.note)

        self.load()

    def load(self):
        path = os.path.join(CURRENT_DIR, self.filename)
        if os.path.exists(path):
            pm = QPixmap(path)
            if not pm.isNull():
                self._src = pm
                self.image.setText('')
                self.image.setStyleSheet('')
                self._rescale()
                self.note.setText(f'{self.filename} · {pm.width()}×{pm.height()} px · '
                                  f'создан: {self.script}')
                return
        self.image.setText(f'Файл {self.filename} не найден.\nСоздайте его: python {self.script}')
        self.image.setStyleSheet(f"color: {C['faint']}; font-size: 10pt;")
        self.note.setText('')

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._rescale()

    def _rescale(self):
        if self._src is None or self._src.isNull():
            return
        w = max(120, self.image.width() - 4)
        h = self.image.height() - 4
        pm = self._src.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.image.setPixmap(pm)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self._src is not None:
            ChartDialog(self.title, self._src, self.window()).exec()
        else:
            super().mousePressEvent(e)


def card(title=None, subtitle=None):
    frame = QFrame()
    frame.setProperty('class', 'card')
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(18, 15, 18, 15)
    lay.setSpacing(11)
    if title:
        row = QHBoxLayout()
        t = QLabel(title)
        t.setProperty('class', 'title')
        row.addWidget(t)
        row.addStretch()
        lay.addLayout(row)
        frame.title_row = row
    if subtitle:
        s = QLabel(subtitle)
        s.setProperty('class', 'muted')
        s.setWordWrap(True)
        lay.addWidget(s)
    return frame, lay


def btn(text, kind='ghost', handler=None):
    b = QPushButton(text)
    b.setProperty('class', kind)
    b.setCursor(Qt.PointingHandCursor)
    if handler:
        b.clicked.connect(handler)
    return b


def metric(name, value, color, note=''):
    frame = QFrame()
    frame.setProperty('class', 'metric')
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(15, 13, 15, 13)
    lay.setSpacing(3)
    n = QLabel(name)
    n.setProperty('class', 'mname')
    v = QLabel(value)
    v.setProperty('class', 'mval')
    v.setStyleSheet(f'color: {color};')
    d = QLabel(note)
    d.setProperty('class', 'mnote')
    lay.addWidget(n)
    lay.addWidget(v)
    lay.addWidget(d)
    return frame


def slider_holder(slider):
    w = QWidget()
    h = QHBoxLayout(w)
    h.setContentsMargins(10, 5, 10, 5)
    h.setSpacing(0)
    h.addWidget(slider)
    return w


class PredictPage(QWidget):
    def __init__(self, data, main_window):
        super().__init__()
        self.data = data
        self.main_window = main_window
        self.score = None

        root = QHBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(16)

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setFixedWidth(452)
        lw = QWidget()
        left = QVBoxLayout(lw)
        left.setContentsMargins(0, 0, 8, 0)
        left.setSpacing(12)
        left_scroll.setWidget(lw)
        root.addWidget(left_scroll)

        self.warn = QFrame()
        self.warn.setProperty('class', 'warn')
        wl = QVBoxLayout(self.warn)
        wl.setContentsMargins(14, 12, 14, 12)
        wt = QLabel('Модель не загружена')
        wt.setStyleSheet(f"color: {C['red']}; font-weight: 700;")
        wd = QLabel('Запустите trainmodel.py — он создаст happiness_model.joblib, '
                    'happiness_scaler.joblib и happiness_features.joblib.')
        wd.setWordWrap(True)
        wl.addWidget(wt)
        wl.addWidget(wd)
        left.addWidget(self.warn)
        self.warn.setVisible(not data.ready)

        params, pl = card('Параметры страны',
                          'Прогноз пересчитывается автоматически при изменении значений.')
        reset_btn = btn('Сброс', 'mini', self.reset)
        reset_btn.setToolTip('Вернуть медианные значения датасета')
        params.title_row.addWidget(reset_btn)
        left.addWidget(params)

        defaults = {}
        for f in FEATURES:
            if data.df is not None and f in data.df.columns:
                defaults[f] = float(data.df[f].median())
            else:
                defaults[f] = 0.5

        self.spins, self.sliders = {}, {}
        for f, (label, maximum) in FEATURES.items():
            top = QHBoxLayout()
            names = QVBoxLayout()
            names.setSpacing(0)
            ru = QLabel(label)
            ru.setProperty('class', 'field')
            en = QLabel(f)
            en.setProperty('class', 'en')
            names.addWidget(ru)
            names.addWidget(en)
            top.addLayout(names)
            top.addStretch()
            spin = QDoubleSpinBox()
            spin.setDecimals(3)
            spin.setSingleStep(0.01)
            spin.setRange(0.0, maximum)
            spin.setValue(defaults[f])
            spin.setButtonSymbols(QAbstractSpinBox.NoButtons)
            spin.setFixedWidth(110)
            spin.setAlignment(Qt.AlignRight)
            top.addWidget(spin)
            pl.addLayout(top)

            sl = QSlider(Qt.Horizontal)
            sl.setRange(0, int(maximum * 1000))
            sl.setValue(int(defaults[f] * 1000))
            pl.addWidget(slider_holder(sl))

            self.spins[f] = spin
            self.sliders[f] = sl
            spin.valueChanged.connect(lambda v, k=f: self._spin(k, v))
            sl.valueChanged.connect(lambda v, k=f: self._slide(k, v))

        rl = QLabel('Регион')
        rl.setProperty('class', 'field')
        pl.addWidget(rl)
        self.region = QComboBox()
        self.region.addItem('Не указан')
        for r in data.regions:
            self.region.addItem(r)
        self.region.currentIndexChanged.connect(lambda: self.recalc())
        pl.addWidget(self.region)

        pr = QLabel('Быстрые примеры')
        pr.setProperty('class', 'field')
        pl.addWidget(pr)
        grid = QHBoxLayout()
        grid.setSpacing(8)
        for name in PRESETS:
            grid.addWidget(btn(name, 'chip', lambda _, n=name: self.preset(n)))
        grid.addWidget(btn('Случайно', 'chip', self.randomize))
        pl.addLayout(grid)

        self.calc = btn('Рассчитать прогноз', 'primary', self.commit)
        self.calc.setEnabled(data.ready)
        left.addWidget(self.calc)
        left.addStretch()

        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        rw = QWidget()
        right = QVBoxLayout(rw)
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(12)
        right_scroll.setWidget(rw)
        root.addWidget(right_scroll, 1)

        res, rl2 = card('Прогноз индекса счастья')
        live = QLabel('● пересчёт в реальном времени')
        live.setProperty('class', 'live')
        res.title_row.addWidget(live)
        res.title_row.addWidget(btn('Копировать', 'mini', self.copy))
        right.addWidget(res)
        self.gauge = Gauge()
        rl2.addWidget(self.gauge)

        row = QHBoxLayout()
        self.chip = QLabel('—')
        self.chip.setAlignment(Qt.AlignCenter)
        self.delta = QLabel('')
        self.delta.setProperty('class', 'muted')
        row.addStretch()
        row.addWidget(self.chip)
        row.addWidget(self.delta)
        row.addStretch()
        rl2.addLayout(row)

        info, il = card('О целевой переменной',
                        'Happiness_Score — непрерывный показатель от 0 до 10 по шкале Кантрила '
                        '(опросы Gallup World Poll). Модель предсказывает его по шести '
                        'социально-экономическим факторам и региону.')
        right.addWidget(info)
        self.note = QLabel('')
        self.note.setProperty('class', 'muted')
        self.note.setWordWrap(True)
        il.addWidget(self.note)
        right.addStretch()

        self.recalc(duration=800)

    def _spin(self, f, v):
        s = self.sliders[f]
        iv = int(round(v * 1000))
        if s.value() != iv:
            s.blockSignals(True)
            s.setValue(iv)
            s.blockSignals(False)
        self.recalc()

    def _slide(self, f, v):
        sp = self.spins[f]
        if abs(sp.value() - v / 1000.0) > 1e-9:
            sp.blockSignals(True)
            sp.setValue(v / 1000.0)
            sp.blockSignals(False)
        self.recalc()

    def values(self):
        return {f: float(self.spins[f].value()) for f in FEATURES}

    def fill(self, values, region):
        ws = list(self.spins.values()) + list(self.sliders.values()) + [self.region]
        for w in ws:
            w.blockSignals(True)
        for f, v in values.items():
            self.spins[f].setValue(float(v))
            self.sliders[f].setValue(int(round(float(v) * 1000)))
        idx = self.region.findText(region) if region else 0
        self.region.setCurrentIndex(max(0, idx))
        for w in ws:
            w.blockSignals(False)
        self.recalc()

    def recalc(self, duration=220):
        if not self.data.ready:
            return
        try:
            self.score = self.data.predict(self.values(), self.region.currentText())
        except Exception as e:
            self.main_window.status('Ошибка прогнозирования: ' + str(e))
            return
        self.gauge.animate_to(self.score, duration)
        name, color = band(self.score)
        self.chip.setText(name)
        self.chip.setStyleSheet(
            f'background: {color}; color: {C["on_band"]}; border-radius: 11px; '
            f'padding: 5px 15px; font-weight: 700; font-size: 11px;')
        d = self.score - self.data.world_mean
        sign = '+' if d >= 0 else '−'
        dc = C['mint'] if d >= 0 else C['red']
        self.delta.setText(f'<span style="color:{dc};font-weight:700;">{sign}{abs(d):.2f}</span>'
                           f' к среднему по миру ({self.data.world_mean:.2f})')
        vals = self.values()
        top = sorted(vals.items(), key=lambda kv: -kv[1] / FEATURES[kv[0]][1])[:2]
        names = ' и '.join(FEATURES[k][0].lower() for k, _ in top)
        self.note.setText(f'Наибольшие относительные значения среди введённых факторов: {names}. '
                          f'Все показатели нормированы авторами отчёта и сравнимы между странами.')

    def commit(self):
        self.recalc(duration=600)
        if self.score is not None:
            self.main_window.status(f'Прогноз: {self.score:.3f} из 10 · {band(self.score)[0]}')

    def copy(self):
        if self.score is None:
            return
        vals = ', '.join(f'{FEATURES[f][0]}: {v:.3f}' for f, v in self.values().items())
        QApplication.clipboard().setText(
            f'Индекс счастья: {self.score:.3f} из 10 ({band(self.score)[0]}). '
            f'Регион: {self.region.currentText()}. Факторы: {vals}.')
        self.main_window.status('Результат скопирован в буфер обмена')

    def preset(self, name):
        values, region = PRESETS[name]
        self.fill(values, region)
        self.main_window.status('Загружен пример: ' + name)

    def randomize(self):
        vals = {}
        for f, (_, maximum) in FEATURES.items():
            if self.data.df is not None and f in self.data.df.columns:
                lo, hi = float(self.data.df[f].min()), float(self.data.df[f].max())
            else:
                lo, hi = 0.0, maximum * 0.8
            vals[f] = round(random.uniform(lo, hi), 3)
        self.fill(vals, random.choice([None] + self.data.regions))
        self.main_window.status('Сгенерированы случайные значения')

    def reset(self):
        vals = {}
        for f in FEATURES:
            if self.data.df is not None and f in self.data.df.columns:
                vals[f] = float(self.data.df[f].median())
            else:
                vals[f] = 0.5
        self.fill(vals, None)
        self.main_window.status('Значения сброшены к медианам датасета')


class DataPage(QWidget):
    def __init__(self, data, main_window):
        super().__init__()
        self.data = data
        self.main_window = main_window
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(12)

        if data.df is None:
            c, cl = card('Данные не найдены')
            cl.addWidget(QLabel('Файл worldhappiness.csv отсутствует. '
                                'Запустите preprocessing/preprocessing.py.'))
            lay.addWidget(c)
            lay.addStretch()
            return

        top, tl = card('World Happiness Report · 2015–2019',
                       f'{len(data.df)} записей · 6 числовых факторов · '
                       f'регион закодирован методом One-Hot Encoding')
        lay.addWidget(top)

        tools = QHBoxLayout()
        tools.setSpacing(10)
        tools.addWidget(QLabel('Год:'))
        self.year = QComboBox()
        self.year.addItem('Все')
        for y in sorted(data.df['Year'].unique()):
            self.year.addItem(str(int(y)))
        tools.addWidget(self.year)
        tools.addWidget(QLabel('Регион:'))
        self.reg = QComboBox()
        self.reg.addItem('Все')
        self.reg.addItem('—')
        for r in data.regions:
            self.reg.addItem(r)
        tools.addWidget(self.reg)
        tools.addWidget(btn('Сбросить фильтры', 'ghost', self.clear_filters))
        tools.addStretch()
        self.count = QLabel('')
        self.count.setProperty('class', 'muted')
        tools.addWidget(self.count)
        tl.addLayout(tools)

        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels(
            ['Год', 'Регион', 'Индекс счастья'] + [FEATURES[f][0] for f in FEATURES])
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setSortingEnabled(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(32)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.Interactive)
        hh.setStretchLastSection(True)
        self.table.setColumnWidth(0, 64)
        self.table.setColumnWidth(1, 230)
        self.table.setColumnWidth(2, 130)
        self.table.doubleClicked.connect(self._open)
        lay.addWidget(self.table, 1)

        hint = QLabel('Двойной клик по строке — подставить значения в форму прогноза. '
                      'Клик по заголовку — сортировка.')
        hint.setProperty('class', 'hint')
        lay.addWidget(hint)

        self.year.currentIndexChanged.connect(self.refresh)
        self.reg.currentIndexChanged.connect(self.refresh)
        self.refresh()
        self.table.sortByColumn(2, Qt.DescendingOrder)

    def region_of(self, row):
        for name in self.data.feature_names:
            if name.startswith('Region_') and bool(row[name]):
                return name[7:]
        return '—'

    def refresh(self):
        y, r = self.year.currentText(), self.reg.currentText()
        rows = []
        for _, row in self.data.df.iterrows():
            reg = self.region_of(row)
            if y != 'Все' and str(int(row['Year'])) != y:
                continue
            if r != 'Все' and reg != r:
                continue
            rows.append((row, reg))

        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(rows))
        mono = QFont('Consolas', 9, QFont.Bold)
        mono.setStyleHint(QFont.Monospace)
        for i, (row, reg) in enumerate(rows):
            yi = QTableWidgetItem()
            yi.setData(Qt.DisplayRole, int(row['Year']))
            self.table.setItem(i, 0, yi)
            self.table.setItem(i, 1, QTableWidgetItem(reg))
            data_vals = [row['Happiness_Score']] + [row[f] for f in FEATURES]
            for j, value in enumerate(data_vals, start=2):
                item = QTableWidgetItem()
                item.setData(Qt.DisplayRole, round(float(value), 3))
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                if j == 2:
                    item.setForeground(qcol(band(float(value))[1]))
                    item.setFont(mono)
                self.table.setItem(i, j, item)
        self.table.setSortingEnabled(True)
        self.count.setText(f'Показано {len(rows)} из {len(self.data.df)}')

    def clear_filters(self):
        for w in (self.year, self.reg):
            w.blockSignals(True)
            w.setCurrentIndex(0)
            w.blockSignals(False)
        self.refresh()
        self.main_window.status('Фильтры сброшены')

    def _open(self, index):
        reg = self.table.item(index.row(), 1).text()
        vals = {f: float(self.table.item(index.row(), j).text())
                for j, f in enumerate(FEATURES, start=3)}
        self.main_window.open_predict(vals, None if reg == '—' else reg)
        self.main_window.status('Значения подставлены в форму прогноза')


class ChartsPage(QWidget):

    def __init__(self, data, main_window):
        super().__init__()
        self.data = data
        self.main_window = main_window
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(12)

        top, tl = card('Графики аналитического пайплайна',
                       'Все четыре графика создаются скриптами eda.py и trainmodel.py '
                       'и используются в пояснительной записке. Клик по карточке — '
                       'полноэкранный просмотр с масштабированием.')
        lay.addWidget(top)

        grid = QGridLayout()
        grid.setSpacing(14)
        items = list(CHARTS.items())
        for i, (title, (filename, script)) in enumerate(items):
            thumb = ChartThumb(title, filename, script)
            grid.addWidget(thumb, i // 2, i % 2)
        grid.setRowStretch(2, 1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        lay.addLayout(grid)


class CompareWorker(QThread):
    done = Signal(list)
    fail = Signal(str)

    def __init__(self, xtr, ytr, xte, yte):
        super().__init__()
        self.xtr, self.ytr, self.xte, self.yte = xtr, ytr, xte, yte

    def run(self):
        try:
            models = {
                'Linear Regression': LinearRegression(),
                'Ridge Regression': Ridge(alpha=1.0),
                'Lasso Regression': Lasso(alpha=0.05),
                'ElasticNet': ElasticNet(alpha=0.05, l1_ratio=0.5, random_state=42),
                'Random Forest': RandomForestRegressor(n_estimators=100, max_depth=5,
                                                       random_state=42),
            }
            rows = []
            for name, model in models.items():
                model.fit(self.xtr, self.ytr)
                pred = model.predict(self.xte)
                rows.append({
                    'name': name,
                    'mae': float(mean_absolute_error(self.yte, pred)),
                    'r2': float(r2_score(self.yte, pred)),
                    'rmse': float(np.sqrt(mean_squared_error(self.yte, pred))),
                })
            self.done.emit(rows)
        except Exception as e:
            self.fail.emit(str(e))


class ModelsPage(QWidget):
    def __init__(self, data, main_window):
        super().__init__()
        self.data = data
        self.main_window = main_window
        self._worker = None

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)
        wrap = QWidget()
        lay = QVBoxLayout(wrap)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(12)
        scroll.setWidget(wrap)

        cards = QHBoxLayout()
        cards.setSpacing(12)
        m = data.metrics
        if m:
            cards.addWidget(metric('MAE · тестовая выборка', f"{m['mae']:.4f}", C['accent'],
                                   'средняя абсолютная ошибка'))
            cards.addWidget(metric('R² · тестовая выборка', f"{m['r2']:.4f}", C['mint'],
                                   'доля объяснённой дисперсии'))
            cards.addWidget(metric('RMSE · тестовая выборка', f"{m['rmse']:.4f}", C['blue'],
                                   'корень из средней кв. ошибки'))
            cards.addWidget(metric('Алгоритм', data.model_name, C['violet'],
                                   f'{len(data.feature_names)} признаков'))
        else:
            c, cl = card('Модель недоступна')
            cl.addWidget(QLabel('Артефакты .joblib не найдены. Запустите trainmodel.py.'))
            cards.addWidget(c)
        lay.addLayout(cards)

        split, sl = card('Разделение выборки',
                         'Хронологический принцип: обучение на прошлых годах, проверка '
                         'на будущих — исключает утечку данных из будущего.')
        lay.addWidget(split)
        if data.df is not None:
            ntr = int((data.df['Year'] <= 2017).sum())
            nte = int((data.df['Year'] > 2017).sum())
            sr = QHBoxLayout()
            sr.setSpacing(12)
            sr.addWidget(metric('Обучение · 2015–2017', str(ntr), C['blue'], 'записей'))
            sr.addWidget(metric('Тест · 2018–2019', str(nte), C['orange'], 'записей'))
            sr.addWidget(metric('Всего', str(len(data.df)), C['text'], 'записей за 5 лет'))
            sl.addLayout(sr)

        cmp_card, cl = card('Сравнение регрессионных моделей',
                            'Обучение пяти алгоритмов с параметрами из trainmodel.py '
                            'на той же хронологической выборке.')
        self.run_btn = btn('Обучить и сравнить', 'primary', self.start_compare)
        self.run_btn.setEnabled(data.df is not None)
        cmp_card.title_row.addWidget(self.run_btn)
        lay.addWidget(cmp_card)

        self.busy = QProgressBar()
        self.busy.setProperty('class', 'busy')
        self.busy.setRange(0, 0)
        self.busy.setTextVisible(False)
        self.busy.setFixedHeight(5)
        self.busy.setVisible(False)
        cl.addWidget(self.busy)

        self.cmp_table = QTableWidget(0, 4)
        self.cmp_table.setHorizontalHeaderLabels(['Модель', 'MAE ↓', 'R² ↑', 'RMSE ↓'])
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
        self.cmp_note = QLabel('')
        self.cmp_note.setProperty('class', 'hint')
        self.cmp_note.setWordWrap(True)
        cl.addWidget(self.cmp_note)

        imp, il = card('Вклад признаков в прогноз',
                       'Нормированная важность для древесных моделей либо модули '
                       'коэффициентов для линейных.')
        lay.addWidget(imp)
        pairs = data.importances()
        if pairs:
            for i, (name, value) in enumerate(pairs):
                row = QHBoxLayout()
                row.setSpacing(12)
                label = FEATURES.get(name, (name.replace('Region_', 'Регион: '), 0))[0]
                lb = QLabel(label)
                lb.setFixedWidth(240)
                lb.setStyleSheet(f"color: {C['text'] if i == 0 else C['muted']};"
                                 f"{'font-weight: 700;' if i == 0 else ''}")
                bar = QProgressBar()
                bar.setRange(0, 1000)
                bar.setValue(int(value / pairs[0][1] * 1000))
                bar.setTextVisible(False)
                bar.setFixedHeight(10)
                if i == 0:
                    bar.setStyleSheet(f"QProgressBar::chunk {{ background: {C['accent']}; "
                                      f"border-radius: 5px; }}")
                val = QLabel(f'{value * 100:.1f}%')
                val.setFixedWidth(60)
                val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                val.setStyleSheet(f"font-family: Consolas; color: {C['text']};")
                row.addWidget(lb)
                row.addWidget(bar, 1)
                row.addWidget(val)
                il.addLayout(row)
        else:
            il.addWidget(QLabel('Модель не загружена — важность признаков недоступна.'))

        pipe, pl = card('Пайплайн проекта')
        lay.addWidget(pipe)
        for line in ['preprocessing/preprocessing.py  →  worldhappiness.csv',
                     'preprocessing/eda.py  →  correlation_heatmap.png, scatter_plots.png',
                     'trainmodel/trainmodel.py  →  модель, скейлер, метрики, графики',
                     'trainmodel/app.py  →  десктопное приложение']:
            lb = QLabel(line)
            lb.setProperty('class', 'mono')
            pl.addWidget(lb)
        lay.addStretch()

    def start_compare(self):
        if self.data.df is None or (self._worker is not None and self._worker.isRunning()):
            return
        try:
            df = self.data.df
            train = df[df['Year'] <= 2017]
            test = df[df['Year'] > 2017]
            xtr, xte = train[self.data.feature_names], test[self.data.feature_names]
            scaler = self.data.scaler if self.data.scaler is not None else StandardScaler().fit(xtr)
            xtr_s, xte_s = scaler.transform(xtr), scaler.transform(xte)
            ytr = train['Happiness_Score'].values
            yte = test['Happiness_Score'].values
        except Exception as e:
            QMessageBox.critical(self, 'Ошибка подготовки данных', str(e))
            return
        self.run_btn.setEnabled(False)
        self.busy.setVisible(True)
        self.cmp_note.setText('Обучение моделей в фоновом потоке…')
        self._worker = CompareWorker(xtr_s, ytr, xte_s, yte)
        self._worker.done.connect(self._on_done)
        self._worker.fail.connect(self._on_fail)
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _on_done(self, rows):
        self.busy.setVisible(False)
        self.run_btn.setEnabled(True)
        self.run_btn.setText('Пересчитать сравнение')
        best = min(range(len(rows)), key=lambda i: rows[i]['mae'])
        mono = QFont('Consolas', 9)
        mono.setStyleHint(QFont.Monospace)
        self.cmp_table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            items = [QTableWidgetItem(('★ ' if i == best else '') + r['name']),
                     QTableWidgetItem(f"{r['mae']:.4f}"),
                     QTableWidgetItem(f"{r['r2']:.4f}"),
                     QTableWidgetItem(f"{r['rmse']:.4f}")]
            for c, it in enumerate(items):
                if c > 0:
                    it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    it.setFont(mono)
                    it.setForeground(qcol(MODEL_HUES[i % len(MODEL_HUES)]))
                if i == best:
                    f = it.font()
                    f.setBold(True)
                    it.setFont(f)
                    it.setForeground(qcol(C['accent']))
                self.cmp_table.setItem(i, c, it)
            self.cmp_table.setRowHeight(i, 34)
        self.cmp_table.setVisible(True)
        self.cmp_note.setText(
            f"Лучшая модель: {rows[best]['name']} — MAE {rows[best]['mae']:.4f}, "
            f"R² {rows[best]['r2']:.4f}. Сохранённая в .joblib модель: {self.data.model_name}.")
        self.main_window.status('Сравнение моделей завершено')
        self._worker = None

    def _on_fail(self, msg):
        self.busy.setVisible(False)
        self.run_btn.setEnabled(True)
        self.cmp_note.setText('Ошибка: ' + msg)
        self.main_window.status('Ошибка при сравнении моделей')
        self._worker = None


class AppData:
    def __init__(self):
        self.model = None
        self.scaler = None
        self.feature_names = []
        self.df = None
        self.metrics = None
        self.world_mean = 5.385

        try:
            self.model = joblib.load(os.path.join(CURRENT_DIR, 'happiness_model.joblib'))
            self.scaler = joblib.load(os.path.join(CURRENT_DIR, 'happiness_scaler.joblib'))
            self.feature_names = joblib.load(os.path.join(CURRENT_DIR, 'happiness_features.joblib'))
        except Exception as e:
            print('Артефакты модели не загружены:', e)

        try:
            self.df = pd.read_csv(DATA_PATH)
            self.world_mean = float(self.df['Happiness_Score'].mean())
        except Exception as e:
            print('Данные не загружены:', e)

        if not self.feature_names:
            self.feature_names = list(FEATURES)
        self.regions = sorted(n[7:] for n in self.feature_names if n.startswith('Region_'))

        if self.ready and self.df is not None:
            try:
                test = self.df[self.df['Year'] > 2017]
                pred = self.model.predict(self.scaler.transform(test[self.feature_names]))
                y = test['Happiness_Score']
                self.metrics = {'mae': float(mean_absolute_error(y, pred)),
                                'r2': float(r2_score(y, pred)),
                                'rmse': float(np.sqrt(mean_squared_error(y, pred)))}
            except Exception as e:
                print('Метрики не рассчитаны:', e)

    @property
    def ready(self):
        return self.model is not None and self.scaler is not None

    @property
    def model_name(self):
        return type(self.model).__name__ if self.model else 'не загружена'

    def predict(self, values, region):
        row = dict(values)
        for name in self.feature_names:
            if name.startswith('Region_'):
                row[name] = 1.0 if name[7:] == region else 0.0
        frame = pd.DataFrame([row])[self.feature_names]
        return float(self.model.predict(self.scaler.transform(frame))[0])

    def importances(self):
        if self.model is None:
            return None
        if hasattr(self.model, 'feature_importances_'):
            raw = self.model.feature_importances_
        elif hasattr(self.model, 'coef_'):
            raw = abs(self.model.coef_)
        else:
            return None
        total = float(sum(raw))
        if total <= 0:
            return None
        pairs = sorted(zip(self.feature_names, [float(v) / total for v in raw]),
                       key=lambda x: -x[1])
        return pairs[:10]


class Window(QMainWindow):
    def __init__(self, data):
        super().__init__()
        self.data = data
        self.setWindowTitle('Happiness Predictor')
        self.resize(1240, 810)
        self.setMinimumSize(1080, 680)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame()
        header.setObjectName('Header')
        header.setFixedHeight(78)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(22, 12, 22, 12)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        tr = QHBoxLayout()
        tr.setSpacing(7)
        t1 = QLabel('Happiness')
        t1.setObjectName('Title')
        t2 = QLabel('Predictor')
        t2.setObjectName('TitleAccent')
        tr.addWidget(t1)
        tr.addWidget(t2)
        tr.addStretch()
        titles.addLayout(tr)
        sub = QLabel('Регрессионная модель · World Happiness Report 2015–2019')
        sub.setObjectName('Subtitle')
        titles.addWidget(sub)
        hl.addLayout(titles)
        hl.addStretch()
        chip = QLabel(f'{data.model_name} · {len(data.feature_names)} признаков · '
                      f'{len(data.df) if data.df is not None else 0} записей')
        chip.setObjectName('Chip')
        hl.addWidget(chip)
        root.addWidget(header)

        self.tabs = QTabWidget()
        self.predict_page = PredictPage(data, self)
        self.data_page = DataPage(data, self)
        self.charts_page = ChartsPage(data, self)
        self.models_page = ModelsPage(data, self)

        self.tabs.addTab(self.predict_page, 'Прогноз')
        self.tabs.addTab(self.data_page, 'Данные')
        self.tabs.addTab(self.charts_page, 'Графики')
        self.tabs.addTab(self.models_page, 'Модели')
        root.addWidget(self.tabs, 1)

        self.statusBar().showMessage(
            'Готово. Меняйте параметры — прогноз пересчитывается автоматически.'
            if data.ready else 'Модель не загружена: запустите trainmodel.py')

    def status(self, message):
        self.statusBar().showMessage(message, 8000)

    def open_predict(self, values, region):
        self.predict_page.fill(values, region)
        self.tabs.setCurrentIndex(0)

    def closeEvent(self, e):
        w = getattr(self.models_page, '_worker', None)
        if w is not None and w.isRunning():
            w.wait(2500)
        e.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    pal = QPalette()
    pal.setColor(QPalette.Window, qcol(C['bg']))
    pal.setColor(QPalette.WindowText, qcol(C['text']))
    pal.setColor(QPalette.Base, qcol(C['surface']))
    pal.setColor(QPalette.AlternateBase, qcol(C['row_alt']))
    pal.setColor(QPalette.Text, qcol(C['text']))
    pal.setColor(QPalette.Button, qcol(C['surface2']))
    pal.setColor(QPalette.ButtonText, qcol(C['text']))
    pal.setColor(QPalette.Highlight, qcol(C['accent']))
    pal.setColor(QPalette.HighlightedText, qcol(C['on_accent']))
    pal.setColor(QPalette.ToolTipBase, qcol(C['surface2']))
    pal.setColor(QPalette.ToolTipText, qcol(C['text']))
    pal.setColor(QPalette.PlaceholderText, qcol(C['faint']))
    app.setPalette(pal)
    app.setStyleSheet(QSS)

    window = Window(AppData())
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()