from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.models import Event


class EventRepository(ABC):
    """Контракт хранения записей журнала событий."""

    @abstractmethod
    def add(self, event: Event) -> Event:
        """Сохранить новое событие и вернуть его с присвоенным id."""

    @abstractmethod
    def list_all(self) -> list[Event]:
        """Вернуть все события журнала от старых к новым."""
