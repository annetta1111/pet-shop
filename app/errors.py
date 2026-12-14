"""Ошибки предметной области с понятным пользователю текстом."""
from __future__ import annotations


class BusinessError(Exception):
    """Нарушение бизнес-правила (показывается пользователю)."""


class ValidationError(BusinessError):
    """Некорректно заполненные данные формы."""
