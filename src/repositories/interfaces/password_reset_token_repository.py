from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from src.domain.models import PasswordResetToken


class PasswordResetTokenRepository(ABC):
    """Контракт хранения кодов восстановления пароля (в виде хеша)."""

    @abstractmethod
    def add(self, token: PasswordResetToken) -> PasswordResetToken:
        """Сохранить выданный код и вернуть его с присвоенным id."""

    @abstractmethod
    def get_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        """Вернуть код по его хешу или None, если такого нет."""

    @abstractmethod
    def delete_by_hash(self, token_hash: str) -> None:
        """Удалить код (использован или истёк)."""

    @abstractmethod
    def consume(self, token_hash: str, now: datetime) -> int | None:
        """Атомарно списать действующий код и вернуть id его владельца.

        Единственный способ использовать код: из двух одновременных вызовов с одним кодом
        владельца получит только один, второй получит None (как и для неверного или
        просроченного кода).
        """

    @abstractmethod
    def delete_by_user(self, user_id: int) -> None:
        """Удалить все коды пользователя."""

    @abstractmethod
    def delete_expired(self, now: datetime) -> None:
        """Удалить все коды, срок которых истёк к моменту `now`."""
