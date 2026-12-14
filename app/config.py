"""Конфигурация приложения: читает параметры подключения из .env."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    db_admin_user: str = "postgres"
    db_admin_password: str = ""

    @property
    def dsn(self) -> dict:
        """Параметры подключения приложения (ограниченная роль)."""
        return {
            "host": self.db_host,
            "port": self.db_port,
            "dbname": self.db_name,
            "user": self.db_user,
            "password": self.db_password,
        }

    def dsn_for(self, dbname: str) -> dict:
        """Те же параметры, но для другой базы (нужно при её создании)."""
        data = self.dsn
        data["dbname"] = dbname
        return data


settings = Settings(
    db_host=os.getenv("DB_HOST", "localhost"),
    db_port=int(os.getenv("DB_PORT", "5432")),
    db_name=os.getenv("DB_NAME", "pet_shop"),
    db_user=os.getenv("DB_USER", "pet_shop_app"),
    db_password=os.getenv("DB_PASSWORD", ""),
    db_admin_user=os.getenv("DB_ADMIN_USER", "postgres"),
    db_admin_password=os.getenv("DB_ADMIN_PASSWORD", os.getenv("DB_PASSWORD", "")),
)
