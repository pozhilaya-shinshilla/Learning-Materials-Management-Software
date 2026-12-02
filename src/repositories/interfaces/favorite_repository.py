from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.models import Favorite


class FavoriteRepository(ABC):
    """Контракт хранения избранного."""

    @abstractmethod
    def add(self, favorite: Favorite) -> Favorite:
        """Сохранить новую закладку в избранном."""

    @abstractmethod
    def remove(self, user_id: int, material_id: int) -> None:
        """Удалить закладку из избранного, если она есть."""

    @abstractmethod
    def list_by_user(self, user_id: int) -> list[Favorite]:
        """Вернуть все закладки указанного пользователя."""

    @abstractmethod
    def exists(self, user_id: int, material_id: int) -> bool:
        """Вернуть, добавил ли пользователь материал в избранное."""
