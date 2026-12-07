# -*- coding: utf-8 -*-
"""
theme.py — палитра, константы и таблица стилей (QSS)
приложения «Happiness Predictor» (курсовая работа, вариант 18).

Вся тема оформления собрана здесь: цвета, категории индекса счастья,
описание факторов, список моделей и строка QSS (аналог CSS для Qt).
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFontMetrics

# ============================================================
# Признаки, диапазоны и пресеты стран
# ============================================================
NUMERIC_FEATURES = [
    "GDP_per_capita", "Social_support", "Healthy_life_expectancy",
    "Freedom", "Generosity", "Corruption",
]
FALLBACK_REGIONS = [
    "Australia and New Zealand", "Central and Eastern Europe", "Eastern Asia",
    "Latin America and Caribbean", "Middle East and Northern Africa",
    "North America", "Southern Asia", "Southeastern Asia",
    "Sub-Saharan Africa", "Western Europe",
]
FEATURE_RU = {
    "GDP_per_capita": "ВВП на душу населения",
    "Social_support": "Социальная поддержка",
    "Healthy_life_expectancy": "Продолжительность здоровой жизни",
    "Freedom": "Свобода жизненного выбора",
    "Generosity": "Щедрость",
    "Corruption": "Восприятие коррупции",
}
FEATURE_MAX = {
    "GDP_per_capita": 2.2, "Social_support": 1.8, "Healthy_life_expectancy": 1.3,
    "Freedom": 0.9, "Generosity": 1.0, "Corruption": 0.7,
}
FEATURE_DEFAULT = {
    "GDP_per_capita": 1.00, "Social_support": 1.20, "Healthy_life_expectancy": 0.65,
    "Freedom": 0.42, "Generosity": 0.18, "Corruption": 0.11,
}
PRESETS = {
    "Финляндия · 2019": {
        "values": dict(GDP_per_capita=1.340, Social_support=1.587, Healthy_life_expectancy=0.986,
                       Freedom=0.596, Generosity=0.153, Corruption=0.393),
        "region": "Western Europe",
    },
    "Россия · 2019": {
        "values": dict(GDP_per_capita=1.183, Social_support=1.452, Healthy_life_expectancy=0.726,
                       Freedom=0.334, Generosity=0.082, Corruption=0.031),
        "region": "Central and Eastern Europe",
    },
    "Южный Судан · 2019": {
        "values": dict(GDP_per_capita=0.306, Social_support=0.575, Healthy_life_expectancy=0.295,
                       Freedom=0.010, Generosity=0.202, Corruption=0.091),
        "region": "Sub-Saharan Africa",
    },
}
WORLD_MEAN_FALLBACK = 5.385

# ============================================================
# Модели, доступные для выбора (создаются trainmodel/trainmodel.py)
# ============================================================
AVAILABLE_MODELS = {
    "Linear Regression": "happiness_linear_regression.joblib",
    "Ridge Regression": "happiness_ridge_regression.joblib",
    "Lasso Regression": "happiness_lasso_regression.joblib",
    "ElasticNet": "happiness_elasticnet.joblib",
    "Random Forest": "happiness_random_forest.joblib",
}
# Файл, который сохранялся в старых версиях trainmodel.py (модель по умолчанию)
LEGACY_MODEL_FILE = "happiness_model.joblib"
# Модель по умолчанию — лучшая по MAE в пояснительной записке
DEFAULT_MODEL = "Ridge Regression"

# ============================================================
# Палитра — цвета со скринa (старая сборка trainmodel/app.py):
# тёмно-изумрудный фон + янтарный акцент
# ============================================================
P = {
    "bg0": "#0A1614", "bg1": "#0A1614", "surface": "#10221F", "surface2": "#17302B",
    "line": "#24473F", "track": "#1B3831", "rowAlt": "#142925",
    "text": "#E8F5F0", "muted": "#8FB3A9", "faint": "#648A80",
    "amber": "#E8B33C", "amber2": "#FFD470", "amberHi": "#FFE09A",
    "onAccent": "#1C1405",
    "teal": "#3ED9A4",
    "blue": "#56B8E8", "violet": "#9C8CE0", "red": "#F2635C",
    "green": "#8FD455", "orange": "#F59340", "pink": "#F472B6",
}
MODEL_COLORS = [P["blue"], P["amber"], P["violet"], P["orange"], P["teal"]]
GAUGE_STOPS = [(0.0, "#F2635C"), (0.4, "#F59340"), (0.6, "#E8B33C"),
               (0.8, "#8FD455"), (1.0, "#3ED9A4")]
CATEGORIES = [
    (3.5, "Очень низкий", "#F2635C"), (4.5, "Низкий", "#F59340"),
    (5.5, "Средний", "#E8B33C"), (6.5, "Выше среднего", "#8FD455"),
    (7.5, "Высокий", "#3ED9A4"), (10.1, "Очень высокий", "#5FE8C4"),
]


# ============================================================
# Вспомогательные функции оформления
# ============================================================
def category_of(score):
    """Возвращает (название, цвет) категории индекса счастья."""
    for lim, name, color in CATEGORIES:
        if score < lim:
            return name, color
    return CATEGORIES[-1][1], CATEGORIES[-1][2]


def qcol(hex_color, alpha=255):
    c = QColor(hex_color)
    c.setAlpha(alpha)
    return c


def lerp_hex(c1, c2, t):
    a, b = QColor(c1), QColor(c2)
    return QColor(int(a.red() + (b.red() - a.red()) * t),
                  int(a.green() + (b.green() - a.green()) * t),
                  int(a.blue() + (b.blue() - a.blue()) * t))


def gauge_color(t):
    """Цвет шкалы спидометра по нормированной позиции t (0..1)."""
    t = max(0.0, min(1.0, t))
    for i in range(len(GAUGE_STOPS) - 1):
        t0, c0 = GAUGE_STOPS[i]
        t1, c1 = GAUGE_STOPS[i + 1]
        if t <= t1:
            return lerp_hex(c0, c1, (t - t0) / (t1 - t0))
    return QColor(GAUGE_STOPS[-1][1])


def elide(text, width, font):
    return QFontMetrics(font).elidedText(text, Qt.ElideRight, max(10, width))


# ============================================================
# Тема оформления (QSS)
# ============================================================
QSS = f"""
* {{ outline: none; }}
QWidget {{
    background: {P['bg1']};
    color: {P['text']};
    font-family: "Segoe UI";
    font-size: 10pt;
}}
QMainWindow, QDialog {{ background: {P['bg1']}; }}
QToolTip {{
    background: {P['surface2']}; color: {P['text']};
    border: 1px solid {P['line']}; padding: 6px 9px; border-radius: 6px;
}}

