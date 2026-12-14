"""Слой доступа к данным: все SQL-запросы приложения собраны здесь."""
from __future__ import annotations

from datetime import date

from psycopg import errors as pg_errors

from app.db import Database, db
from app.errors import BusinessError, ValidationError
from app.security import hash_password, needs_rehash, verify_password

LOW_STOCK_THRESHOLD = 5  # остаток, при котором товар считается «на исходе»

# Технические коды статусов заказа и их названия для интерфейса
ORDER_STATUSES: dict[str, str] = {
    "new": "Новый",
    "processing": "В обработке",
    "ready": "Готов к выдаче",
    "done": "Выполнен",
    "cancelled": "Отменён",
}

# Коды ролей и их названия для интерфейса
ROLE_NAMES: dict[str, str] = {
    "admin": "Администратор",
    "employee": "Сотрудник",
}


def status_name(code: str) -> str:
    """Переводит код статуса в понятное название."""
    return ORDER_STATUSES.get(code, code)


class Repository:
    """Все операции с базой: чтение, создание, изменение и удаление."""

    def __init__(self, database: Database | None = None) -> None:
        self.db = database or db
        self.actor: dict | None = None

    # ------------------------------------------------------ вход и права
    def set_actor(self, user: dict | None) -> None:
        """Запоминает вошедшего пользователя для проверки прав."""
        self.actor = user

    def _require_auth(self) -> None:
        """Запрещает действие, если пользователь не вошёл в систему."""
        if not self.actor:
            raise BusinessError("Требуется вход в систему.")

    def _require_admin(self) -> None:
        """Запрещает действие всем, кроме администратора."""
        if not self.actor or self.actor.get("role") != "admin":
            raise BusinessError("Недостаточно прав: действие доступно только администратору.")

    # ------------------------------------------------------------------ вход
    def authenticate(self, login: str, password: str) -> dict | None:
        """Проверяет логин и пароль. Возвращает пользователя или None."""
        login = login.strip()
        row = self.db.fetch_one(
            "SELECT id, full_name, login, password_hash, role FROM users WHERE login = %s",
            (login,),
        )
        if not row or not verify_password(password, row["password_hash"]):
            return None
        user = {
            "id": row["id"],
            "full_name": row["full_name"],
            "login": row["login"],
            "role": row["role"],
        }
        if needs_rehash(row["password_hash"]):
            # Старый PBKDF2-хеш автоматически заменяем на bcrypt.
            self.db.execute(
                "UPDATE users SET password_hash = %s WHERE id = %s",
                (hash_password(password), row["id"]),
            )
        return user

    # ------------------------------------------------------------- главная
    def dashboard_stats(self) -> dict:
        """Четыре числа для карточек на главном экране."""
        row = self.db.fetch_one(
            """
            SELECT
                (SELECT COUNT(*) FROM products) AS products_total,
                (SELECT COUNT(*) FROM orders WHERE created_at::date = CURRENT_DATE) AS orders_today,
                (SELECT COUNT(*) FROM products WHERE stock <= %s) AS low_stock,
                (SELECT COALESCE(SUM(total), 0) FROM sales
                  WHERE date_trunc('month', sold_at) = date_trunc('month', CURRENT_DATE)) AS month_revenue
            """,
            (LOW_STOCK_THRESHOLD,),
        )
        return row or {}

    def recent_sales(self, limit: int = 8) -> list[dict]:
        """Последние продажи для главного экрана."""
        return self.db.fetch_all(
            """
            SELECT s.id, s.sold_at, p.name AS product, s.quantity, s.total,
                   COALESCE(u.full_name, '—') AS employee
            FROM sales s
            JOIN products p ON p.id = s.product_id
            LEFT JOIN users u ON u.id = s.employee_id
            ORDER BY s.sold_at DESC
            LIMIT %s
            """,
            (limit,),
        )

    def low_stock_products(self, limit: int = 8) -> list[dict]:
        """Товары, которых осталось мало."""
        return self.db.fetch_all(
            """
            SELECT id, name, stock
            FROM products
            WHERE stock <= %s
            ORDER BY stock ASC, name ASC
            LIMIT %s
            """,
            (LOW_STOCK_THRESHOLD, limit),
        )

    # -------------------------------------------------------------- товары
    def _products_where(self, search: str | None, category_id: int | None,
                        supplier_id: int | None) -> tuple[str, list]:
        """Собирает условие WHERE для фильтров каталога."""
        clauses: list[str] = []
        params: list = []
        if search:
            clauses.append("(p.name ILIKE %s OR p.id::text = %s)")
            params.extend([f"%{search.strip()}%", search.strip()])
        if category_id:
            clauses.append("p.category_id = %s")
            params.append(category_id)
        if supplier_id:
            clauses.append("p.supplier_id = %s")
            params.append(supplier_id)
        return ((" WHERE " + " AND ".join(clauses)) if clauses else ""), params

    def products(self, search: str | None = None, category_id: int | None = None,
                 supplier_id: int | None = None, page: int = 1,
                 per_page: int = 10) -> tuple[list[dict], int]:
        """Страница каталога: строки и общее количество для пагинации."""
        where, params = self._products_where(search, category_id, supplier_id)
        base = """
            FROM products p
            LEFT JOIN categories c ON c.id = p.category_id
            LEFT JOIN suppliers s ON s.id = p.supplier_id
        """
        total_row = self.db.fetch_one("SELECT COUNT(*) AS cnt " + base + where, params)
        total = int(total_row["cnt"]) if total_row else 0
        rows = self.db.fetch_all(
            """
            SELECT p.id, p.name, p.category_id, p.supplier_id, p.price, p.stock,
                   p.description, p.image_path, p.created_at,
                   COALESCE(c.name, '—') AS category,
                   COALESCE(s.name, '—') AS supplier
            """
            + base
            + where
            + " ORDER BY p.id LIMIT %s OFFSET %s",
            params + [per_page, max(page - 1, 0) * per_page],
        )
        return rows, total

    def product(self, product_id: int) -> dict | None:
        """Один товар со всеми полями (для карточки и формы)."""
        return self.db.fetch_one(
            """
            SELECT p.*, COALESCE(c.name, '—') AS category, COALESCE(s.name, '—') AS supplier
            FROM products p
            LEFT JOIN categories c ON c.id = p.category_id
            LEFT JOIN suppliers s ON s.id = p.supplier_id
            WHERE p.id = %s
            """,
            (product_id,),
        )

    def create_product(self, data: dict) -> int:
        self._require_admin()
        product_id = self.db.insert_returning_id(
            """
            INSERT INTO products (name, category_id, supplier_id, price, stock, description, image_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                data["name"], data["category_id"], data["supplier_id"],
                data["price"], data["stock"], data["description"], data["image_path"],
            ),
        )
        return product_id

    def update_product(self, product_id: int, data: dict) -> None:
        self._require_admin()
        self.db.execute(
            """
            UPDATE products
               SET name = %s, category_id = %s, supplier_id = %s, price = %s,
                   stock = %s, description = %s, image_path = %s
             WHERE id = %s
            """,
            (
                data["name"], data["category_id"], data["supplier_id"],
                data["price"], data["stock"], data["description"],
                data["image_path"], product_id,
            ),
        )

    def delete_product(self, product_id: int) -> None:
        self._require_admin()
        try:
            self.db.execute("DELETE FROM products WHERE id = %s", (product_id,))
        except (pg_errors.ForeignKeyViolation, pg_errors.RestrictViolation):
            # Товар нельзя удалить, если он есть в продажах или заказах.
            raise BusinessError(
                "Нельзя удалить товар: по нему уже есть продажи или заказы."
            ) from None

    # ---------------------------------------------------------- категории
    def categories(self) -> list[dict]:
        """Категории вместе с количеством товаров в каждой."""
        return self.db.fetch_all(
            """
            SELECT c.id, c.name, c.description, COUNT(p.id) AS products_count
            FROM categories c
            LEFT JOIN products p ON p.category_id = c.id
            GROUP BY c.id
            ORDER BY c.name
            """
        )

    def create_category(self, name: str, description: str | None) -> int:
        self._require_admin()
        self._validate_name(name, "категории")
        try:
            category_id = self.db.insert_returning_id(
                "INSERT INTO categories (name, description) VALUES (%s, %s) RETURNING id",
                (name.strip(), description),
            )
        except pg_errors.UniqueViolation:
            raise BusinessError("Категория с таким наименованием уже существует.") from None
        return category_id

    def update_category(self, category_id: int, name: str, description: str | None) -> None:
        self._require_admin()
        self._validate_name(name, "категории")
        try:
            self.db.execute(
                "UPDATE categories SET name = %s, description = %s WHERE id = %s",
                (name.strip(), description, category_id),
            )
        except pg_errors.UniqueViolation:
            raise BusinessError("Категория с таким наименованием уже существует.") from None

    def delete_category(self, category_id: int) -> None:
        self._require_admin()
        try:
            self.db.execute("DELETE FROM categories WHERE id = %s", (category_id,))
        except (pg_errors.ForeignKeyViolation, pg_errors.RestrictViolation):
            # Категорию нельзя удалить, пока к ней привязаны товары.
            raise BusinessError("Нельзя удалить категорию: к ней привязаны товары.") from None

    # ---------------------------------------------------------- поставщики
    def suppliers(self) -> list[dict]:
        """Поставщики вместе с количеством их товаров."""
        return self.db.fetch_all(
            """
            SELECT s.id, s.name, s.contact_person, s.phone, s.email, s.address,
                   COUNT(p.id) AS products_count
            FROM suppliers s
            LEFT JOIN products p ON p.supplier_id = s.id
            GROUP BY s.id
            ORDER BY s.name
            """
        )

    def create_supplier(self, data: dict) -> int:
        self._require_admin()
        self._validate_name(data["name"], "поставщика")
        supplier_id = self.db.insert_returning_id(
            """
            INSERT INTO suppliers (name, contact_person, phone, email, address)
            VALUES (%s, %s, %s, %s, %s) RETURNING id
            """,
            (data["name"].strip(), data["contact_person"], data["phone"],
             data["email"], data["address"]),
        )
        return supplier_id

    def update_supplier(self, supplier_id: int, data: dict) -> None:
        self._require_admin()
        self._validate_name(data["name"], "поставщика")
        self.db.execute(
            """
            UPDATE suppliers
               SET name = %s, contact_person = %s, phone = %s, email = %s, address = %s
             WHERE id = %s
            """,
            (data["name"].strip(), data["contact_person"], data["phone"],
             data["email"], data["address"], supplier_id),
        )

    def delete_supplier(self, supplier_id: int) -> None:
        self._require_admin()
        # У товаров supplier_id станет NULL (ON DELETE SET NULL) — они не пропадут.
        self.db.execute("DELETE FROM suppliers WHERE id = %s", (supplier_id,))

    # ----------------------------------------------------------- покупатели
    def customers(self) -> list[dict]:
        """Покупатели для выпадающего списка в новом заказе."""
        return self.db.fetch_all("SELECT id, full_name, phone FROM customers ORDER BY full_name")

    # ---------------------------------------------------------------- заказы
    def orders(self, status: str | None = None, date_from: date | None = None,
               date_to: date | None = None, customer: str | None = None) -> list[dict]:
        """Список заказов с фильтрами и суммой по составу."""
        clauses: list[str] = []
        params: list = []
        if status:
            clauses.append("o.status = %s")
            params.append(status)
        if date_from:
            clauses.append("o.created_at::date >= %s")
            params.append(date_from)
        if date_to:
            clauses.append("o.created_at::date <= %s")
            params.append(date_to)
        if customer:
            clauses.append("c.full_name ILIKE %s")
            params.append(f"%{customer.strip()}%")
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        rows = self.db.fetch_all(
            """
            SELECT o.id, o.created_at, o.status, c.full_name AS customer,
                   COALESCE(u.full_name, '—') AS employee,
                   COALESCE((SELECT SUM(oi.quantity * oi.price)
                               FROM order_items oi WHERE oi.order_id = o.id), 0) AS total
            FROM orders o
            JOIN customers c ON c.id = o.customer_id
            LEFT JOIN users u ON u.id = o.employee_id
            """
            + where
            + " ORDER BY o.created_at DESC",
            params,
        )
        for row in rows:
            row["status_name"] = status_name(row["status"])
        return rows

    def update_order_status(self, order_id: int, status: str) -> None:
        self._require_auth()
        if status not in ORDER_STATUSES:
            raise BusinessError("Неизвестный статус заказа.")
        self.db.execute("UPDATE orders SET status = %s WHERE id = %s", (status, order_id))

    def delete_order(self, order_id: int) -> None:
        self._require_admin()
        # Состав заказа удалится автоматически (ON DELETE CASCADE).
        self.db.execute("DELETE FROM orders WHERE id = %s", (order_id,))

    def create_order(self, customer_id: int, employee_id: int | None,
                     status: str, items: list[tuple[int, int]]) -> int:
        self._require_auth()
        if not items:
            raise BusinessError("Добавьте в заказ хотя бы один товар.")
        if status not in ORDER_STATUSES:
            raise BusinessError("Неизвестный статус заказа.")
        with self.db.connection() as conn:
            with conn.cursor() as cur:
                # Заказ и его строки сохраняются одной транзакцией.
                cur.execute(
                    "INSERT INTO orders (customer_id, employee_id, status) "
                    "VALUES (%s, %s, %s) RETURNING id",
                    (customer_id, employee_id, status),
                )
                order_id = cur.fetchone()["id"]
                for product_id, quantity in items:
                    # Цена берётся из товара, а не из формы.
                    cur.execute(
                        "INSERT INTO order_items (order_id, product_id, quantity, price) "
                        "SELECT %s, id, %s, price FROM products WHERE id = %s",
                        (order_id, quantity, product_id),
                    )
        return order_id

    # --------------------------------------------------------------- продажи
    def sales(self, sold_date: date | None = None, employee_id: int | None = None,
              product: str | None = None) -> list[dict]:
        """Список продаж с фильтрами по дате, сотруднику и товару."""
        clauses: list[str] = []
        params: list = []
        if sold_date:
            clauses.append("s.sold_at::date = %s")
            params.append(sold_date)
        if employee_id:
            clauses.append("s.employee_id = %s")
            params.append(employee_id)
        if product:
            clauses.append("p.name ILIKE %s")
            params.append(f"%{product.strip()}%")
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        return self.db.fetch_all(
            """
            SELECT s.id, s.sold_at, p.name AS product, s.quantity, s.price, s.total,
                   COALESCE(u.full_name, '—') AS employee
            FROM sales s
            JOIN products p ON p.id = s.product_id
            LEFT JOIN users u ON u.id = s.employee_id
            """
            + where
            + " ORDER BY s.sold_at DESC",
            params,
        )

    def create_sale(self, product_id: int, quantity: int, employee_id: int | None) -> dict:
        self._require_auth()
        if quantity <= 0:
            raise BusinessError("Количество должно быть больше нуля.")
        with self.db.connection() as conn:
            with conn.cursor() as cur:
                # FOR UPDATE блокирует товар, чтобы остаток не ушёл в минус
                # при одновременной продаже с другого компьютера.
                cur.execute(
                    "SELECT id, name, price, stock FROM products WHERE id = %s FOR UPDATE",
                    (product_id,),
                )
                product = cur.fetchone()
                if not product:
                    raise BusinessError("Товар не найден.")
                if product["stock"] < quantity:
                    raise BusinessError(
                        f"Недостаточно товара на складе: остаток {product['stock']} шт."
                    )
                total = product["price"] * quantity
                cur.execute(
                    "UPDATE products SET stock = stock - %s WHERE id = %s",
                    (quantity, product_id),
                )
                cur.execute(
                    """
                    INSERT INTO sales (product_id, employee_id, quantity, price, total)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (product_id, employee_id, quantity, product["price"], total),
                )
                return {
                    "product": product["name"],
                    "quantity": quantity,
                    "total": total,
                }

    # ---------------------------------------------------------- пользователи
    def users(self) -> list[dict]:
        """Список учётных записей (без хешей паролей)."""
        return self.db.fetch_all(
            """
            SELECT id, full_name, login, role, created_at
            FROM users ORDER BY role, full_name
            """
        )

    def employee_options(self) -> list[dict]:
        """Сотрудники для фильтра продаж."""
        return self.db.fetch_all("SELECT id, full_name FROM users ORDER BY full_name")

    def create_user(self, full_name: str, login: str, role: str, password: str) -> int:
        self._require_admin()
        self._validate_user(full_name, login, role, password, password_required=True)
        try:
            user_id = self.db.insert_returning_id(
                """
                INSERT INTO users (full_name, login, password_hash, role)
                VALUES (%s, %s, %s, %s) RETURNING id
                """,
                (full_name.strip(), login.strip(), hash_password(password), role),
            )
        except pg_errors.UniqueViolation:
            raise BusinessError("Пользователь с таким логином уже существует.") from None
        return user_id

    def update_user(self, user_id: int, full_name: str, login: str, role: str,
                    password: str | None = None) -> None:
        self._require_admin()
        self._validate_user(full_name, login, role, password or "", password_required=False)
        try:
            if password:
                # Пароль меняем только если поле заполнено.
                self.db.execute(
                    "UPDATE users SET full_name = %s, login = %s, role = %s, "
                    "password_hash = %s WHERE id = %s",
                    (full_name.strip(), login.strip(), role,
                     hash_password(password), user_id),
                )
            else:
                self.db.execute(
                    "UPDATE users SET full_name = %s, login = %s, role = %s WHERE id = %s",
                    (full_name.strip(), login.strip(), role, user_id),
                )
        except pg_errors.UniqueViolation:
            raise BusinessError("Пользователь с таким логином уже существует.") from None

    def delete_user(self, user_id: int) -> None:
        self._require_admin()
        row = self.db.fetch_one("SELECT role FROM users WHERE id = %s", (user_id,))
        if not row:
            return
        if row["role"] == "admin":
            # Нельзя остаться без администратора — иначе некому управлять системой.
            admins = self.db.fetch_one(
                "SELECT COUNT(*) AS cnt FROM users WHERE role = 'admin'"
            )
            if admins and int(admins["cnt"]) <= 1:
                raise BusinessError("Нельзя удалить единственного администратора.")
        self.db.execute("DELETE FROM users WHERE id = %s", (user_id,))

    # ---------------------------------------------------------------- отчёты
    def report_sales(self, date_from: date, date_to: date) -> list[dict]:
        """Продажи, сгруппированные по дням, за период."""
        return self.db.fetch_all(
            """
            SELECT s.sold_at::date AS day, COUNT(*) AS sales_count,
                   COALESCE(SUM(s.quantity), 0) AS units,
                   COALESCE(SUM(s.total), 0) AS revenue
            FROM sales s
            WHERE s.sold_at::date BETWEEN %s AND %s
            GROUP BY s.sold_at::date
            ORDER BY day
            """,
            (date_from, date_to),
        )

    def report_stock(self) -> list[dict]:
        """Остатки и стоимость склада по категориям."""
        return self.db.fetch_all(
            """
            SELECT COALESCE(c.name, 'Без категории') AS name,
                   COUNT(p.id) AS products_count,
                   COALESCE(SUM(p.stock), 0) AS units,
                   COALESCE(SUM(p.stock * p.price), 0) AS value
            FROM products p
            LEFT JOIN categories c ON c.id = p.category_id
            GROUP BY c.name
            ORDER BY units DESC
            """
        )

    def report_suppliers(self) -> list[dict]:
        """Стоимость товаров в разрезе поставщиков."""
        return self.db.fetch_all(
            """
            SELECT COALESCE(s.name, 'Без поставщика') AS name,
                   COUNT(p.id) AS products_count,
                   COALESCE(SUM(p.stock), 0) AS units,
                   COALESCE(SUM(p.stock * p.price), 0) AS value
            FROM products p
            LEFT JOIN suppliers s ON s.id = p.supplier_id
            GROUP BY s.name
            ORDER BY value DESC
            """
        )

    # -------------------------------------------------------- проверки форм
    @staticmethod
    def _validate_name(value: str, entity: str) -> None:
        if not value or not value.strip():
            raise ValidationError(f"Укажите наименование {entity}.")

    @staticmethod
    def _validate_user(full_name: str, login: str, role: str, password: str,
                       password_required: bool) -> None:
        if not full_name or not full_name.strip():
            raise ValidationError("Укажите ФИО пользователя.")
        if not login or not login.strip():
            raise ValidationError("Укажите логин пользователя.")
        if role not in ROLE_NAMES:
            raise ValidationError("Выберите роль пользователя.")
        if password_required and not password:
            raise ValidationError("Укажите пароль пользователя.")
        if password and len(password) < 5:
            raise ValidationError("Пароль должен содержать не менее 5 символов.")
