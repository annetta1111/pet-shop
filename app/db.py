"""Работа с PostgreSQL через psycopg 3."""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterable

import psycopg
from psycopg.rows import dict_row

from app.config import Settings, settings


class Database:
    """Тонкая обёртка над psycopg: одно соединение на операцию."""

    def __init__(self, config: Settings | None = None) -> None:
        self.config = config or settings

    def _connect(self, dbname: str | None = None) -> psycopg.Connection:
        return psycopg.connect(
            **self.config.dsn_for(dbname or self.config.db_name),
            row_factory=dict_row,
        )

    @contextmanager
    def connection(self):
        conn = self._connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def fetch_all(self, sql: str, params: Iterable | None = None) -> list[dict[str, Any]]:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, tuple(params) if params is not None else None)
                return cur.fetchall()

    def fetch_one(self, sql: str, params: Iterable | None = None) -> dict[str, Any] | None:
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, tuple(params) if params is not None else None)
                return cur.fetchone()

    def execute(self, sql: str, params: Iterable | None = None) -> int:
        """Выполняет запрос и возвращает число затронутых строк."""
        with self.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, tuple(params) if params is not None else None)
                return cur.rowcount

    def insert_returning_id(self, sql: str, params: Iterable | None = None) -> int:
        row = self.fetch_one(sql, params)
        if not row:
            raise RuntimeError("Запрос не вернул результат")
        return int(row["id"])

    def ping(self) -> None:
        self.fetch_one("SELECT 1 AS ok")


db = Database()
