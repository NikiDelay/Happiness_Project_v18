# -*- coding: utf-8 -*-
"""
widgets.py — кастомные виджеты (логотип, «аврора», спидометр,
диаграмма) и UI-хелперы (карточки, кнопки, метрики).
"""

import math

from PySide6.QtCore import (
    Qt, Property, Signal, QRectF, QPointF, QPropertyAnimation,
    QEasingCurve, QSize,
)
from PySide6.QtGui import (
    QFont, QColor, QPainter, QPen, QBrush, QPixmap, QRadialGradient,
    QLinearGradient,
)
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QFrame, QVBoxLayout, QHBoxLayout,
    QSizePolicy, QToolTip, QGraphicsDropShadowEffect,
)

from app.theme import P, category_of, gauge_color, qcol, elide
from app.icons import make_icon


# ============================================================
# Логотип и анимированная «аврора» в шапке
# ============================================================
class SunMark(QWidget):
    def __init__(self, size=34, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = self.width()
        m = s / 2
        g = QRadialGradient(m, m, m)
        g.setColorAt(0, qcol("#B8E88A"))
        g.setColorAt(1, qcol(P["green"]))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawEllipse(QPointF(m, m), s * .26, s * .26)
        p.setPen(QPen(qcol(P["green"], 210), 2, Qt.SolidLine, Qt.RoundCap))
        for i in range(8):
            a = math.pi * 2 * i / 8 + math.pi / 8
            p.drawLine(QPointF(m + math.cos(a) * s * .36, m + math.sin(a) * s * .36),
                       QPointF(m + math.cos(a) * s * .47, m + math.sin(a) * s * .47))
        p.setPen(QPen(qcol(P["teal"], 200), 2, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(QRectF(s * .04, s * .04, s * .92, s * .92), 200 * 16, 90 * 16)
        p.end()


class AuroraHeader(QWidget):
    """Спокойная минималистичная шапка: ровный индиго-градиент,
    тонкая линия снизу, без анимаций и свечения."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(112)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(26, 14, 26, 14)
        left = QVBoxLayout()
        left.setSpacing(3)
        title = QLabel("Happiness <span style='color:#E8B33C'>Predictor</span>")
        title.setObjectName("HeaderTitle")
        sub = QLabel("Прогнозирование рейтинга счастья · машинное обучение на данных World Happiness Report")
        sub.setObjectName("HeaderSub")
        left.addWidget(title)
        left.addWidget(sub)
        lay.addLayout(left)
        lay.addStretch(1)
        chip = QLabel("World Happiness Report · 2015–2019")
        chip.setObjectName("HeaderChip")
        chip.setAlignment(Qt.AlignCenter)
        lay.addWidget(chip, 0, Qt.AlignVCenter)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        # градиент шапки — как на скрине: #10221F → #17302B → #1C3A33
        g = QLinearGradient(0, 0, w, h)
        g.setColorAt(0.0, qcol("#10221F"))
        g.setColorAt(0.55, qcol("#17302B"))
        g.setColorAt(1.0, qcol("#1C3A33"))
        p.fillRect(self.rect(), QBrush(g))
        # тонкая акцентная полоса слева (статичная)
        accent = QLinearGradient(0, 0, 0, h)
        accent.setColorAt(0, qcol(P["amber"], 90))
        accent.setColorAt(1, qcol(P["amber"], 0))
        p.fillRect(0, 0, 4, h, QBrush(accent))
        p.setPen(QPen(qcol(P["line"]), 1))
        p.drawLine(0, h - 1, w, h - 1)
        p.end()


# ============================================================
# Спидометр индекса счастья (0–10), анимируемая стрелка
# ============================================================
class GaugeWidget(QWidget):
    valueChanged = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._value = 0.0
        self._anim = None
        self.setMinimumSize(300, 236)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)

    def _get(self):
        return self._value

    def _set(self, v):
        self._value = float(max(0.0, min(10.0, v)))
        self.valueChanged.emit(self._value)
        self.update()

    value = Property(float, _get, _set, notify=valueChanged)

    def animate_to(self, target, duration=650):
        if self._anim is not None and self._anim.state() == QPropertyAnimation.Running:
            self._anim.stop()
        self._anim = QPropertyAnimation(self, b"value", self)
        self._anim.setDuration(duration)
        self._anim.setStartValue(self._value)
        self._anim.setEndValue(float(max(0.0, min(10.0, target))))
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.start()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx = w / 2.0
        cy = h - 30.0
        r = min(w / 2.0 - 48, h - 72)
        if r < 24:
            p.end()
            return
        arc = QRectF(cx - r, cy - r, 2 * r, 2 * r)
        f = self._value / 10.0

        p.setPen(QPen(qcol(P["track"]), 13, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(arc, 180 * 16, -180 * 16)

        n = 96
        filled = int(n * f)
        pen = QPen(Qt.NoPen)
        for i in range(filled):
            t = (i + 0.5) / n
            pen = QPen(gauge_color(t), 13, Qt.SolidLine, Qt.FlatCap)
            p.setPen(pen)
            a0 = 180.0 - 180.0 * i / n
            p.drawArc(arc, int(a0 * 16), int(-180.0 / n * 16 - 12))
        if filled > 0:
            a_end = math.radians(180.0 - 180.0 * f)
            tip = QPointF(cx + math.cos(a_end) * r, cy - math.sin(a_end) * r)
            cat_color = category_of(self._value)[1]
            p.setPen(QPen(qcol(P["surface"]), 3))
            p.setBrush(qcol(cat_color))
            p.drawEllipse(tip, 7.5, 7.5)

        p.setPen(QPen(qcol(P["faint"]), 1.4))
        fnt = QFont("Segoe UI", 8)
        p.setFont(fnt)
        for i in range(11):
            a = math.radians(180.0 - 18.0 * i)
            x1, y1 = cx + math.cos(a) * (r + 11), cy - math.sin(a) * (r + 11)
            x2, y2 = cx + math.cos(a) * (r + 17), cy - math.sin(a) * (r + 17)
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
            if i % 2 == 0:
                tx, ty = cx + math.cos(a) * (r + 29), cy - math.sin(a) * (r + 29)
                p.setPen(qcol(P["muted"]))
                p.drawText(QRectF(tx - 12, ty - 8, 24, 16), Qt.AlignCenter, str(i))
                p.setPen(QPen(qcol(P["faint"]), 1.4))

        a = math.radians(180.0 - 180.0 * f)
        p.setPen(QPen(qcol(P["text"], 235), 3, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(cx, cy), QPointF(cx + math.cos(a) * (r - 20), cy - math.sin(a) * (r - 20)))
        p.setPen(QPen(qcol(P["line"]), 2))
        p.setBrush(qcol(P["surface2"]))
        p.drawEllipse(QPointF(cx, cy), 6.5, 6.5)

        mono = QFont("Consolas", 27, QFont.Bold)
        mono.setStyleHint(QFont.Monospace)
        p.setFont(mono)
        p.setPen(qcol(category_of(self._value)[1]))
        p.drawText(QRectF(cx - 110, cy - r * 0.62, 220, 44), Qt.AlignCenter, f"{self._value:.3f}")
        p.setFont(QFont("Segoe UI", 9))
        p.setPen(qcol(P["muted"]))
        p.drawText(QRectF(cx - 60, cy - r * 0.62 + 42, 120, 16), Qt.AlignCenter, "из 10 баллов")
        p.end()


# ============================================================
# Горизонтальная диаграмма (важность признаков / метрики моделей)
# ============================================================
class BarChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows = []
        self._max = 1.0
        self._fmt = "{:.4f}"
        self._progress = 0.0
        self._hover = -1
        self._anim = None
        self.setMouseTracking(True)
        self.setMinimumHeight(40)

    def _get(self):
        return self._progress

    def _set(self, v):
        self._progress = float(v)
        self.update()

    progress = Property(float, _get, _set)

    def set_rows(self, rows, fmt="{:.4f}", animate=True):
        # rows: list of (label, value, color_hex, bold)
        self._rows = rows
        self._fmt = fmt
        self._max = max([abs(r[1]) for r in rows] + [1e-9])
        self.setMinimumHeight(len(rows) * 30 + 12)
        self._hover = -1
        if self._anim is not None and self._anim.state() == QPropertyAnimation.Running:
            self._anim.stop()
        if animate and rows:
            self._progress = 0.0
            self._anim = QPropertyAnimation(self, b"progress", self)
            self._anim.setDuration(750)
            self._anim.setStartValue(0.0)
            self._anim.setEndValue(1.0)
            self._anim.setEasingCurve(QEasingCurve.OutCubic)
            self._anim.start()
        else:
            self._progress = 1.0
            self.update()

    def _row_at(self, y):
        idx = int((y - 6) // 30)
        return idx if 0 <= idx < len(self._rows) else -1

    def mouseMoveEvent(self, e):
        idx = self._row_at(e.position().y())
        if idx != self._hover:
            self._hover = idx
            self.update()
        if idx >= 0:
            lbl, val, _, _ = self._rows[idx]
            QToolTip.showText(e.globalPosition().toPoint(), f"{lbl}: {self._fmt.format(val)}", self)

    def leaveEvent(self, _):
        self._hover = -1
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        label_w = int(min(210, w * 0.40))
        val_w = 78
        tx = label_w + 14
        tw = max(20, w - tx - val_w - 8)
        fnt = QFont("Segoe UI", 9)
        mono = QFont("Consolas", 9)
        mono.setStyleHint(QFont.Monospace)
        for i, (label, value, color, bold) in enumerate(self._rows):
            y = 6 + i * 30
            if i == self._hover:
                p.setPen(Qt.NoPen)
                p.setBrush(qcol(P["surface2"], 160))
                p.drawRoundedRect(QRectF(2, y - 2, w - 4, 28), 6, 6)
            f = QFont(fnt)
            f.setBold(bold)
            p.setFont(f)
            p.setPen(qcol(P["text"] if bold else P["muted"]))
            p.drawText(QRectF(6, y, label_w - 6, 26), Qt.AlignVCenter | Qt.AlignLeft,
                       elide(label, label_w - 10, f))
            p.setPen(Qt.NoPen)
            p.setBrush(qcol(P["track"]))
            p.drawRoundedRect(QRectF(tx, y + 8, tw, 10), 5, 5)
            frac = abs(value) / self._max * self._progress
            bw = max(0.0, min(tw, tw * frac))
            if bw > 1:
                g = QLinearGradient(tx, 0, tx + bw, 0)
                g.setColorAt(0, qcol(color, 200))
                g.setColorAt(1, QColor(color).lighter(135))
                p.setBrush(QBrush(g))
                p.drawRoundedRect(QRectF(tx, y + 8, bw, 10), 5, 5)
            p.setFont(mono)
            p.setPen(qcol(color if bold else P["text"]))
            p.drawText(QRectF(tx + tw + 8, y, val_w, 26),
                       Qt.AlignVCenter | Qt.AlignRight, self._fmt.format(value))
        p.end()


# ============================================================
# UI-хелперы
# ============================================================
def make_card(title=None, subtitle=None):
    """Создаёт карточку-контейнер; возвращает (frame, layout)."""
    frame = QFrame()
    frame.setProperty("class", "card")
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(18, 16, 18, 16)
    lay.setSpacing(10)
    if title:
        row = QHBoxLayout()
        t = QLabel(title)
        t.setProperty("class", "cardTitle")
        row.addWidget(t)
        row.addStretch(1)
        lay.addLayout(row)
        frame._title_row = row
    if subtitle:
        s = QLabel(subtitle)
        s.setProperty("class", "muted")
        s.setWordWrap(True)
        lay.addWidget(s)
    return frame, lay


def make_button(text, cls="ghost", icon=None, handler=None, tip=None):
    b = QPushButton(text)
    b.setProperty("class", cls)
    b.setCursor(Qt.PointingHandCursor)
    if icon:
        b.setIcon(make_icon(icon, P["onAccent"] if cls == "primary" else P["muted"]))
        b.setIconSize(QSize(16, 16))
    if handler:
        b.clicked.connect(handler)
    if tip:
        b.setToolTip(tip)
    return b


def metric_card(name, value, color, note=""):
    """Карточка метрики; возвращает (frame, QLabel со значением)."""
    frame = QFrame()
    frame.setProperty("class", "metric")
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(16, 14, 16, 14)
    lay.setSpacing(4)
    n = QLabel(name)
    n.setProperty("class", "metricName")
    v = QLabel(value)
    v.setProperty("class", "metricValue")
    v.setStyleSheet(f"color: {color};")
    note_l = QLabel(note)
    note_l.setProperty("class", "metricNote")
    lay.addWidget(n)
    lay.addWidget(v)
    lay.addWidget(note_l)
    return frame, v


def make_glow(color=P["amber"], alpha=150):
    """Мягкое свечение вокруг карточки результата."""
    glow = QGraphicsDropShadowEffect()
    glow.setBlurRadius(0)
    glow.setOffset(0, 0)
    glow.setColor(qcol(color, alpha))
    return glow