/* ---------- Сайдбар ---------- */
#Sidebar {{ background: {P['bg0']}; border-right: 1px solid {P['line']}; }}
#Sidebar QLabel {{ background: transparent; }}
#LogoTop {{ font-size: 15pt; font-weight: 700; color: {P['text']}; }}
#LogoBottom {{ font-size: 15pt; font-weight: 700; color: {P['amber']}; margin-top: -4px; }}
QPushButton[class="nav"] {{
    background: transparent; border: none; border-left: 3px solid transparent;
    color: {P['muted']}; text-align: left; padding: 8px 12px; font-size: 11pt;
    border-radius: 8px;
}}
QPushButton[class="nav"]:hover {{ background: {P['surface']}; color: {P['text']}; }}
QPushButton[class="nav"]:checked {{
    background: {P['surface2']}; color: {P['text']};
    border-left: 3px solid {P['amber']}; font-weight: 600;
}}
QFrame[class="sidecard"] {{
    background: {P['surface']}; border: 1px solid {P['line']}; border-radius: 10px;
}}
.sidecardTitle, QLabel[class="sidecardTitle"] {{ font-size: 9.5pt; font-weight: 600; }}
QLabel[class="sidecardNote"] {{ color: {P['faint']}; font-size: 8.5pt; }}
QLabel[class="version"] {{ color: {P['faint']}; font-size: 8pt; padding-top: 4px; }}

/* ---------- Шапка ---------- */
#HeaderTitle {{ background: transparent; font-size: 19pt; font-weight: 700; }}
#HeaderSub {{ background: transparent; color: {P['muted']}; font-size: 9.5pt; }}
#HeaderChip {{
    background: rgba(232, 179, 60, 26); border: 1px solid rgba(232, 179, 60, 90);
    color: {P['amber2']}; border-radius: 14px; padding: 6px 16px; font-size: 9.5pt;
}}

/* ---------- Карточки ---------- */
QFrame[class="card"] {{
    background: {P['surface']}; border: 1px solid {P['line']}; border-radius: 14px;
}}
QFrame[class="card"] QLabel {{ background: transparent; }}
QFrame[class="thumb"] {{
    background: {P['bg0']}; border: 1px solid {P['line']}; border-radius: 14px;
}}
QFrame[class="thumb"]:hover {{ border-color: {P['amber']}; background: {P['surface2']}; }}
QFrame[class="thumb"] QLabel {{ background: transparent; }}
QDialog {{ background: {P['bg1']}; }}
QDialog QLabel {{ background: transparent; }}
QLabel[class="cardTitle"] {{ font-size: 12pt; font-weight: 700; }}
QLabel[class="muted"] {{ color: {P['muted']}; font-size: 9pt; }}
QLabel[class="hint"] {{ color: {P['faint']}; font-size: 8.5pt; }}
QLabel[class="mono"] {{ font-family: "Consolas"; color: {P['blue']}; font-size: 9.5pt; }}
QLabel[class="aboutTitle"] {{ font-size: 15pt; font-weight: 700; }}
QLabel[class="aboutText"] {{ color: {P['text']}; font-size: 10pt; }}

