"""Главное окно приложения: экран входа и оболочка с разделами."""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.repositories import ROLE_NAMES, Repository
from app.ui.pages import (
    BasePage,
    CategoriesPage,
    DashboardPage,
    OrdersPage,
    ProductsPage,
    ReportsPage,
    SalesPage,
    SuppliersPage,
    UsersPage,
)

# (код раздела, название в меню, класс экрана) — один список для меню и страниц
NAV_ITEMS = [
    ("dashboard", "Главная", DashboardPage),
    ("products", "Товары", ProductsPage),
    ("categories", "Категории", CategoriesPage),
    ("suppliers", "Поставщики", SuppliersPage),
    ("orders", "Заказы", OrdersPage),
    ("sales", "Продажи", SalesPage),
    ("reports", "Отчёты", ReportsPage),
    ("users", "Пользователи", UsersPage),
]


class LoginView(QWidget):
    loggedIn = pyqtSignal(dict)

    def __init__(self, repo: Repository, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repo = repo

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addStretch()

        card_row = QHBoxLayout()
        card_row.addStretch()

        card = QFrame()
        card.setObjectName("LoginCard")
        card.setFixedWidth(420)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(36, 34, 36, 32)
        card_layout.setSpacing(12)

        logo = QLabel("ЗООМАГАЗИН")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet("font-size: 26px; font-weight: 700; letter-spacing: 3px;")
        subtitle = QLabel("Информационная система зоомагазина")
        subtitle.setObjectName("Muted")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading = QLabel("Вход в систему")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setStyleSheet("font-size: 15px; font-weight: 600; margin-top: 10px;")

        card_layout.addWidget(logo)
        card_layout.addWidget(subtitle)
        card_layout.addWidget(heading)
        card_layout.addSpacing(6)

        self.login_edit = QLineEdit()
        self.login_edit.setPlaceholderText("Логин")
        self.login_edit.setMinimumHeight(40)
        self.password_edit = QLineEdit()
        self.password_edit.setPlaceholderText("Пароль")
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.setMinimumHeight(40)
        self.password_edit.returnPressed.connect(self._try_login)
        self.login_edit.returnPressed.connect(self.password_edit.setFocus)

        card_layout.addWidget(self.login_edit)
        card_layout.addWidget(self.password_edit)

        self.error_label = QLabel("")
        self.error_label.setObjectName("Error")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        card_layout.addWidget(self.error_label)

        self.login_button = QPushButton("Войти")
        self.login_button.setObjectName("Primary")
        self.login_button.setMinimumHeight(42)
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_button.clicked.connect(self._try_login)
        card_layout.addWidget(self.login_button)

        hint = QLabel("Доступ только для сотрудников магазина")
        hint.setObjectName("Muted")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet("font-size: 11px;")
        card_layout.addWidget(hint)

        card_row.addWidget(card)
        card_row.addStretch()
        outer.addLayout(card_row)
        outer.addStretch()

    def reset(self) -> None:
        self.login_edit.clear()
        self.password_edit.clear()
        self.error_label.hide()
        self.login_edit.setFocus()

    def _try_login(self) -> None:
        login = self.login_edit.text().strip()
        password = self.password_edit.text()
        if not login or not password:
            self._show_error("Введите логин и пароль.")
            return
        try:
            user = self.repo.authenticate(login, password)
        except Exception as exc:
            self._show_error(f"Нет связи с базой данных: {exc}")
            return
        if not user:
            self._show_error("Неверный логин или пароль.")
            self.password_edit.selectAll()
            self.password_edit.setFocus()
            return
        self.error_label.hide()
        self.password_edit.clear()
        self.loggedIn.emit(user)

    def _show_error(self, text: str) -> None:
        self.error_label.setText(text)
        self.error_label.show()


class ShellView(QWidget):
    logoutRequested = pyqtSignal()

    def __init__(self, repo: Repository, user: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        self.user = user

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QFrame()
        header.setObjectName("Header")
        header.setFixedHeight(64)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(24, 0, 24, 0)
        header_layout.setSpacing(0)

        left = QWidget()
        left.setFixedWidth(260)
        left_layout = QHBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        logo = QLabel("ЗООМАГАЗИН")
        logo.setObjectName("Logo")
        left_layout.addWidget(logo)
        left_layout.addStretch()
        header_layout.addWidget(left)

        self.section_label = QLabel("Главная")
        self.section_label.setObjectName("SectionTitle")
        self.section_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.addWidget(self.section_label, 1)

        right = QWidget()
        right.setFixedWidth(260)
        right_layout = QHBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)
        right_layout.addStretch()
        self.role_label = QLabel(ROLE_NAMES.get(user["role"], user["role"]))
        self.role_label.setObjectName("RoleLabel")
        right_layout.addWidget(self.role_label)
        logout_button = QPushButton("Выход")
        logout_button.setObjectName("Secondary")
        logout_button.setCursor(Qt.CursorShape.PointingHandCursor)
        logout_button.clicked.connect(self.logoutRequested.emit)
        right_layout.addWidget(logout_button)
        header_layout.addWidget(right)

        root.addWidget(header)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(230)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(14, 18, 14, 16)
        sidebar_layout.setSpacing(4)

        self.nav_buttons: dict[str, QPushButton] = {}
        for key, title, _page_class in NAV_ITEMS:
            if key == "users" and user["role"] != "admin":
                continue
            button = QPushButton(title)
            button.setObjectName("NavButton")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, name=key: self.navigate(name))
            self.nav_buttons[key] = button
            sidebar_layout.addWidget(button)

        sidebar_layout.addStretch()
        body.addWidget(sidebar)

        self.stack = QStackedWidget()
        body.addWidget(self.stack, 1)
        root.addLayout(body, 1)

        self.pages: dict[str, BasePage] = {}
        for key, _title, page_class in NAV_ITEMS:
            if key == "users" and user["role"] != "admin":
                continue
            page = page_class(repo, user, navigate=self.navigate)
            self.pages[key] = page
            self.stack.addWidget(page)

        self.navigate("dashboard")

    def navigate(self, key: str) -> None:
        page = self.pages.get(key)
        if not page:
            return
        self.stack.setCurrentWidget(page)
        self.section_label.setText(page.title)
        for name, button in self.nav_buttons.items():
            button.setProperty("active", name == key)
            button.style().unpolish(button)
            button.style().polish(button)
        try:
            page.refresh()
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка", f"Не удалось загрузить раздел: {exc}")


