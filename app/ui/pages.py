"""Экраны (разделы) информационной системы."""
from __future__ import annotations

from datetime import date

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.errors import BusinessError
from app.repositories import ORDER_STATUSES, ROLE_NAMES, Repository
from app.reports_export import export_pdf, export_xlsx
from app.ui.dialogs import (
    CategoryDialog,
    OrderCreateDialog,
    OrderStatusDialog,
    ProductDialog,
    ProductViewDialog,
    SaleDialog,
    SupplierDialog,
    UserDialog,
)
from app.ui.widgets import (
    BarChart,
    Card,
    DataTable,
    DateEdit,
    Pagination,
    Panel,
    confirm,
    fmt_date,
    fmt_datetime,
    fmt_money,
    fmt_number,
)


def caption(text: str, widget: QWidget) -> QWidget:
    """Маленькая подпись над полем фильтра."""
    box = QWidget()
    layout = QVBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(4)
    label = QLabel(text)
    label.setObjectName("Muted")
    label.setStyleSheet("font-size: 11px;")
    layout.addWidget(label)
    layout.addWidget(widget)
    return box


def primary_button(text: str) -> QPushButton:
    """Главная (чёрная) кнопка."""
    button = QPushButton(text)
    button.setObjectName("Primary")
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def secondary_button(text: str) -> QPushButton:
    """Второстепенная кнопка с белым фоном."""
    button = QPushButton(text)
    button.setObjectName("Secondary")
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


