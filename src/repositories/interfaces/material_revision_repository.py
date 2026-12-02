from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.models import MaterialMemento


class MaterialRevisionRepository(ABC):
    """Контракт хранения снимков материала для отмены правок (опекун в паттерне Memento)."""

    @abstractmethod
    def push(self, material_id: int, memento: MaterialMemento) -> None:
        """Запомнить состояние материала перед изменением."""

    @abstractmethod
    def pop(self, material_id: int) -> MaterialMemento | None:
        """Достать и удалить последний снимок или вернуть None, если отменять нечего."""

    @abstractmethod
    def has_history(self, material_id: int) -> bool:
        """Вернуть, есть ли у материала изменения, которые можно отменить."""
