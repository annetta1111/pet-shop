"""Диалоговые окна: формы товаров, категорий, поставщиков, заказов, продаж, пользователей."""
from __future__ import annotations

import os

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.errors import BusinessError, ValidationError
from app.repositories import ORDER_STATUSES, ROLE_NAMES, Repository
from app.ui.widgets import (
    DataTable,
    FormDialog,
    fmt_money,
)

IMAGE_FILTER = "Изображения (*.png *.jpg *.jpeg);;Все файлы (*.*)"


class ProductDialog(FormDialog):
    """Форма добавления и редактирования товара."""

    def __init__(self, repo: Repository, product_id: int | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__("Редактирование товара" if product_id else "Новый товар", parent, width=700)
        self.repo = repo
        self.product_id = product_id

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Например: Корм для кошек, 2 кг")
        self.name_edit.setMaximumWidth(470)

        self.category_combo = QComboBox()
        for category in repo.categories():
            self.category_combo.addItem(category["name"], category["id"])

        self.supplier_combo = QComboBox()
        self.supplier_combo.setMinimumWidth(430)
        self.supplier_combo.addItem("— не указан —", None)
        for supplier in repo.suppliers():
            self.supplier_combo.addItem(supplier["name"], supplier["id"])

        self.price_spin = QDoubleSpinBox()
        self.price_spin.setRange(0, 10_000_000)
        self.price_spin.setDecimals(2)
        self.price_spin.setSingleStep(10)
        self.price_spin.setSuffix(" ₽")

        self.stock_spin = QSpinBox()
        self.stock_spin.setRange(0, 1_000_000)
        self.stock_spin.setSuffix(" шт.")

        self.description_edit = QTextEdit()
        self.description_edit.setFixedHeight(80)
        self.description_edit.setPlaceholderText("Краткое описание товара")

        self.image_edit = QLineEdit()
        self.image_edit.setReadOnly(True)
        self.image_edit.setPlaceholderText("PNG или JPG")
        image_button = QPushButton("Выбрать…")
        image_button.setObjectName("Small")
        image_button.clicked.connect(self._choose_image)
        image_row = QWidget()
        image_layout = QHBoxLayout(image_row)
        image_layout.setContentsMargins(0, 0, 0, 0)
        image_layout.setSpacing(6)
        image_layout.addWidget(self.image_edit, 1)
        image_layout.addWidget(image_button)

        self.preview = QLabel("Нет изображения")
        self.preview.setObjectName("Muted")
        self.preview.setFixedHeight(56)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        self.add_field("Наименование *", self.name_edit)
        self.add_field("Категория *", self.category_combo)
        self.add_field("Поставщик", self.supplier_combo)
        self.add_field("Цена", self.price_spin)
        self.add_field("Остаток на складе", self.stock_spin)
        self.add_field("Описание", self.description_edit)
        self.add_field("Изображение", image_row)
        self.add_field("", self.preview)

        if product_id:
            self._load(product_id)

    def _load(self, product_id: int) -> None:
        product = self.repo.product(product_id)
        if not product:
            raise BusinessError("Товар не найден.")
        self.name_edit.setText(product["name"])
        index = self.category_combo.findData(product["category_id"])
        if index >= 0:
            self.category_combo.setCurrentIndex(index)
        index = self.supplier_combo.findData(product["supplier_id"])
        if index >= 0:
            self.supplier_combo.setCurrentIndex(index)
        self.price_spin.setValue(float(product["price"]))
        self.stock_spin.setValue(int(product["stock"]))
        self.description_edit.setPlainText(product["description"] or "")
        self.image_edit.setText(product["image_path"] or "")
        self._update_preview()

    def _choose_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Выберите изображение", "", IMAGE_FILTER)
        if path:
            self.image_edit.setText(path)
            self._update_preview()

    def _update_preview(self) -> None:
        path = self.image_edit.text().strip()
        if path and os.path.exists(path):
            pixmap = QPixmap(path)
            if not pixmap.isNull():
                self.preview.setPixmap(
                    pixmap.scaledToHeight(56, Qt.TransformationMode.SmoothTransformation)
                )
                return
        self.preview.setText("Нет изображения")
        self.preview.setPixmap(QPixmap())

    def save(self) -> bool:
        if not self.name_edit.text().strip():
            raise ValidationError("Укажите наименование товара.")
        if self.category_combo.currentData() is None:
            raise ValidationError("Выберите категорию товара.")
        if self.price_spin.value() <= 0:
            raise ValidationError("Цена товара должна быть больше нуля.")

        data = {
            "name": self.name_edit.text().strip(),
            "category_id": self.category_combo.currentData(),
            "supplier_id": self.supplier_combo.currentData(),
            "price": self.price_spin.value(),
            "stock": self.stock_spin.value(),
            "description": self.description_edit.toPlainText().strip() or None,
            "image_path": self.image_edit.text().strip() or None,
        }
        if self.product_id:
            self.repo.update_product(self.product_id, data)
        else:
            self.repo.create_product(data)
        return True


class ProductViewDialog(QDialog):
    """Карточка товара для просмотра."""

    def __init__(self, product: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Карточка товара")
        self.setModal(True)
        self.setMinimumWidth(480)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        title = QLabel(product["name"])
        title.setObjectName("DialogTitle")
        title.setWordWrap(True)
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(10)
        form.addRow("ID", QLabel(str(product["id"])))
        form.addRow("Категория", QLabel(product["category"]))
        form.addRow("Поставщик", QLabel(product["supplier"]))
        form.addRow("Цена", QLabel(fmt_money(product["price"])))
        form.addRow("Остаток", QLabel(f"{product['stock']} шт."))
        description = QLabel(product["description"] or "—")
        description.setWordWrap(True)
        form.addRow("Описание", description)
        layout.addLayout(form)

        path = product.get("image_path")
        if path and os.path.exists(path):
            pixmap = QPixmap(path)
            if not pixmap.isNull():
                image = QLabel()
                image.setPixmap(
                    pixmap.scaled(220, 160, Qt.AspectRatioMode.KeepAspectRatio,
                                  Qt.TransformationMode.SmoothTransformation)
                )
                layout.addWidget(image)

        layout.addStretch()
        buttons = QHBoxLayout()
        buttons.addStretch()
        close_button = QPushButton("Закрыть")
        close_button.setObjectName("Primary")
        close_button.clicked.connect(self.accept)
        buttons.addWidget(close_button)
        layout.addLayout(buttons)


class CategoryDialog(FormDialog):
    """Форма категории: наименование и описание."""

    def __init__(self, repo: Repository, category: dict | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__("Редактирование категории" if category else "Новая категория", parent)
        self.repo = repo
        self.category = category

        self.name_edit = QLineEdit()
        self.description_edit = QTextEdit()
        self.description_edit.setFixedHeight(90)

        self.add_field("Наименование *", self.name_edit)
        self.add_field("Описание", self.description_edit)

        if category:
            self.name_edit.setText(category["name"])
            self.description_edit.setPlainText(category["description"] or "")

    def save(self) -> bool:
        if not self.name_edit.text().strip():
            raise ValidationError("Укажите наименование категории.")
        if self.category:
            self.repo.update_category(
                self.category["id"], self.name_edit.text(), self.description_edit.toPlainText().strip() or None
            )
        else:
            self.repo.create_category(
                self.name_edit.text(), self.description_edit.toPlainText().strip() or None
            )
        return True


class SupplierDialog(FormDialog):
    """Форма поставщика: контакты и адрес."""

    def __init__(self, repo: Repository, supplier: dict | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__("Редактирование поставщика" if supplier else "Новый поставщик", parent)
        self.repo = repo
        self.supplier = supplier

        self.name_edit = QLineEdit()
        self.contact_edit = QLineEdit()
        self.phone_edit = QLineEdit()
        self.email_edit = QLineEdit()
        self.address_edit = QLineEdit()

        self.add_field("Наименование *", self.name_edit)
        self.add_field("Контактное лицо", self.contact_edit)
        self.add_field("Телефон", self.phone_edit)
        self.add_field("Электронная почта", self.email_edit)
        self.add_field("Адрес", self.address_edit)

        if supplier:
            self.name_edit.setText(supplier["name"])
            self.contact_edit.setText(supplier["contact_person"] or "")
            self.phone_edit.setText(supplier["phone"] or "")
            self.email_edit.setText(supplier["email"] or "")
            self.address_edit.setText(supplier["address"] or "")

    def save(self) -> bool:
        if not self.name_edit.text().strip():
            raise ValidationError("Укажите наименование поставщика.")
        data = {
            "name": self.name_edit.text(),
            "contact_person": self.contact_edit.text().strip() or None,
            "phone": self.phone_edit.text().strip() or None,
            "email": self.email_edit.text().strip() or None,
            "address": self.address_edit.text().strip() or None,
        }
        if self.supplier:
            self.repo.update_supplier(self.supplier["id"], data)
        else:
            self.repo.create_supplier(data)
        return True


class SaleDialog(FormDialog):
    """Оформление продажи: товар, количество и итоговая сумма."""

    def __init__(self, repo: Repository, employee_id: int,
                 parent: QWidget | None = None) -> None:
        super().__init__("Оформление продажи", parent)
        self.repo = repo
        self.employee_id = employee_id
        self.result: dict | None = None

        self.products: dict[int, dict] = {}
        self.product_combo = QComboBox()
        rows, _ = repo.products(per_page=1000)
        for product in rows:
            if int(product["stock"]) <= 0:
                continue
            self.products[product["id"]] = product
            self.product_combo.addItem(
                f"{product['name']} — {fmt_money(product['price'])} (остаток {product['stock']} шт.)",
                product["id"],
            )

        self.quantity_spin = QSpinBox()
        self.quantity_spin.setRange(1, 1)
        self.quantity_spin.valueChanged.connect(self._update_total)

        self.total_label = QLabel("0,00 ₽")
        self.total_label.setObjectName("DialogTitle")

        self.add_field("Товар", self.product_combo)
        self.add_field("Количество", self.quantity_spin)
        self.add_field("Итого", self.total_label)

        self.product_combo.currentIndexChanged.connect(self._on_product_changed)
        self._on_product_changed()

        if not self.products:
            self.save_button.setEnabled(False)
            self.show_error("Нет товаров с положительным остатком на складе.")

    def _current_product(self) -> dict | None:
        product_id = self.product_combo.currentData()
        return self.products.get(product_id)

    def _on_product_changed(self) -> None:
        product = self._current_product()
        if not product:
            return
        self.quantity_spin.setMaximum(int(product["stock"]))
        self.quantity_spin.setValue(1)
        self._update_total()

    def _update_total(self) -> None:
        product = self._current_product()
        if not product:
            self.total_label.setText("0,00 ₽")
            return
        total = product["price"] * self.quantity_spin.value()
        self.total_label.setText(fmt_money(total))

    def save(self) -> bool:
        product = self._current_product()
        if not product:
            raise ValidationError("Выберите товар.")
        self.result = self.repo.create_sale(
            product["id"], self.quantity_spin.value(), self.employee_id
        )
        return True


class OrderStatusDialog(FormDialog):
    """Смена статуса существующего заказа."""

    def __init__(self, repo: Repository, order: dict, parent: QWidget | None = None) -> None:
        super().__init__(f"Заказ № {order['id']}", parent)
        self.repo = repo
        self.order = order

        self.status_combo = QComboBox()
        for code, name in ORDER_STATUSES.items():
            self.status_combo.addItem(name, code)
        index = self.status_combo.findData(order["status"])
        if index >= 0:
            self.status_combo.setCurrentIndex(index)

        info = QLabel(f"Покупатель: {order['customer']}   ·   Сумма: {fmt_money(order['total'])}")
        info.setObjectName("Muted")
        info.setWordWrap(True)

        self.add_field("Статус заказа", self.status_combo)
        self.add_field("", info)

    def save(self) -> bool:
        self.repo.update_order_status(self.order["id"], self.status_combo.currentData())
        return True


class OrderCreateDialog(FormDialog):
    """Новый заказ: покупатель, статус и несколько товаров."""

    def __init__(self, repo: Repository, employee_id: int,
                 parent: QWidget | None = None) -> None:
        super().__init__("Новый заказ", parent, width=620)
        self.repo = repo
        self.employee_id = employee_id
        self.items: list[dict] = []

        self.customer_combo = QComboBox()
        self.customers = repo.customers()
        for customer in self.customers:
            self.customer_combo.addItem(customer["full_name"], customer["id"])

        self.status_combo = QComboBox()
        for code, name in ORDER_STATUSES.items():
            self.status_combo.addItem(name, code)

        self.add_field("Покупатель *", self.customer_combo)
        self.add_field("Статус", self.status_combo)

        self.products: dict[int, dict] = {}
        self.product_combo = QComboBox()
        rows, _ = repo.products(per_page=1000)
        for product in rows:
            self.products[product["id"]] = product
            self.product_combo.addItem(
                f"{product['name']} — {fmt_money(product['price'])}", product["id"]
            )

        self.quantity_spin = QSpinBox()
        self.quantity_spin.setRange(1, 999)

        add_button = QPushButton("Добавить")
        add_button.setObjectName("Small")
        add_button.clicked.connect(self._add_item)

        add_row = QWidget()
        add_layout = QHBoxLayout(add_row)
        add_layout.setContentsMargins(0, 0, 0, 0)
        add_layout.setSpacing(6)
        add_layout.addWidget(self.product_combo, 1)
        add_layout.addWidget(self.quantity_spin)
        add_layout.addWidget(add_button)

        self.items_table = DataTable(["Товар", "Кол-во", "Цена", "Сумма"])
        self.items_table.setMinimumHeight(190)
        self.items_table.configure_columns({0: 300, 1: 70, 2: 110})
        self.items_table.stretch_column(3)

        remove_button = QPushButton("Убрать выбранную строку")
        remove_button.setObjectName("SmallDanger")
        remove_button.clicked.connect(self._remove_item)
        remove_row = QHBoxLayout()
        remove_row.addStretch()
        remove_row.addWidget(remove_button)

        self.total_label = QLabel("Итого: 0,00 ₽")
        self.total_label.setObjectName("PanelTitle")

        caption = QLabel("Состав заказа")
        caption.setObjectName("PanelTitle")

        self.add_full_width(caption)
        self.add_full_width(add_row)
        self.add_full_width(self.items_table)
        self.root.addLayout(remove_row)
        self.add_full_width(self.total_label)

        if not self.products:
            self.save_button.setEnabled(False)
            self.show_error("В каталоге нет товаров.")
        if not self.customers:
            self.save_button.setEnabled(False)
            self.show_error("В системе нет покупателей.")

    def _refresh_items(self) -> None:
        self.items_table.clear_rows()
        total = 0
        for item in self.items:
            amount = item["price"] * item["quantity"]
            total += amount
            self.items_table.add_row(
                [item["name"], item["quantity"], fmt_money(item["price"]), fmt_money(amount)],
                center_columns=(1,),
            )
        self.total_label.setText(f"Итого: {fmt_money(total)}")

    def _add_item(self) -> None:
        product_id = self.product_combo.currentData()
        if not product_id:
            return
        product = self.products[product_id]
        quantity = self.quantity_spin.value()
        for item in self.items:
            if item["product_id"] == product_id:
                item["quantity"] += quantity
                break
        else:
            self.items.append(
                {
                    "product_id": product_id,
                    "name": product["name"],
                    "price": product["price"],
                    "quantity": quantity,
                }
            )
        self._refresh_items()

    def _remove_item(self) -> None:
        row = self.items_table.currentRow()
        if row < 0 or row >= len(self.items):
            return
        del self.items[row]
        self._refresh_items()

    def save(self) -> bool:
        if not self.items:
            raise ValidationError("Добавьте в заказ хотя бы один товар.")
        if self.customer_combo.currentData() is None:
            raise ValidationError("Выберите покупателя.")
        self.repo.create_order(
            self.customer_combo.currentData(),
            self.employee_id,
            self.status_combo.currentData(),
            [(item["product_id"], item["quantity"]) for item in self.items],
        )
        return True


class UserDialog(FormDialog):
    """Добавление и редактирование учётной записи."""

    def __init__(self, repo: Repository, user: dict | None = None,
                 current_user_id: int | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__("Редактирование пользователя" if user else "Новый пользователь", parent)
        self.repo = repo
        self.user = user
        self.current_user_id = current_user_id

        self.full_name_edit = QLineEdit()
        self.login_edit = QLineEdit()

        self.role_combo = QComboBox()
        for code, name in ROLE_NAMES.items():
            self.role_combo.addItem(name, code)

        self.password_edit = QLineEdit()
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        if user:
            self.password_edit.setPlaceholderText("Оставьте пустым, чтобы не менять")

        self.add_field("ФИО *", self.full_name_edit)
        self.add_field("Логин *", self.login_edit)
        self.add_field("Роль *", self.role_combo)
        self.add_field("Пароль" + ("" if user else " *"), self.password_edit)

        if user:
            self.full_name_edit.setText(user["full_name"])
            self.login_edit.setText(user["login"])
            index = self.role_combo.findData(user["role"])
            if index >= 0:
                self.role_combo.setCurrentIndex(index)

    def save(self) -> bool:
        role = self.role_combo.currentData()
        if self.user:
            if (self.user["id"] == self.current_user_id
                    and role != self.user["role"]):
                raise BusinessError("Нельзя изменить собственную роль.")
            self.repo.update_user(
                self.user["id"], self.full_name_edit.text(), self.login_edit.text(),
                role, self.password_edit.text() or None,
            )
        else:
            self.repo.create_user(
                self.full_name_edit.text(), self.login_edit.text(), role,
                self.password_edit.text(),
            )
        return True