class BasePage(QWidget):
    """Общая основа всех разделов: отступы, ссылка на базу и пользователя."""

    title = ""

    def __init__(self, repo: Repository, user: dict,
                 navigate=None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        self.user = user
        self.navigate = navigate or (lambda name: None)
        self.is_admin = user.get("role") == "admin"

        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(24, 20, 24, 20)
        self.root.setSpacing(16)

    def refresh(self) -> None:
        """Перечитывает данные при открытии раздела."""


# --------------------------------------------------------------------- главная
class DashboardPage(BasePage):
    title = "Главная"

    def __init__(self, repo: Repository, user: dict, navigate=None,
                 parent: QWidget | None = None) -> None:
        super().__init__(repo, user, navigate, parent)

        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(16)
        self.card_products = Card("Всего товаров")
        self.card_orders = Card("Заказов сегодня")
        self.card_low = Card("Товаров на исходе")
        self.card_revenue = Card("Выручка за месяц")
        for card in (self.card_products, self.card_orders, self.card_low, self.card_revenue):
            cards_layout.addWidget(card)
        self.root.addLayout(cards_layout)

        bottom = QHBoxLayout()
        bottom.setSpacing(16)

        sales_panel = Panel("Последние продажи")
        self.sales_table = DataTable(["Дата", "Товар", "Кол-во", "Сумма", "Сотрудник"])
        self.sales_table.setMinimumHeight(320)
        self.sales_table.configure_columns({0: 130, 2: 70, 3: 120})
        sales_panel.layout_box.addWidget(self.sales_table)

        all_sales_button = secondary_button("Все продажи")
        all_sales_button.clicked.connect(lambda: self.navigate("sales"))
        sales_row = QHBoxLayout()
        sales_row.addStretch()
        sales_row.addWidget(all_sales_button)
        sales_panel.layout_box.addLayout(sales_row)
        bottom.addWidget(sales_panel, 3)

        low_panel = Panel("Товары с низким остатком")
        low_panel.setMinimumWidth(300)
        low_panel.setMaximumWidth(380)
        self.low_stock_box = QVBoxLayout()
        self.low_stock_box.setSpacing(8)
        low_panel.layout_box.addLayout(self.low_stock_box)
        low_panel.layout_box.addStretch()

        order_button = primary_button("Заказать у поставщика")
        order_button.clicked.connect(lambda: self.navigate("suppliers"))
        low_panel.layout_box.addWidget(order_button)
        bottom.addWidget(low_panel, 1)

        self.root.addLayout(bottom, 1)

    def refresh(self) -> None:
        stats = self.repo.dashboard_stats()
        self.card_products.set_value(fmt_number(stats.get("products_total", 0)))
        self.card_orders.set_value(fmt_number(stats.get("orders_today", 0)))
        self.card_low.set_value(fmt_number(stats.get("low_stock", 0)))
        self.card_revenue.set_value(fmt_money(stats.get("month_revenue", 0)))

        self.sales_table.clear_rows()
        for sale in self.repo.recent_sales(8):
            self.sales_table.add_row(
                [
                    fmt_datetime(sale["sold_at"]),
                    sale["product"],
                    sale["quantity"],
                    fmt_money(sale["total"]),
                    sale["employee"],
                ],
                center_columns=(2,),
            )

        while self.low_stock_box.count():
            item = self.low_stock_box.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        products = self.repo.low_stock_products(6)
        if not products:
            empty = QLabel("Все товары в наличии")
            empty.setObjectName("Muted")
            self.low_stock_box.addWidget(empty)
        for product in products:
            row = QLabel(f"{product['name']}\nОстаток: {product['stock']} шт.")
            row.setWordWrap(True)
            row.setStyleSheet(
                "border: 1px solid #ececec; border-radius: 6px; padding: 8px;"
            )
            self.low_stock_box.addWidget(row)


# ---------------------------------------------------------------------- товары
class ProductsPage(BasePage):
    title = "Товары"

    PER_PAGE = 10

    def __init__(self, repo: Repository, user: dict, navigate=None,
                 parent: QWidget | None = None) -> None:
        super().__init__(repo, user, navigate, parent)
        self.page = 1

        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        if self.is_admin:
            add_button = primary_button("Добавить товар")
            add_button.clicked.connect(self._add)
            toolbar.addWidget(add_button, 0, Qt.AlignmentFlag.AlignBottom)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Название или ID")
        self.search_edit.setMinimumWidth(160)
        self.search_edit.returnPressed.connect(self._apply_filters)
        toolbar.addWidget(caption("Поиск", self.search_edit))

        self.category_combo = QComboBox()
        self.category_combo.setMinimumWidth(140)
        toolbar.addWidget(caption("Категория", self.category_combo))

        self.supplier_combo = QComboBox()
        self.supplier_combo.setMinimumWidth(160)
        toolbar.addWidget(caption("Поставщик", self.supplier_combo))

        filter_button = secondary_button("Фильтр")
        filter_button.clicked.connect(self._apply_filters)
        reset_button = secondary_button("Сбросить")
        reset_button.clicked.connect(self._reset_filters)
        toolbar.addWidget(filter_button, 0, Qt.AlignmentFlag.AlignBottom)
        toolbar.addWidget(reset_button, 0, Qt.AlignmentFlag.AlignBottom)
        toolbar.addStretch()
        self.root.addLayout(toolbar)

        columns = ["ID", "Наименование", "Категория", "Поставщик", "Цена", "Остаток"]
        if self.is_admin:
            columns.append("Действия")
        self.table = DataTable(columns)
        self.table.configure_columns({0: 60, 2: 140, 3: 180, 4: 100, 5: 90})
        self.table.stretch_column(1)
        if self.is_admin:
            self.table.configure_columns({6: 130})
        self.table.cellDoubleClicked.connect(self._open_card)
        self.root.addWidget(self.table, 1)

        self.pagination = Pagination(self.PER_PAGE)
        self.pagination.pageChanged.connect(self._change_page)
        self.root.addWidget(self.pagination)

        self._load_filters()

    def _load_filters(self) -> None:
        category_id = self.category_combo.currentData()
        supplier_id = self.supplier_combo.currentData()

        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        self.category_combo.addItem("Все категории", None)
        for category in self.repo.categories():
            self.category_combo.addItem(category["name"], category["id"])
        index = self.category_combo.findData(category_id)
        self.category_combo.setCurrentIndex(max(index, 0))
        self.category_combo.blockSignals(False)

        self.supplier_combo.blockSignals(True)
        self.supplier_combo.clear()
        self.supplier_combo.addItem("Все поставщики", None)
        for supplier in self.repo.suppliers():
            self.supplier_combo.addItem(supplier["name"], supplier["id"])
        index = self.supplier_combo.findData(supplier_id)
        self.supplier_combo.setCurrentIndex(max(index, 0))
        self.supplier_combo.blockSignals(False)

    def refresh(self) -> None:
        self._load_filters()
        self._load()

    def _load(self) -> None:
        rows, total = self.repo.products(
            search=self.search_edit.text().strip() or None,
            category_id=self.category_combo.currentData(),
            supplier_id=self.supplier_combo.currentData(),
            page=self.page,
            per_page=self.PER_PAGE,
        )
        self.pagination.update_state(self.page, total)

        self.table.clear_rows()
        for product in rows:
            row = self.table.add_row(
                [
                    product["id"],
                    product["name"],
                    product["category"],
                    product["supplier"],
                    fmt_money(product["price"]),
                    f"{product['stock']} шт.",
                ],
                row_id=product["id"],
                center_columns=(0, 5),
            )
            if self.is_admin:
                self.table.set_actions(
                    row,
                    6,
                    [
                        ("Ред.", lambda pid=product["id"]: self._edit(pid)),
                        ("Удал.", lambda pid=product["id"]: self._delete(pid)),
                    ],
                )

    def _apply_filters(self) -> None:
        self.page = 1
        self._load()

    def _reset_filters(self) -> None:
        self.search_edit.clear()
        self.category_combo.setCurrentIndex(0)
        self.supplier_combo.setCurrentIndex(0)
        self.page = 1
        self._load()

    def _change_page(self, page: int) -> None:
        self.page = page
        self._load()

    def _add(self) -> None:
        dialog = ProductDialog(self.repo, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._load()

    def _edit(self, product_id: int) -> None:
        dialog = ProductDialog(self.repo, product_id, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._load()

    def _delete(self, product_id: int) -> None:
        if not confirm(self, "Удалить выбранный товар? Действие нельзя отменить."):
            return
        try:
            self.repo.delete_product(product_id)
        except BusinessError as exc:
            QMessageBox.warning(self, "Удаление невозможно", str(exc))
            return
        self._load()

    def _open_card(self, row: int, _column: int) -> None:
        product_id = self.table.row_id(row)
        if not product_id:
            return
        product = self.repo.product(product_id)
        if product:
            ProductViewDialog(product, self).exec()


# ------------------------------------------------------------------ категории
class CategoriesPage(BasePage):
    title = "Категории"

    def __init__(self, repo: Repository, user: dict, navigate=None,
                 parent: QWidget | None = None) -> None:
        super().__init__(repo, user, navigate, parent)

        toolbar = QHBoxLayout()
        if self.is_admin:
            add_button = primary_button("Добавить категорию")
            add_button.clicked.connect(self._add)
            toolbar.addWidget(add_button)
        toolbar.addStretch()
        self.root.addLayout(toolbar)

        self.table = DataTable(
            ["ID", "Наименование", "Описание", "Кол-во товаров"] + (["Действия"] if self.is_admin else [])
        )
        self.table.configure_columns({0: 60, 1: 240, 3: 130})
        self.table.stretch_column(2)
        if self.is_admin:
            self.table.configure_columns({4: 130})
        self.root.addWidget(self.table, 1)

    def refresh(self) -> None:
        categories = self.repo.categories()
        self.table.clear_rows()
        for category in categories:
            row = self.table.add_row(
                [
                    category["id"],
                    category["name"],
                    category["description"] or "—",
                    category["products_count"],
                ],
                row_id=category["id"],
                center_columns=(0, 3),
            )
            if self.is_admin:
                self.table.set_actions(
                    row, 4,
                    [
                        ("Ред.", lambda item=category: self._edit(item)),
                        ("Удал.", lambda item=category: self._delete(item)),
                    ],
                )

    def _add(self) -> None:
        if CategoryDialog(self.repo, parent=self).exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def _edit(self, category: dict) -> None:
        if CategoryDialog(self.repo, category, parent=self).exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def _delete(self, category: dict) -> None:
        if not confirm(self, f"Удалить категорию «{category['name']}»?"):
            return
        try:
            self.repo.delete_category(category["id"])
        except BusinessError as exc:
            QMessageBox.warning(self, "Удаление невозможно", str(exc))
            return
        self.refresh()


# ----------------------------------------------------------------- поставщики
class SuppliersPage(BasePage):
    title = "Поставщики"

    def __init__(self, repo: Repository, user: dict, navigate=None,
                 parent: QWidget | None = None) -> None:
        super().__init__(repo, user, navigate, parent)

        toolbar = QHBoxLayout()
        if self.is_admin:
            add_button = primary_button("Добавить поставщика")
            add_button.clicked.connect(self._add)
            toolbar.addWidget(add_button)
        toolbar.addStretch()
        self.root.addLayout(toolbar)

        self.table = DataTable(
            ["ID", "Наименование", "Контактное лицо", "Телефон", "Почта",
             "Кол-во товаров"] + (["Действия"] if self.is_admin else [])
        )
        self.table.configure_columns(
            {0: 50, 1: 210, 2: 230, 3: 130, 5: 100}
        )
        self.table.stretch_column(4)
        if self.is_admin:
            self.table.configure_columns({6: 130})
        self.root.addWidget(self.table, 1)

    def refresh(self) -> None:
        self.table.clear_rows()
        for supplier in self.repo.suppliers():
            row = self.table.add_row(
                [
                    supplier["id"],
                    supplier["name"],
                    supplier["contact_person"] or "—",
                    supplier["phone"] or "—",
                    supplier["email"] or "—",
                    supplier["products_count"],
                ],
                row_id=supplier["id"],
                center_columns=(0, 5),
            )
            if self.is_admin:
                self.table.set_actions(
                    row, 6,
                    [
                        ("Ред.", lambda item=supplier: self._edit(item)),
                        ("Удал.", lambda item=supplier: self._delete(item)),
                    ],
                )

    def _add(self) -> None:
        if SupplierDialog(self.repo, parent=self).exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def _edit(self, supplier: dict) -> None:
        if SupplierDialog(self.repo, supplier, parent=self).exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def _delete(self, supplier: dict) -> None:
        if not confirm(
            self,
            f"Удалить поставщика «{supplier['name']}»? Товары останутся без поставщика.",
        ):
            return
        try:
            self.repo.delete_supplier(supplier["id"])
        except BusinessError as exc:
            QMessageBox.warning(self, "Удаление невозможно", str(exc))
            return
        self.refresh()


# ---------------------------------------------------------------------- заказы
class OrdersPage(BasePage):
    title = "Заказы"

    def __init__(self, repo: Repository, user: dict, navigate=None,
                 parent: QWidget | None = None) -> None:
        super().__init__(repo, user, navigate, parent)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        add_button = primary_button("Новый заказ")
        add_button.clicked.connect(self._add)
        toolbar.addWidget(add_button, 0, Qt.AlignmentFlag.AlignBottom)

        self.status_combo = QComboBox()
        self.status_combo.addItem("Все статусы", None)
        for code, name in ORDER_STATUSES.items():
            self.status_combo.addItem(name, code)
        self.status_combo.setMinimumWidth(140)
        toolbar.addWidget(caption("Статус", self.status_combo))

        self.date_from = DateEdit()
        self.date_to = DateEdit()
        self.date_from.setMinimumWidth(110)
        self.date_to.setMinimumWidth(110)
        toolbar.addWidget(caption("Дата с", self.date_from))
        toolbar.addWidget(caption("Дата по", self.date_to))

        self.customer_edit = QLineEdit()
        self.customer_edit.setPlaceholderText("ФИО покупателя")
        self.customer_edit.setMinimumWidth(160)
        self.customer_edit.returnPressed.connect(self._apply)
        toolbar.addWidget(caption("Покупатель", self.customer_edit))

        filter_button = secondary_button("Применить")
        filter_button.clicked.connect(self._apply)
        reset_button = secondary_button("Сбросить")
        reset_button.clicked.connect(self._reset)
        toolbar.addWidget(filter_button, 0, Qt.AlignmentFlag.AlignBottom)
        toolbar.addWidget(reset_button, 0, Qt.AlignmentFlag.AlignBottom)
        toolbar.addStretch()
        self.root.addLayout(toolbar)

        self.table = DataTable(
            ["ID", "Дата", "Покупатель", "Сотрудник", "Статус", "Сумма", "Действия"]
        )
        self.table.configure_columns({0: 60, 1: 140, 4: 130, 5: 120, 6: 175})
        self.table.stretch_column(2)
        self.table.stretch_column(3)
        self.root.addWidget(self.table, 1)

    def refresh(self) -> None:
        try:
            orders = self.repo.orders(
                status=self.status_combo.currentData(),
                date_from=self.date_from.value(),
                date_to=self.date_to.value(),
                customer=self.customer_edit.text().strip() or None,
            )
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка", str(exc))
            return

        self.table.clear_rows()
        for order in orders:
            row = self.table.add_row(
                [
                    order["id"],
                    fmt_datetime(order["created_at"]),
                    order["customer"],
                    order["employee"],
                    order["status_name"],
                    fmt_money(order["total"]),
                ],
                row_id=order["id"],
                center_columns=(0,),
            )
            actions = [("Изменить", lambda item=order: self._edit(item))]
            if self.is_admin:
                actions.append(("Удалить", lambda item=order: self._delete(item)))
            self.table.set_actions(row, 6, actions)

    def _apply(self) -> None:
        date_from = self.date_from.value()
        date_to = self.date_to.value()
        if date_from and date_to and date_from > date_to:
            QMessageBox.warning(self, "Проверка периода", "Дата «с» не может быть позже даты «по».")
            return
        self.refresh()

    def _reset(self) -> None:
        self.status_combo.setCurrentIndex(0)
        self.date_from.clear_value()
        self.date_to.clear_value()
        self.customer_edit.clear()
        self.refresh()

    def _add(self) -> None:
        dialog = OrderCreateDialog(self.repo, self.user["id"], parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def _edit(self, order: dict) -> None:
        dialog = OrderStatusDialog(self.repo, order, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def _delete(self, order: dict) -> None:
        if not confirm(self, f"Удалить заказ № {order['id']}?"):
            return
        self.repo.delete_order(order["id"])
        self.refresh()


# --------------------------------------------------------------------- продажи
class SalesPage(BasePage):
    title = "Продажи"

    def __init__(self, repo: Repository, user: dict, navigate=None,
                 parent: QWidget | None = None) -> None:
        super().__init__(repo, user, navigate, parent)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        add_button = primary_button("Оформить продажу")
        add_button.clicked.connect(self._add)
        toolbar.addWidget(add_button, 0, Qt.AlignmentFlag.AlignBottom)

        self.date_edit = DateEdit()
        self.date_edit.setMinimumWidth(120)
        toolbar.addWidget(caption("Дата", self.date_edit))

        self.employee_combo = QComboBox()
        self.employee_combo.setMinimumWidth(170)
        toolbar.addWidget(caption("Сотрудник", self.employee_combo))

        self.product_edit = QLineEdit()
        self.product_edit.setPlaceholderText("Название товара")
        self.product_edit.setMinimumWidth(160)
        self.product_edit.returnPressed.connect(self.refresh)
        toolbar.addWidget(caption("Товар", self.product_edit))

        filter_button = secondary_button("Фильтр")
        filter_button.clicked.connect(self.refresh)
        reset_button = secondary_button("Сбросить")
        reset_button.clicked.connect(self._reset)
        toolbar.addWidget(filter_button, 0, Qt.AlignmentFlag.AlignBottom)
        toolbar.addWidget(reset_button, 0, Qt.AlignmentFlag.AlignBottom)
        toolbar.addStretch()
        self.root.addLayout(toolbar)

        self.table = DataTable(
            ["ID", "Дата", "Товар", "Кол-во", "Цена", "Сумма", "Сотрудник"]
        )
        self.table.configure_columns({0: 60, 1: 150, 3: 80, 4: 120, 5: 120})
        self.table.stretch_column(2)
        self.root.addWidget(self.table, 1)

    def _load_employees(self) -> None:
        current = self.employee_combo.currentData()
        self.employee_combo.blockSignals(True)
        self.employee_combo.clear()
        self.employee_combo.addItem("Все сотрудники", None)
        for employee in self.repo.employee_options():
            self.employee_combo.addItem(employee["full_name"], employee["id"])
        index = self.employee_combo.findData(current)
        self.employee_combo.setCurrentIndex(max(index, 0))
        self.employee_combo.blockSignals(False)

    def refresh(self) -> None:
        self._load_employees()
        sales = self.repo.sales(
            sold_date=self.date_edit.value(),
            employee_id=self.employee_combo.currentData(),
            product=self.product_edit.text().strip() or None,
        )
        self.table.clear_rows()
        for sale in sales:
            self.table.add_row(
                [
                    sale["id"],
                    fmt_datetime(sale["sold_at"]),
                    sale["product"],
                    sale["quantity"],
                    fmt_money(sale["price"]),
                    fmt_money(sale["total"]),
                    sale["employee"],
                ],
                row_id=sale["id"],
                center_columns=(0, 3),
            )

    def _reset(self) -> None:
        self.date_edit.clear_value()
        self.employee_combo.setCurrentIndex(0)
        self.product_edit.clear()
        self.refresh()

    def _add(self) -> None:
        dialog = SaleDialog(self.repo, self.user["id"], parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted or not dialog.result:
            return
        result = dialog.result
        QMessageBox.information(
            self,
            "Продажа оформлена",
            f"Товар: {result['product']}\n"
            f"Количество: {result['quantity']} шт.\n"
            f"Сумма: {fmt_money(result['total'])}\n\n"
            "Остаток на складе уменьшен автоматически.",
        )
        self.refresh()


# ---------------------------------------------------------------------- отчёты
class ReportsPage(BasePage):
    title = "Отчёты"

    def __init__(self, repo: Repository, user: dict, navigate=None,
                 parent: QWidget | None = None) -> None:
        super().__init__(repo, user, navigate, parent)
        self.report_type = "sales"
        self._export_data: dict | None = None

        top = QHBoxLayout()
        top.setSpacing(8)
        self.type_group = QButtonGroup(self)
        self.type_group.setExclusive(True)
        self.type_buttons: dict[str, QPushButton] = {}
        for code, name in (("sales", "Продажи"), ("stock", "Остатки"), ("suppliers", "Поставщики")):
            button = QPushButton(name)
            button.setObjectName("ReportTab")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked, value=code: self._select_type(value))
            self.type_group.addButton(button)
            self.type_buttons[code] = button
            top.addWidget(button)
        self.type_buttons["sales"].setChecked(True)

        top.addSpacing(16)
        self.period_widget = QWidget()
        period_layout = QHBoxLayout(self.period_widget)
        period_layout.setContentsMargins(0, 0, 0, 0)
        period_layout.setSpacing(8)
        self.date_from = DateEdit()
        self.date_to = DateEdit()
        today = date.today()
        self.date_from.set_value(today.replace(day=1))
        self.date_to.set_value(today)
        period_layout.addWidget(caption("Период с", self.date_from))
        period_layout.addWidget(caption("по", self.date_to))
        top.addWidget(self.period_widget)

        top.addStretch()
        self.generate_button = primary_button("Сформировать")
        self.generate_button.clicked.connect(self._build_current)
        top.addWidget(self.generate_button, 0, Qt.AlignmentFlag.AlignBottom)

        self.xlsx_button = secondary_button("Экспорт XLSX")
        self.pdf_button = secondary_button("Экспорт PDF")
        self.xlsx_button.clicked.connect(lambda: self._export("xlsx"))
        self.pdf_button.clicked.connect(lambda: self._export("pdf"))
        for button in (self.xlsx_button, self.pdf_button):
            button.setEnabled(False)
        top.addWidget(self.xlsx_button, 0, Qt.AlignmentFlag.AlignBottom)
        top.addWidget(self.pdf_button, 0, Qt.AlignmentFlag.AlignBottom)
        self.root.addLayout(top)

        panel = Panel()
        self.report_title = QLabel("Отчёт")
        self.report_title.setObjectName("PanelTitle")
        self.report_subtitle = QLabel("")
        self.report_subtitle.setObjectName("Muted")
        self.chart = BarChart()
        self.totals_layout = QHBoxLayout()
        self.totals_layout.setSpacing(28)

        panel.layout_box.addWidget(self.report_title)
        panel.layout_box.addWidget(self.report_subtitle)
        panel.layout_box.addWidget(self.chart, 1)
        panel.layout_box.addLayout(self.totals_layout)
        self.root.addWidget(panel, 1)

        self.hint = QLabel("")
        self.hint.setObjectName("Muted")
        self.root.addWidget(self.hint)

        if not self.is_admin:
            self.generate_button.setEnabled(False)
            self.hint.setText("Просмотр отчётов. Формирование доступно администратору.")

    def refresh(self) -> None:
        if not self._export_data:
            self._build_report(self.report_type)

    def _select_type(self, code: str) -> None:
        self.report_type = code
        self.period_widget.setVisible(code == "sales")
        self._build_report(code)

    def _build_current(self) -> None:
        self._build_report(self.report_type)

    def _clear_totals(self) -> None:
        while self.totals_layout.count():
            item = self.totals_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def _add_total(self, label: str, value: str) -> None:
        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        caption_label = QLabel(label)
        caption_label.setObjectName("Muted")
        value_label = QLabel(value)
        value_label.setObjectName("PanelTitle")
        layout.addWidget(caption_label)
        layout.addWidget(value_label)
        self.totals_layout.addWidget(box)

    def _build_report(self, code: str) -> None:
        self.report_type = code
        self._clear_totals()
        self.report_title.setText("Отчёт")
        self.report_subtitle.setText("")
        self.chart.set_data([])

        if code == "sales":
            date_from = self.date_from.value() or date.today().replace(day=1)
            date_to = self.date_to.value() or date.today()
            if date_from > date_to:
                QMessageBox.warning(self, "Проверка периода", "Дата «с» не может быть позже даты «по».")
                return
            rows = self.repo.report_sales(date_from, date_to)
            chart = [(row["day"].strftime("%d.%m"), float(row["revenue"])) for row in rows]
            revenue = sum(float(row["revenue"]) for row in rows)
            count = sum(int(row["sales_count"]) for row in rows)
            units = sum(int(row["units"]) for row in rows)
            self.report_title.setText("Отчёт по продажам")
            self.report_subtitle.setText(
                f"Период: {fmt_date(date_from)} — {fmt_date(date_to)}"
            )
            self.chart.set_data(chart, money=True)
            self._add_total("Выручка", fmt_money(revenue))
            self._add_total("Продаж", fmt_number(count))
            self._add_total("Продано единиц", fmt_number(units))
            self._add_total("Средний чек", fmt_money(revenue / count if count else 0))
            self._export_data = {
                "title": "Отчёт по продажам",
                "subtitle": f"Период: {fmt_date(date_from)} — {fmt_date(date_to)}",
                "headers": ["Дата", "Продаж", "Единиц", "Выручка, ₽"],
                "rows": [
                    [fmt_date(row["day"]), row["sales_count"], row["units"], f"{row['revenue']:.2f}"]
                    for row in rows
                ],
                "totals": [
                    ("Выручка", f"{revenue:.2f} ₽"),
                    ("Продаж", str(count)),
                    ("Продано единиц", str(units)),
                ],
            }
        elif code == "stock":
            rows = self.repo.report_stock()
            chart = [(row["name"], float(row["units"])) for row in rows]
            total_positions = sum(int(row["products_count"]) for row in rows)
            total_units = sum(int(row["units"]) for row in rows)
            total_value = sum(float(row["value"]) for row in rows)
            self.report_title.setText("Отчёт по остаткам на складе")
            self.report_subtitle.setText(f"На дату: {fmt_date(date.today())}")
            self.chart.set_data(chart, money=False)
            self._add_total("Позиций", fmt_number(total_positions))
            self._add_total("Единиц на складе", fmt_number(total_units))
            self._add_total("Стоимость остатков", fmt_money(total_value))
            self._export_data = {
                "title": "Отчёт по остаткам на складе",
                "subtitle": f"На дату: {fmt_date(date.today())}",
                "headers": ["Категория", "Позиций", "Единиц", "Стоимость, ₽"],
                "rows": [
                    [row["name"], row["products_count"], row["units"], f"{row['value']:.2f}"]
                    for row in rows
                ],
                "totals": [
                    ("Позиций", str(total_positions)),
                    ("Единиц", str(total_units)),
                    ("Стоимость", f"{total_value:.2f} ₽"),
                ],
            }
        else:
            rows = self.repo.report_suppliers()
            chart = [(row["name"], float(row["value"])) for row in rows]
            total_positions = sum(int(row["products_count"]) for row in rows)
            total_value = sum(float(row["value"]) for row in rows)
            self.report_title.setText("Отчёт по поставщикам")
            self.report_subtitle.setText(f"На дату: {fmt_date(date.today())}")
            self.chart.set_data(chart, money=True)
            self._add_total("Поставщиков", fmt_number(len(rows)))
            self._add_total("Позиций", fmt_number(total_positions))
            self._add_total("Стоимость товара", fmt_money(total_value))
            self._export_data = {
                "title": "Отчёт по поставщикам",
                "subtitle": f"На дату: {fmt_date(date.today())}",
                "headers": ["Поставщик", "Позиций", "Единиц", "Стоимость, ₽"],
                "rows": [
                    [row["name"], row["products_count"], row["units"], f"{row['value']:.2f}"]
                    for row in rows
                ],
                "totals": [
                    ("Поставщиков", str(len(rows))),
                    ("Позиций", str(total_positions)),
                    ("Стоимость", f"{total_value:.2f} ₽"),
                ],
            }

        self.totals_layout.addStretch()
        can_export = self.is_admin and self._export_data is not None
        self.xlsx_button.setEnabled(can_export)
        self.pdf_button.setEnabled(can_export)

    def _export(self, fmt: str) -> None:
        if not self._export_data:
            return
        default_name = f"{self._export_data['title']}.{fmt}"
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить отчёт", default_name,
            "Excel (*.xlsx)" if fmt == "xlsx" else "PDF (*.pdf)",
        )
        if not path:
            return
        try:
            if fmt == "xlsx":
                export_xlsx(path, **self._export_data)
            else:
                export_pdf(path, **self._export_data)
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка экспорта", str(exc))
            return
        QMessageBox.information(self, "Готово", f"Отчёт сохранён:\n{path}")


# ---------------------------------------------------------------- пользователи
class UsersPage(BasePage):
    title = "Пользователи"

    def __init__(self, repo: Repository, user: dict, navigate=None,
                 parent: QWidget | None = None) -> None:
        super().__init__(repo, user, navigate, parent)

        toolbar = QHBoxLayout()
        add_button = primary_button("Добавить пользователя")
        add_button.clicked.connect(self._add)
        toolbar.addWidget(add_button)
        toolbar.addStretch()
        self.root.addLayout(toolbar)

        self.table = DataTable(["ID", "ФИО", "Логин", "Роль", "Действия"])
        self.table.configure_columns({0: 60, 2: 180, 3: 160, 4: 130})
        self.table.stretch_column(1)
        self.root.addWidget(self.table, 1)

    def refresh(self) -> None:
        self.table.clear_rows()
        for user in self.repo.users():
            row = self.table.add_row(
                [
                    user["id"],
                    user["full_name"],
                    user["login"],
                    ROLE_NAMES.get(user["role"], user["role"]),
                ],
                row_id=user["id"],
                center_columns=(0,),
            )
            self.table.set_actions(
                row, 4,
                [
                    ("Ред.", lambda item=user: self._edit(item)),
                    ("Удал.", lambda item=user: self._delete(item)),
                ],
            )

    def _add(self) -> None:
        dialog = UserDialog(self.repo, current_user_id=self.user["id"], parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def _edit(self, user: dict) -> None:
        dialog = UserDialog(
            self.repo, user, current_user_id=self.user["id"], parent=self
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def _delete(self, user: dict) -> None:
        if user["id"] == self.user["id"]:
            QMessageBox.warning(self, "Удаление невозможно", "Нельзя удалить собственную учётную запись.")
            return
        if not confirm(self, f"Удалить пользователя «{user['full_name']}»?"):
            return
        try:
            self.repo.delete_user(user["id"])
        except BusinessError as exc:
            QMessageBox.warning(self, "Удаление невозможно", str(exc))
            return
        self.refresh()

