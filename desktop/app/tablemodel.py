# -*- coding: utf-8 -*-
"""
tablemodel.py — табличная модель pandas и прокси-фильтр
для вкладки «Данные».
"""

from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex, QSortFilterProxyModel
from PySide6.QtGui import QFont

from app.theme import qcol, category_of


class PandasModel(QAbstractTableModel):
    SortRole = Qt.UserRole + 1

    def __init__(self, df, headers, parent=None):
        super().__init__(parent)
        self._df = df.reset_index(drop=True)
        self._headers = headers
        self._numeric = {0, 2, 3, 4, 5, 6, 7, 8}

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._df)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._headers)

    def row_values(self, row):
        return self._df.iloc[row]

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        r, c = index.row(), index.column()
        raw = self._df.iat[r, c]
        if role == Qt.DisplayRole:
            if c == 0:
                return str(int(raw))
            if c == 1:
                return str(raw)
            return f"{float(raw):.3f}"
        if role == self.SortRole:
            if c == 1:
                return str(raw)
            return float(raw)
        if role == Qt.TextAlignmentRole:
            if c in self._numeric:
                return int(Qt.AlignRight | Qt.AlignVCenter)
            return int(Qt.AlignLeft | Qt.AlignVCenter)
        if role == Qt.ForegroundRole and c == 2:
            return qcol(category_of(float(raw))[1])
        if role == Qt.FontRole and c == 2:
            f = QFont("Consolas", 9, QFont.Bold)
            f.setStyleHint(QFont.Monospace)
            return f
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return self._headers[section]
        return None


class DataProxy(QSortFilterProxyModel):
    """Фильтрация по году, региону и строке поиска."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.year = None
        self.region = None
        self.search = ""
        self.setSortRole(PandasModel.SortRole)

    def filterAcceptsRow(self, source_row, source_parent):
        m = self.sourceModel()
        if m is None:
            return True
        row = m.row_values(source_row)
        if self.year is not None and int(row.iloc[0]) != self.year:
            return False
        if self.region is not None and str(row.iloc[1]) != self.region:
            return False
        if self.search:
            s = self.search.lower()
            if s not in str(row.iloc[1]).lower() and s not in str(row.iloc[0]):
                return False
        return True
