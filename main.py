"""Точка входа приложения «Зоомагазин»."""
from __future__ import annotations

import sys
import traceback

from PyQt6.QtWidgets import QApplication, QMessageBox

from app.db import Database
from app.repositories import Repository
from app.ui.main_window import MainWindow
from app.ui.styles import APP_QSS


def show_unexpected_error(exc_type, exc, tb) -> None:
    """Показывает ошибку в окне вместо аварийного закрытия программы."""
    traceback.print_exception(exc_type, exc, tb)
    QMessageBox.critical(None, "Неожиданная ошибка", f"Произошла ошибка:\n{exc}")


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Зоомагазин")
    app.setOrganizationName("Колледж ВятГУ")
    app.setStyle("Fusion")  # единый вид элементов на разных версиях Windows
    app.setStyleSheet(APP_QSS)
    sys.excepthook = show_unexpected_error  # страховка от вылетов

    database = Database()
    try:
        database.ping()  # проверяем связь с PostgreSQL до открытия окна
    except Exception as exc:
        QMessageBox.critical(
            None,
            "Нет подключения к базе данных",
            "Не удалось подключиться к PostgreSQL.\n\n"
            "1. Проверьте, что служба PostgreSQL запущена.\n"
            "2. Проверьте параметры в файле .env.\n"
            "3. При первом запуске выполните: python init_db.py\n\n"
            f"Техническая информация: {exc}",
        )
        return 1

    window = MainWindow(Repository(database))
    window.showMaximized()  # окно входа сразу открывается на весь экран
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

