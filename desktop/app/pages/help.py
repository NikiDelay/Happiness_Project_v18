# -*- coding: utf-8 -*-
"""
pages/help.py — вкладка «Справка»: инструкция для пользователя
(по требованию преподавателя).
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QScrollArea, QFrame,
)

from app.theme import P, FEATURE_RU, FEATURE_MAX, CATEGORIES, AVAILABLE_MODELS
from app.widgets import make_card


def _build_html(world_mean=5.39):
    amber, teal, muted, text, faint = P["amber"], P["teal"], P["muted"], P["text"], P["faint"]
    blue, red = P["blue"], P["red"]

    factors = "".join(
        f"<tr><td style='color:{text};'>{FEATURE_RU[f]}</td>"
        f"<td style='color:{faint}; font-family:Consolas;'>{f}</td>"
        f"<td style='color:{teal}; font-family:Consolas;'>0.0 – {FEATURE_MAX[f]}</td></tr>"
        for f in FEATURE_RU
    )

    cats_parts = []
    low = 0.0
    for lim, name, color in CATEGORIES:
        hi = "10" if lim > 10 else f"{lim:g}"
        cats_parts.append(
            f"<li><span style='color:{color};'>■</span> "
            f"<b style='color:{text};'>{name}</b> — {low:g} – {hi} баллов</li>"
        )
        low = lim
    cats = "".join(cats_parts)

    models = "".join(
        f"<li><span style='color:{amber};'>•</span> "
        f"<span style='font-family:Consolas; color:{blue};'>{name}</span></li>"
        for name in AVAILABLE_MODELS
    )

    return f"""
<div style="font-family:'Segoe UI'; color:{text}; line-height:1.55;">

<h2 style="color:{amber}; margin-bottom:6px;">Happiness Predictor — справка пользователя</h2>
<p style="color:{muted};">Приложение прогнозирует <b>индекс счастья страны</b> (Happiness Score,
шкала 0–10) по шести социально-экономическим факторам и географическому региону.
Обучение моделей выполняется скриптом <span style="font-family:Consolas; color:{blue};">trainmodel/trainmodel.py</span>
на данных World Happiness Report за 2015–2019 годы.</p>

<h3 style="color:{amber};">Быстрый старт</h3>
<ol style="color:{text};">
<li>Откройте вкладку <b>Прогноз</b>.</li>
<li>Выберите <b>модель</b> из списка (Linear Regression, Ridge, Lasso, ElasticNet, Random Forest)
или оставьте модель по умолчанию.</li>
<li>Выберите <b>регион</b> страны.</li>
<li>Задайте значения факторов ползунками или вручную в поля ввода —
прогноз пересчитывается <b>автоматически</b>.</li>
<li>Нажмите <b>«Рассчитать прогноз»</b> (или Ctrl+Enter) — результат добавится в <b>историю</b>.</li>
<li>Сохраните историю кнопками <b>Экспорт CSV / JSON / SQLite</b> или загрузите ранее
сохранённые данные кнопками <b>Импорт JSON / Импорт SQLite</b>.</li>
</ol>

<h3 style="color:{amber};">Описание факторов</h3>
<table cellpadding="4" cellspacing="0" style="border-collapse:collapse;">
<tr style="color:{muted};">
<th align="left">Фактор</th><th align="left">Столбец данных</th><th align="left">Диапазон</th>
</tr>
{factors}
</table>
<p style="color:{muted};">Также учитывается признак <b>Region</b> (10 регионов мира,
закодирован методом One-Hot Encoding).</p>

<h3 style="color:{amber};">Интерпретация результата</h3>
<ul style="color:{text};">
{cats}
</ul>
<p style="color:{muted};">Рядом со шкалой показывается отклонение прогноза от
<b>среднего по миру</b> ({world_mean:.2f} баллов).</p>

<h3 style="color:{amber};">Модели</h3>
<p style="color:{muted};">Доступны пять обученных регрессионных моделей — их можно
переключать прямо на вкладке «Прогноз», метрики и важность признаков обновляются автоматически:</p>
<ul style="color:{text};">
{models}
</ul>
<p style="color:{muted};">Все модели обучаются на выборке 2015–2017 и проверяются
на 2018–2019 (хронологическое разделение, без утечки данных из будущего).</p>

