from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.models import Discipline


class DisciplineRepository(ABC):
    """Контракт хранения дисциплин."""

    @abstractmethod
    def add(self, discipline: Discipline) -> Discipline:
        """Сохранить новую дисциплину и вернуть её с присвоенным id."""

    @abstractmethod
    def get_by_id(self, discipline_id: int) -> Discipline | None:
        """Вернуть дисциплину с указанным id или None, если её нет."""

    @abstractmethod
    def update(self, discipline: Discipline) -> None:
        """Сохранить изменения существующей дисциплины."""

    @abstractmethod
    def delete(self, discipline_id: int) -> None:
        """Удалить дисциплину; если в ней есть темы, выбросить `DisciplineNotEmptyError`."""

    @abstractmethod
    def get_by_name(self, name: str) -> Discipline | None:
        """Вернуть дисциплину с указанным названием (без учёта регистра) или None."""

    @abstractmethod
    def list_all(self) -> list[Discipline]:
        """Вернуть все дисциплины."""
