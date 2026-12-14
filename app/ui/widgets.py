"""Общие виджеты интерфейса: таблицы, карточки, диалоги, диаграмма."""
from __future__ import annotations

import traceback
from datetime import date, datetime
from decimal import Decimal
from typing import Callable, Iterable

from PyQt6.QtCore import QDate, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDateEdit,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.errors import BusinessError


def fmt_money(value) -> str:
    try:
        text = f"{Decimal(str(value)):,.2f}"
    except Exception:
        text = f"{float(value or 0):,.2f}"
    return text.replace(",", " ").replace(".", ",") + " ₽"


def fmt_number(value) -> str:
    try:
        return f"{int(value):,}".replace(",", " ")
    except Exception:
        return str(value)


def fmt_date(value: date | datetime | None) -> str:
    if not value:
        return "—"
    return value.strftime("%d.%m.%Y")


def fmt_datetime(value: date | datetime | None) -> str:
    if not value:
        return "—"
    return value.strftime("%d.%m.%Y %H:%M")


def action_widget(buttons: Iterable[tuple[str, Callable[[], None]]]) -> QWidget:
    container = QWidget()
    layout = QHBoxLayout(container)
    layout.setContentsMargins(4, 4, 4, 4)
    layout.setSpacing(6)
    for text, callback in buttons:
        button = QPushButton(text)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setObjectName("SmallDanger" if text.startswith("Удал") else "Small")
        button.setMinimumHeight(30)
        # clicked передаёт в обработчик флаг нажатия (bool). Ловим его,
        # чтобы он не подменял собой ID записи.
        button.clicked.connect(lambda _checked=False, cb=callback: cb())
        layout.addWidget(button)
    layout.addStretch()
    return container


class DataTable(QTableWidget):
    def __init__(self, columns: list[str], parent: QWidget | None = None) -> None:
        super().__init__(0, len(columns), parent)
        self.setHorizontalHeaderLabels(columns)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(44)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setWordWrap(False)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)
        self.horizontalHeader().setHighlightSections(False)
        self.horizontalHeader().setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.horizontalHeader().setStretchLastSection(False)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def clear_rows(self) -> None:
        self.setRowCount(0)

    def add_row(self, cells: list, row_id: int | None = None,
                center_columns: Iterable[int] = (0,)) -> int:
        row = self.rowCount()
        self.insertRow(row)
        for column, value in enumerate(cells):
            item = QTableWidgetItem("" if value is None else str(value))
            item.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter
                if column in center_columns
                else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            )
            if column == 0 and row_id is not None:
                item.setData(Qt.ItemDataRole.UserRole, row_id)
            self.setItem(row, column, item)
        return row

    def set_actions(self, row: int, column: int, buttons: Iterable[tuple[str, Callable[[], None]]]) -> None:
        widget = action_widget(buttons)
        self.setCellWidget(row, column, widget)
        header = self.horizontalHeader()
        need = widget.sizeHint().width() + 8
        if self.columnWidth(column) < need:
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
            self.setColumnWidth(column, need)

    def row_id(self, row: int) -> int | None:
        item = self.item(row, 0)
        if not item:
            return None
        data = item.data(Qt.ItemDataRole.UserRole)
        return int(data) if data is not None else None

    def configure_columns(self, widths: dict[int, int]) -> None:
        for column, width in widths.items():
            # Сначала фиксируем режим, иначе ширину, заданную в режиме
            # Stretch, пересчитает компоновщик заголовка.
            self.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
            self.setColumnWidth(column, width)

    def stretch_column(self, column: int) -> None:
        self.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)

    def fit_column(self, column: int) -> None:
        self.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)