QFrame[class="metric"] {{
    background: {P['surface']}; border: 1px solid {P['line']}; border-radius: 14px;
}}
QFrame[class="metric"] QLabel {{ background: transparent; }}
QLabel[class="metricName"] {{ color: {P['muted']}; font-size: 8.5pt; }}
QLabel[class="metricValue"] {{ font-family: "Consolas"; font-size: 17pt; font-weight: 700; }}
QLabel[class="metricNote"] {{ color: {P['faint']}; font-size: 8pt; }}

QFrame[class="banner"] {{
    background: rgba(242, 99, 92, 26); border: 1px solid {P['red']}; border-radius: 12px;
}}
QFrame[class="banner"] QLabel {{ background: transparent; }}
QLabel[class="bannerTitle"] {{ color: {P['red']}; font-weight: 700; font-size: 11pt; }}
QLabel[class="bannerText"] {{ color: {P['text']}; font-size: 9pt; }}

/* ---------- Поля ввода ---------- */
QLabel[class="fieldLabel"] {{ font-weight: 600; font-size: 10pt; }}
QLabel[class="fieldEn"] {{ color: {P['faint']}; font-size: 8pt; font-family: "Consolas"; }}
QLineEdit {{
    background: {P['bg0']}; border: 1px solid {P['line']}; border-radius: 8px;
    padding: 6px 9px; color: {P['text']}; selection-background-color: {P['amber']};
    selection-color: {P['onAccent']}; font-size: 10pt;
}}
QDoubleSpinBox:focus, QLineEdit:focus {{ border: 1px solid {P['amber']}; }}
QLineEdit {{ font-family: "Segoe UI"; }}
QLineEdit::placeholder {{ color: {P['faint']}; }}
/* QDoubleSpinBox: border/border-radius/padding прямо на виджете в текущем
   PySide6 схлопывают внутреннее поле ввода до 1 px — число не видно.
   Рамку и отступы переносим на внутренний QLineEdit, высоту задаём
   min-height: внешний вид совпадает с оригиналом. */
QDoubleSpinBox {{
    background: {P['bg0']}; color: {P['text']}; selection-background-color: {P['amber']};
    selection-color: {P['onAccent']}; font-family: "Consolas"; font-size: 10pt;
    min-height: 31px;
}}
QDoubleSpinBox QLineEdit {{
    background: {P['bg0']}; border: 1px solid {P['line']}; border-radius: 8px;
    padding: 6px 9px; color: {P['text']}; selection-background-color: {P['amber']};
    selection-color: {P['onAccent']}; font-family: "Consolas"; font-size: 10pt;
}}
QComboBox {{
    background: {P['bg0']}; border: 1px solid {P['line']}; border-radius: 8px;
    padding: 7px 10px; padding-right: 28px; color: {P['text']};
}}
QComboBox:hover {{ border: 1px solid {P['faint']}; }}
QComboBox:focus {{ border: 1px solid {P['amber']}; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox QAbstractItemView {{
    background: {P['surface2']}; border: 1px solid {P['line']};
    selection-background-color: {P['amber']}; selection-color: {P['onAccent']};
    padding: 4px; border-radius: 8px;
}}
QComboBox QAbstractItemView::item {{ padding: 6px 10px; border-radius: 5px; }}

QSlider::groove:horizontal {{
    height: 6px; background: {P['track']}; border-radius: 3px;
}}
QSlider::sub-page:horizontal {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #F2635C, stop:0.4 #F59340, stop:0.6 #E8B33C,
        stop:0.8 #8FD455, stop:1 #3ED9A4);
    border-radius: 3px;
}}
QSlider::handle:horizontal {{
    width: 16px; height: 16px; margin: -6px 0; border-radius: 8px;
    background: {P['text']}; border: 2px solid {P['amber']};
}}
QSlider::handle:horizontal:hover {{ background: {P['amberHi']}; border: 2px solid {P['amberHi']}; }}

/* ---------- Кнопки ---------- */
QPushButton[class="primary"] {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {P['amber']}, stop:1 {P['amber2']});
    color: {P['onAccent']}; border: none; border-radius: 10px;
    font-weight: 700; font-size: 11pt; padding: 10px 18px;
}}
QPushButton[class="primary"]:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {P['amber2']}, stop:1 {P['amberHi']});
}}
QPushButton[class="primary"]:pressed {{ background: {P['amber']}; }}
QPushButton[class="primary"]:disabled {{ background: {P['track']}; color: {P['faint']}; }}
QPushButton[class="ghost"] {{
    background: transparent; border: 1px solid {P['line']}; border-radius: 8px;
    color: {P['muted']}; padding: 7px 13px; font-size: 9.5pt;
}}
QPushButton[class="ghost"]:hover {{
    border-color: {P['amber']}; color: {P['text']}; background: {P['surface2']};
}}
QPushButton[class="danger"] {{
    background: transparent; border: 1px solid rgba(242,99,92,110); border-radius: 8px;
    color: {P['red']}; padding: 7px 13px; font-size: 9.5pt;
}}
QPushButton[class="danger"]:hover {{ background: rgba(242,99,92,30); border-color: {P['red']}; }}
QPushButton[class="chipbtn"] {{
    background: {P['bg0']}; border: 1px solid {P['line']}; border-radius: 8px;
    color: {P['text']}; padding: 8px 10px; font-size: 9pt;
}}
QPushButton[class="chipbtn"]:hover {{ border-color: {P['teal']}; background: {P['surface2']}; }}
QPushButton[class="iconbtn"] {{
    background: transparent; border: 1px solid {P['line']}; border-radius: 8px;
    padding: 5px; min-width: 28px; min-height: 26px;
}}
QPushButton[class="iconbtn"]:hover {{ border-color: {P['amber']}; background: {P['surface2']}; }}
QPushButton[class="neighbor"] {{
    background: {P['bg0']}; border: 1px solid {P['line']}; border-radius: 8px;
    color: {P['muted']}; padding: 8px 12px; text-align: left; font-size: 9.5pt;
}}
QPushButton[class="neighbor"]:hover {{ border-color: {P['blue']}; color: {P['text']}; }}

