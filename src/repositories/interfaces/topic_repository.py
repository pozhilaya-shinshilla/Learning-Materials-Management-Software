from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.models import Topic


class TopicRepository(ABC):
    """Контракт хранения тем."""

    @abstractmethod
    def add(self, topic: Topic) -> Topic:
        """Сохранить новую тему и вернуть её с присвоенным id."""

    @abstractmethod
    def get_by_id(self, topic_id: int) -> Topic | None:
        """Вернуть тему с указанным id или None, если её нет."""

    @abstractmethod
    def update(self, topic: Topic) -> None:
        """Сохранить изменения существующей темы."""

    @abstractmethod
    def delete(self, topic_id: int) -> None:
        """Удалить тему; если к ней привязаны материалы, выбросить `TopicInUseError`."""

    @abstractmethod
    def get_by_name(self, discipline_id: int, name: str) -> Topic | None:
        """Вернуть тему дисциплины с указанным названием (без учёта регистра) или None."""

    @abstractmethod
    def list_by_discipline(self, discipline_id: int) -> list[Topic]:
        """Вернуть все темы указанной дисциплины."""
