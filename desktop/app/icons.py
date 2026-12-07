# -*- coding: utf-8 -*-
"""
icons.py — векторные иконки (рисуются QPainter, без внешних файлов)
и кастомная стрелка для выпадающих списков / заголовков таблиц.
"""

import math

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QIcon, QPixmap, QFont
from PySide6.QtWidgets import QStyle, QProxyStyle

from app.theme import P, qcol


def make_pixmap(name, color, size=18):
    """Создаёт QPixmap с векторной иконкой заданного цвета."""
    scale = 2
    pm = QPixmap(size * scale, size * scale)
    pm.setDevicePixelRatio(scale)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    # В текущем PySide6 (Qt6) QPainter на QPixmap с devicePixelRatio уже
    # работает в логических координатах. Дополнительный scale(2) даёт
    # итоговый 4x-масштаб: иконка уезжает вправо-вниз и обрезается.
    # Координаты ниже заданы в единицах size (0..size) — масштаб не нужен.
    c = QColor(color) if not isinstance(color, QColor) else color
    pen = QPen(c, 1.7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    s = size
    m = s / 2.0

    if name == "sun":
        p.drawEllipse(QPointF(m, m), s * 0.20, s * 0.20)
        for i in range(8):
            a = math.pi * 2 * i / 8
            x1, y1 = m + math.cos(a) * s * 0.32, m + math.sin(a) * s * 0.32
            x2, y2 = m + math.cos(a) * s * 0.44, m + math.sin(a) * s * 0.44
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
    elif name == "table":
        p.drawRoundedRect(QRectF(s * .16, s * .18, s * .68, s * .64), 2, 2)
        p.drawLine(QPointF(s * .16, s * .40), QPointF(s * .84, s * .40))
        p.drawLine(QPointF(s * .16, s * .60), QPointF(s * .84, s * .60))
        p.drawLine(QPointF(s * .46, s * .40), QPointF(s * .46, s * .82))
    elif name == "bars":
        p.drawLine(QPointF(s * .24, s * .80), QPointF(s * .24, s * .50))
        p.drawLine(QPointF(s * .50, s * .80), QPointF(s * .50, s * .26))
        p.drawLine(QPointF(s * .76, s * .80), QPointF(s * .76, s * .40))
        p.drawLine(QPointF(s * .14, s * .84), QPointF(s * .86, s * .84))
    elif name == "image":
        p.drawRoundedRect(QRectF(s * .14, s * .20, s * .72, s * .60), 2, 2)
        path = QPainterPath()
        path.moveTo(s * .20, s * .68)
        path.lineTo(s * .40, s * .46)
        path.lineTo(s * .55, s * .60)
        path.lineTo(s * .68, s * .48)
        path.lineTo(s * .80, s * .62)
        p.drawPath(path)
        p.setBrush(c)
        p.drawEllipse(QPointF(s * .62, s * .34), s * .045, s * .045)
    elif name == "info":
        p.drawEllipse(QPointF(m, m), s * .36, s * .36)
        p.drawLine(QPointF(m, s * .46), QPointF(m, s * .66))
        p.setBrush(c)
        p.drawEllipse(QPointF(m, s * .33), s * .035, s * .035)
    elif name == "help":
        # Круг с вопросительным знаком — иконка «Справка»
        p.drawEllipse(QPointF(m, m), s * .38, s * .38)
        f = QFont("Segoe UI", int(s * 0.62), QFont.Bold)
        f.setStyleHint(QFont.SansSerif)
        p.setFont(f)
        p.drawText(QRectF(0, s * .06, s, s * .82), Qt.AlignCenter, "?")
    elif name == "dice":
        p.drawRoundedRect(QRectF(s * .16, s * .16, s * .68, s * .68), 3, 3)
        p.setBrush(c)
        for x, y in ((.34, .34), (.5, .5), (.66, .66)):
            p.drawEllipse(QPointF(s * x, s * y), s * .05, s * .05)
    elif name == "refresh":
        p.drawArc(QRectF(s * .20, s * .20, s * .60, s * .60), 40 * 16, 290 * 16)
        path = QPainterPath()
        path.moveTo(s * .78, s * .18)
        path.lineTo(s * .80, s * .38)
        path.lineTo(s * .60, s * .34)
        p.drawPath(path)
    elif name == "download":
        p.drawLine(QPointF(m, s * .16), QPointF(m, s * .58))
        p.drawLine(QPointF(s * .32, s * .42), QPointF(m, s * .60))
        p.drawLine(QPointF(s * .68, s * .42), QPointF(m, s * .60))
        p.drawLine(QPointF(s * .20, s * .78), QPointF(s * .80, s * .78))
    elif name == "upload":
        p.drawLine(QPointF(m, s * .78), QPointF(m, s * .20))
        p.drawLine(QPointF(s * .32, s * .38), QPointF(m, s * .20))
        p.drawLine(QPointF(s * .68, s * .38), QPointF(m, s * .20))
        p.drawLine(QPointF(s * .20, s * .78), QPointF(s * .80, s * .78))
    elif name == "copy":
        p.drawRoundedRect(QRectF(s * .30, s * .30, s * .50, s * .52), 2, 2)
        p.drawRoundedRect(QRectF(s * .18, s * .16, s * .50, s * .52), 2, 2)
    elif name == "trash":
        p.drawLine(QPointF(s * .20, s * .30), QPointF(s * .80, s * .30))
        p.drawLine(QPointF(s * .40, s * .20), QPointF(s * .60, s * .20))
        p.drawRoundedRect(QRectF(s * .28, s * .34, s * .44, s * .48), 2, 2)
        p.drawLine(QPointF(s * .44, s * .44), QPointF(s * .44, s * .72))
        p.drawLine(QPointF(s * .56, s * .44), QPointF(s * .56, s * .72))
    elif name == "play":
        path = QPainterPath()
        path.moveTo(s * .32, s * .22)
        path.lineTo(s * .78, m)
        path.lineTo(s * .32, s * .78)
        path.closeSubpath()
        p.setBrush(c)
        p.drawPath(path)
    elif name == "search":
        p.drawEllipse(QPointF(s * .42, s * .42), s * .22, s * .22)
        p.drawLine(QPointF(s * .58, s * .58), QPointF(s * .80, s * .80))
    elif name == "folder":
        path = QPainterPath()
        path.moveTo(s * .14, s * .30)
        path.lineTo(s * .40, s * .30)
        path.lineTo(s * .48, s * .40)
        path.lineTo(s * .86, s * .40)
        path.lineTo(s * .86, s * .78)
        path.lineTo(s * .14, s * .78)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "x":
        p.drawLine(QPointF(s * .28, s * .28), QPointF(s * .72, s * .72))
        p.drawLine(QPointF(s * .72, s * .28), QPointF(s * .28, s * .72))
    p.end()
    return pm


def make_icon(name, color, size=18):
    return QIcon(make_pixmap(name, color, size))


class ArrowStyle(QProxyStyle):
    """Кастомные стрелки для ComboBox и заголовков таблиц."""

    def drawPrimitive(self, element, option, painter, widget=None):
        PE = QStyle.PrimitiveElement
        if element in (PE.PE_IndicatorArrowDown, PE.PE_IndicatorArrowUp,
                       PE.PE_IndicatorHeaderArrow):
            r = option.rect
            if r.width() < 4 or r.height() < 4:
                return
            up = element == PE.PE_IndicatorArrowUp
            if element == PE.PE_IndicatorHeaderArrow:
                up = bool(option.state & QStyle.StateFlag.State_UpArrow)
            painter.save()
            painter.setRenderHint(QPainter.Antialiasing)
            painter.setPen(Qt.NoPen)
            painter.setBrush(qcol(P["muted"]))
            cx, cy = r.center().x(), r.center().y()
            w, h = 5.0, 3.2
            path = QPainterPath()
            if up:
                path.moveTo(cx - w, cy + h); path.lineTo(cx + w, cy + h); path.lineTo(cx, cy - h)
            else:
                path.moveTo(cx - w, cy - h); path.lineTo(cx + w, cy - h); path.lineTo(cx, cy + h)
            path.closeSubpath()
            painter.drawPath(path)
            painter.restore()
            return
        super().drawPrimitive(element, option, painter, widget)