class MainWindow(QMainWindow):
    """Окно приложения: вход и рабочая область открываются на весь экран."""

    WORK_MIN_SIZE = (1280, 720)

    def __init__(self, repo: Repository | None = None) -> None:
        super().__init__()
        self.repo = repo or Repository()
        self.setWindowTitle("Информационная система «Зоомагазин»")
        self.setMinimumSize(480, 520)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.login_view = LoginView(self.repo)
        self.login_view.loggedIn.connect(self._on_login)
        self.stack.addWidget(self.login_view)
        self.shell: ShellView | None = None

    def _fit_work_area(self) -> None:
        """Разворачивает рабочее окно на весь доступный экран."""
        screen = self.screen()
        if screen is not None:
            geometry = screen.availableGeometry()
            self.setMinimumSize(
                min(self.WORK_MIN_SIZE[0], geometry.width()),
                min(self.WORK_MIN_SIZE[1], geometry.height()),
            )
        self.showMaximized()

    def _on_login(self, user: dict) -> None:
        self.repo.set_actor(user)
        if self.shell is not None:
            self.stack.removeWidget(self.shell)
            self.shell.deleteLater()
        self.shell = ShellView(self.repo, user)
        self.shell.logoutRequested.connect(self._on_logout)
        self.stack.addWidget(self.shell)
        self.stack.setCurrentWidget(self.shell)
        self._fit_work_area()

    def _on_logout(self) -> None:
        self.repo.set_actor(None)
        if self.shell is not None:
            self.stack.removeWidget(self.shell)
            self.shell.deleteLater()
            self.shell = None
        self.login_view.reset()
        self.stack.setCurrentWidget(self.login_view)
        # Экран входа тоже остаётся на весь экран.
        self.setMinimumSize(480, 520)
        self.showMaximized()
