"""Создание базы данных, схемы, ролей и тестовых данных.

Использование:
    python init_db.py                # создать БД, если её нет, и залить данные
    python init_db.py --reset        # удалить и создать БД заново
    python init_db.py --password ... # пароль администратора PostgreSQL

Приложение работает под ограниченной ролью DB_USER (pet_shop_app),
а схему и роли создаёт администратор DB_ADMIN_USER (postgres).
"""
from __future__ import annotations

import argparse
import getpass
import sys

import psycopg
from psycopg import sql

from app.config import BASE_DIR, settings

SQL_DIR = BASE_DIR / "sql"


def read_sql(name: str) -> str:
    return (SQL_DIR / name).read_text(encoding="utf-8")


def database_exists(conn: psycopg.Connection, name: str) -> bool:
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,))
        return cur.fetchone() is not None


def ensure_app_role(conn: psycopg.Connection, role: str, password: str) -> None:
    """Создаёт или обновляет пароль ограниченной роли приложения."""
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
        if cur.fetchone():
            cur.execute(
                sql.SQL("ALTER ROLE {} WITH LOGIN PASSWORD {}").format(
                    sql.Identifier(role), sql.Literal(password)
                )
            )
            print(f"Роль «{role}» уже существует — пароль обновлён.")
        else:
            cur.execute(
                sql.SQL(
                    "CREATE ROLE {} LOGIN PASSWORD {} "
                    "NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT"
                ).format(sql.Identifier(role), sql.Literal(password))
            )
            print(f"Создана ограниченная роль «{role}».")


def main() -> int:
    parser = argparse.ArgumentParser(description="Инициализация БД «Зоомагазин»")
    parser.add_argument("--host", default=settings.db_host)
    parser.add_argument("--port", type=int, default=settings.db_port)
    parser.add_argument("--user", default=settings.db_admin_user)
    parser.add_argument("--password", default=settings.db_admin_password)
    parser.add_argument("--dbname", default=settings.db_name)
    parser.add_argument("--reset", action="store_true", help="удалить существующую БД")
    args = parser.parse_args()

    password = args.password or getpass.getpass("Пароль администратора PostgreSQL: ")
    base = dict(host=args.host, port=args.port, user=args.user, password=password)

    print(f"Подключение к PostgreSQL {args.host}:{args.port} ...")
    try:
        admin = psycopg.connect(dbname="postgres", autocommit=True, **base)
    except psycopg.OperationalError as exc:
        print(f"\nНе удалось подключиться к серверу PostgreSQL.\n{exc}")
        print("Проверьте, что служба PostgreSQL запущена и пароль указан верно.")
        return 1

    try:
        if args.reset and database_exists(admin, args.dbname):
            print(f"Удаление базы данных «{args.dbname}» ...")
            with admin.cursor() as cur:
                cur.execute(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = %s AND pid <> pg_backend_pid()",
                    (args.dbname,),
                )
                cur.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(args.dbname)))

        if not database_exists(admin, args.dbname):
            print(f"Создание базы данных «{args.dbname}» ...")
            with admin.cursor() as cur:
                cur.execute(
                    sql.SQL("CREATE DATABASE {} ENCODING 'UTF8'").format(
                        sql.Identifier(args.dbname)
                    )
                )
        else:
            print(f"База данных «{args.dbname}» уже существует.")

        ensure_app_role(admin, settings.db_user, settings.db_password)
    finally:
        admin.close()

    conn = psycopg.connect(dbname=args.dbname, autocommit=True, **base)
    try:
        print("Создание таблиц ...")
        with conn.cursor() as cur:
            cur.execute(read_sql("schema.sql"))

        print("Настройка ролей и привилегий ...")
        with conn.cursor() as cur:
            cur.execute(read_sql("security.sql"))

        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM products")
            products_count = cur.fetchone()[0]

        if products_count == 0:
            print("Заполнение тестовыми данными ...")
            with conn.cursor() as cur:
                cur.execute(read_sql("seed.sql"))
        else:
            print(f"В базе уже есть данные ({products_count} товаров) — пропускаю заполнение.")
    finally:
        conn.close()

    print("\nГотово! База данных «%s» настроена." % args.dbname)
    print("Учётные записи для входа:")
    print("  Администратор: admin / admin123")
    print("  Сотрудник:     employee / employee123")
    print(f"\nПриложение подключается под ролью «{settings.db_user}».")
    print("Запуск приложения: python main.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