/* ---------- Таблицы ---------- */
QTableView, QTableWidget {{
    background: {P['surface']}; alternate-background-color: {P['rowAlt']};
    border: 1px solid {P['line']}; border-radius: 10px;
    selection-background-color: rgba(232,179,60,55); selection-color: {P['text']};
    gridline-color: transparent;
}}
QTableView::item, QTableWidget::item {{ padding: 4px 8px; border: none; }}
QHeaderView {{ background: transparent; }}
QHeaderView::section {{
    background: {P['surface2']}; color: {P['muted']}; border: none;
    border-bottom: 1px solid {P['line']}; padding: 8px 8px;
    font-weight: 600; font-size: 9pt;
}}
QHeaderView::section:hover {{ color: {P['text']}; }}
QTableCornerButton::section {{ background: {P['surface2']}; border: none; }}

QListWidget[class="artlist"] {{
    background: {P['bg0']}; border: 1px solid {P['line']}; border-radius: 10px; padding: 4px;
}}
QListWidget[class="artlist"]::item {{
    padding: 10px 10px; border-radius: 7px; color: {P['muted']};
}}
QListWidget[class="artlist"]::item:selected {{
    background: {P['surface2']}; color: {P['text']};
}}
QListWidget[class="artlist"]::item:hover {{ background: {P['surface']}; }}

/* ---------- Прогресс / сплиттер / скроллбары ---------- */
QProgressBar {{ background: {P['track']}; border: none; border-radius: 2px; }}
QProgressBar::chunk {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {P['violet']}, stop:1 {P['teal']});
    border-radius: 2px;
}}
QSplitter::handle {{ background: {P['line']}; width: 2px; }}
QSplitter::handle:hover {{ background: {P['amber']}; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{
    background: {P['bg0']}; width: 11px; margin: 2px; border-radius: 5px;
}}
QScrollBar::handle:vertical {{
    background: {P['line']}; min-height: 32px; border-radius: 5px;
}}
QScrollBar::handle:vertical:hover {{ background: {P['amber']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{
    background: {P['bg0']}; height: 11px; margin: 2px; border-radius: 5px;
}}
QScrollBar::handle:horizontal {{
    background: {P['line']}; min-width: 32px; border-radius: 5px;
}}
QScrollBar::handle:horizontal:hover {{ background: {P['amber']}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; }}

/* ---------- Статусбар / диалоги ---------- */
QStatusBar {{
    background: {P['surface']}; border-top: 1px solid {P['line']};
    color: {P['green']}; font-size: 9pt;
}}
QStatusBar QLabel {{ background: transparent; }}
QLabel[class="sbchip"] {{
    color: {P['faint']}; border: 1px solid {P['line']}; border-radius: 9px;
    padding: 2px 10px; margin-right: 8px; font-size: 8.5pt;
}}
QMessageBox {{ background: {P['surface']}; }}
QMessageBox QLabel {{ color: {P['text']}; }}
QMessageBox QPushButton {{
    background: {P['surface2']}; border: 1px solid {P['line']}; border-radius: 7px;
    color: {P['text']}; padding: 7px 18px; min-width: 70px;
}}
QMessageBox QPushButton:hover {{ border-color: {P['amber']}; }}
"""