<h3 style="color:{amber};">Вкладки приложения</h3>
<ul style="color:{text};">
<li><b>Прогноз</b> — ввод факторов, спидометр результата, история, экспорт/импорт.</li>
<li><b>Данные</b> — все 782 записи датасета; фильтры по году и региону, поиск,
сортировка по клику на заголовок. <b>Двойной клик по строке</b> подставляет значения в форму прогноза.</li>
<li><b>Модели</b> — метрики активной модели (MAE, R², RMSE), сравнение 5 алгоритмов
в фоновом потоке (QThread), важность признаков, пайплайн проекта.</li>
<li><b>Аналитика</b> — PNG-графики: корреляционная матрица, диаграммы рассеяния,
сравнение метрик, важность признаков.</li>
<li><b>Справка</b> — эта страница.</li>
</ul>

<h3 style="color:{amber};">История и обмен результатами</h3>
<ul style="color:{text};">
<li><b>Экспорт CSV</b> — таблица для Excel/статистики (разделитель «;», кодировка UTF-8 BOM).</li>
<li><b>Экспорт JSON</b> — структурированный файл со всеми прогнозами.</li>
<li><b>Экспорт SQLite</b> — база данных с таблицей <span style="font-family:Consolas;">predictions</span>.</li>
<li><b>Импорт JSON / SQLite</b> — загрузка ранее сохранённых прогнозов обратно в историю.</li>
</ul>

<h3 style="color:{amber};">Горячие клавиши</h3>
<ul style="color:{text};">
<li><b>Ctrl+Enter</b> — рассчитать прогноз и сохранить его в историю.</li>
<li><b>Esc</b> — закрыть диалог.</li>
</ul>

<h3 style="color:{amber};">Пайплайн проекта</h3>
<p style="font-family:Consolas; color:{blue};">
preprocessing/preprocessing.py → worldhappiness.csv<br>
preprocessing/eda.py → graphs/correlation_heatmap.png, graphs/scatter_plots.png<br>
trainmodel/trainmodel.py → 5 моделей + скейлер + метрики + графики в graphs/<br>
desktop/desktop.py → десктопное приложение (PySide6)</p>

<h3 style="color:{amber};">Если что-то не загружено</h3>
<p style="color:{muted};">Красный баннер на вкладке «Прогноз» означает, что не найдены
файлы <span style="font-family:Consolas;">*.joblib</span>. Запустите по порядку:
<span style="font-family:Consolas;">preprocessing/preprocessing.py</span>, затем
<span style="font-family:Consolas;">trainmodel/trainmodel.py</span>.</p>

<p style="color:{faint};"><i>Данные: World Happiness Report 2015–2019 ·
курсовая работа, вариант 18.</i></p>

</div>
"""


class HelpPage(QWidget):
    """Вкладка «Справка» — пользовательская документация внутри приложения."""

    def __init__(self, ctx, status_cb, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.status = status_cb

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        lay.addWidget(scroll)

        wrap = QWidget()
        inner = QVBoxLayout(wrap)
        inner.setContentsMargins(20, 18, 20, 18)
        inner.setSpacing(12)
        scroll.setWidget(wrap)

        card, cl = make_card("Справка пользователя",
                             "Краткая инструкция: как пользоваться приложением, "
                             "что означают факторы и как сохранить результаты.")
        inner.addWidget(card)

        body = QLabel(_build_html(ctx.world_mean))
        body.setWordWrap(True)
        body.setTextFormat(Qt.RichText)
        body.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        body.setContentsMargins(4, 4, 4, 4)
        cl.addWidget(body)

        foot = QLabel(f"Активная модель: {ctx.model_name} · "
                      f"признаков: {len(ctx.features)} · "
                      f"записей в данных: {len(ctx.df) if ctx.df is not None else 0}")
        foot.setProperty("class", "hint")
        inner.addWidget(foot)
        inner.addStretch(1)