class Pagination(QWidget):
    pageChanged = pyqtSignal(int)

    def __init__(self, per_page: int = 10, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.per_page = per_page
        self.page = 1
        self.total = 0

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(8)

        self.info = QLabel("—")
        self.info.setObjectName("Muted")
        layout.addWidget(self.info)
        layout.addStretch()

        self.prev_button = QPushButton("‹ Назад")
        self.next_button = QPushButton("Вперёд ›")
        for button in (self.prev_button, self.next_button):
            button.setObjectName("Small")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.prev_button.clicked.connect(lambda: self.go(self.page - 1))
        self.next_button.clicked.connect(lambda: self.go(self.page + 1))
        layout.addWidget(self.prev_button)
        layout.addWidget(self.next_button)

        self.update_state(1, 0)

    def update_state(self, page: int, total: int) -> None:
        self.page = max(1, page)
        self.total = total
        pages = max(1, (total + self.per_page - 1) // self.per_page)
        if self.page > pages:
            self.page = pages
        start = (self.page - 1) * self.per_page + 1 if total else 0
        end = min(self.page * self.per_page, total)
        self.info.setText(f"Показано {start}–{end} из {total}   ·   страница {self.page} из {pages}")
        self.prev_button.setEnabled(self.page > 1)
        self.next_button.setEnabled(self.page < pages)

    def go(self, page: int) -> None:
        pages = max(1, (self.total + self.per_page - 1) // self.per_page)
        page = min(max(1, page), pages)
        if page != self.page:
            self.page = page
            self.pageChanged.emit(page)


class Card(QFrame):
    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(6)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("CardTitle")
        self.value_label = QLabel("—")
        self.value_label.setObjectName("CardValue")
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)

    def set_value(self, value: str) -> None:
        self.value_label.setText(value)


class Panel(QFrame):
    def __init__(self, title: str | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Panel")
        self.layout_box = QVBoxLayout(self)
        self.layout_box.setContentsMargins(18, 16, 18, 16)
        self.layout_box.setSpacing(12)
        if title:
            self.title_label = QLabel(title)
            self.title_label.setObjectName("PanelTitle")
            self.layout_box.addWidget(self.title_label)
        else:
            self.title_label = None


class DateEdit(QDateEdit):
    """Поле даты, которое можно оставить пустым (значение «—»)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCalendarPopup(True)
        self.setDisplayFormat("dd.MM.yyyy")
        self.setMinimumDate(QDate(2000, 1, 1))
        self.setSpecialValueText("—")
        self.setDate(self.minimumDate())

    def clear_value(self) -> None:
        self.setDate(self.minimumDate())

    def value(self) -> date | None:
        if self.date() == self.minimumDate():
            return None
        return self.date().toPyDate()

    def set_value(self, value: date | None) -> None:
        if value is None:
            self.clear_value()
        else:
            self.setDate(QDate(value.year, value.month, value.day))


class FormDialog(QDialog):
    """Базовый диалог формы с кнопками «Сохранить» и «Отмена»."""

    def __init__(self, title: str, parent: QWidget | None = None, width: int = 500) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(width)

        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(24, 20, 24, 20)
        self.root.setSpacing(14)

        title_label = QLabel(title)
        title_label.setObjectName("DialogTitle")
        self.root.addWidget(title_label)

        self.form = QFormLayout()
        self.form.setSpacing(10)
        self.form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.root.addLayout(self.form)

        self.error_label = QLabel("")
        self.error_label.setObjectName("Error")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        self.root.addWidget(self.error_label)

        self.root.addStretch()

        buttons = QHBoxLayout()
        buttons.addStretch()
        self.cancel_button = QPushButton("Отмена")
        self.cancel_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_button.clicked.connect(self.reject)
        self.save_button = QPushButton("Сохранить")
        self.save_button.setObjectName("Primary")
        self.save_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_button.setDefault(True)
        self.save_button.clicked.connect(self._handle_save)
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.save_button)
        self.root.addLayout(buttons)

    def add_field(self, label: str, widget: QWidget) -> None:
        self.form.addRow(label, widget)

    def add_full_width(self, widget: QWidget) -> None:
        self.root.addWidget(widget)

    def show_error(self, text: str) -> None:
        self.error_label.setText(text)
        self.error_label.show()

    def _handle_save(self) -> None:
        self.error_label.hide()
        try:
            if self.save():
                self.accept()
        except BusinessError as exc:
            self.show_error(str(exc))
        except Exception as exc:  # непредвиденная ошибка не должна закрывать приложение
            traceback.print_exc()
            self.show_error(f"Ошибка при сохранении: {exc}")

    def save(self) -> bool:  # переопределяется в наследниках
        return True


class ConfirmDialog(QDialog):
    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Подтверждение")
        self.setModal(True)
        self.setMinimumWidth(380)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(16)

        title = QLabel("Подтвердите действие")
        title.setObjectName("DialogTitle")
        layout.addWidget(title)

        message = QLabel(text)
        message.setWordWrap(True)
        layout.addWidget(message)

        buttons = QHBoxLayout()
        buttons.addStretch()
        no_button = QPushButton("Нет")
        no_button.setCursor(Qt.CursorShape.PointingHandCursor)
        no_button.clicked.connect(self.reject)
        yes_button = QPushButton("Да")
        yes_button.setObjectName("Primary")
        yes_button.setCursor(Qt.CursorShape.PointingHandCursor)
        yes_button.clicked.connect(self.accept)
        buttons.addWidget(no_button)
        buttons.addWidget(yes_button)
        layout.addLayout(buttons)


def confirm(parent: QWidget | None, text: str) -> bool:
    """Показывает окно подтверждения и возвращает True, если нажали «Да»."""
    dialog = ConfirmDialog(text, parent)
    return dialog.exec() == QDialog.DialogCode.Accepted


class BarChart(QWidget):
    """Простая столбчатая диаграмма без внешних зависимостей."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(240)
        self._data: list[tuple[str, float]] = []
        self._money = True

    def set_data(self, data: list[tuple[str, float]], money: bool = True) -> None:
        self._data = [(str(label), float(value)) for label, value in data]
        self._money = money
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt API)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#ffffff"))

        if not self._data:
            painter.setPen(QColor("#9a9a9a"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Нет данных за выбранный период")
            painter.end()
            return

        area = self.rect().adjusted(12, 16, -12, -12)
        plot = QRectF(area.left(), area.top() + 18, area.width(), area.height() - 56)
        max_value = max(value for _, value in self._data) or 1.0

        painter.setPen(QPen(QColor("#ececec"), 1))
        for step in range(1, 5):
            y = plot.bottom() - plot.height() * step / 4
            painter.drawLine(int(plot.left()), int(y), int(plot.right()), int(y))

        painter.setPen(QPen(QColor("#c9c9c9"), 1))
        painter.drawLine(
            int(plot.left()), int(plot.bottom()), int(plot.right()), int(plot.bottom())
        )

        count = len(self._data)
        slot = plot.width() / count
        bar_width = max(6.0, min(48.0, slot * 0.55))
        label_font = QFont(self.font())
        label_font.setPointSize(8)
        painter.setFont(label_font)
        metrics = QFontMetrics(label_font)

        for index, (label, value) in enumerate(self._data):
            left = plot.left() + slot * index + (slot - bar_width) / 2
            height = plot.height() * value / max_value if max_value else 0
            bar = QRectF(left, plot.bottom() - height, bar_width, height)
            painter.fillRect(bar, QColor("#2f2f2f") if index % 2 == 0 else QColor("#5c5c5c"))

            painter.setPen(QColor("#1a1a1a"))
            if count <= 12:
                value_text = fmt_money(value) if self._money else fmt_number(value)
                painter.drawText(
                    QRectF(left - slot / 2, bar.top() - 16, slot, 16),
                    Qt.AlignmentFlag.AlignCenter,
                    value_text,
                )

            painter.setPen(QColor("#6b6b6b"))
            if count <= 14 or index % max(1, count // 10) == 0:
                elided = metrics.elidedText(label, Qt.TextElideMode.ElideRight, int(slot) - 4)
                painter.drawText(
                    QRectF(left - slot / 2, plot.bottom() + 6, slot, 24),
                    Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                    elided,
                )

        painter.end()
