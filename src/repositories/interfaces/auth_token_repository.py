from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from src.domain.models import AuthToken


class AuthTokenRepository(ABC):
    """Контракт хранения токенов доступа к API (в виде хеша)."""

    @abstractmethod
    def add(self, token: AuthToken) -> AuthToken:
        """Сохранить выданный токен и вернуть его с присвоенным id."""

    @abstractmethod
    def get_by_hash(self, token_hash: str) -> AuthToken | None:
        """Вернуть токен по его хешу или None, если такого нет."""

    @abstractmethod
    def delete_by_hash(self, token_hash: str) -> None:
        """Удалить токен (выход из системы)."""

    @abstractmethod
    def delete_by_user(self, user_id: int) -> None:
        """Удалить все токены пользователя."""

    @abstractmethod
    def delete_expired(self, now: datetime) -> None:
        """Удалить токены, срок которых истёк к моменту `now`."""
