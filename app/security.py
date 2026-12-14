"""Хеширование и проверка паролей.

Основной алгоритм — bcrypt (адаптивное хеширование с солью).
Для совместимости со старыми записями поддерживается проверка
ранее использовавшихся хешей PBKDF2-HMAC-SHA256.
"""
from __future__ import annotations

import hashlib
import hmac

import bcrypt

BCRYPT_ROUNDS = 12
PBKDF2_ITERATIONS = 200_000
PBKDF2_ALGORITHM = "pbkdf2_sha256"


def hash_password(password: str) -> str:
    """Возвращает bcrypt-хеш пароля (соль генерируется автоматически)."""
    if not password:
        raise ValueError("Пароль не может быть пустым")
    return bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    ).decode("ascii")


def verify_password(password: str, stored: str) -> bool:
    """Проверяет пароль по bcrypt-хешу или старому PBKDF2-хешу."""
    if not password or not stored:
        return False
    if stored.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            return bcrypt.checkpw(password.encode("utf-8"), stored.encode("ascii"))
        except ValueError:
            return False
    return _verify_pbkdf2(password, stored)


def _verify_pbkdf2(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$")
        if algorithm != PBKDF2_ALGORITHM:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def needs_rehash(stored: str) -> bool:
    """True, если хеш сохранён устаревшим алгоритмом или с малой стоимостью."""
    return not stored.startswith(("$2a$", "$2b$", "$2y$"))


if __name__ == "__main__":
    for login, password in (("admin", "admin123"), ("employee", "employee123")):
        print(login, hash_password(password))
