from __future__ import annotations

from sqlalchemy import select

from src.database.models import EventEntity

from ._common import SessionLike


class EventRepository:
    """Репозиторий событий журнала."""

    model = EventEntity

    def get_all(self) -> list[EventEntity]:
        """Вернуть события от старых к новым."""
        statement = select(EventEntity).order_by(EventEntity.occurred_at, EventEntity.id)
        return list(self._session.scalars(statement))

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session: SessionLike = session

    def add(self, entity: EventEntity) -> EventEntity:
        """Добавить сущность в сессию и отправить INSERT."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def get_by_id(self, entity_id: int) -> EventEntity | None:
        """Найти сущность по первичному ключу."""
        return self._session.get(self.model, entity_id)

    def update(self, entity: EventEntity) -> EventEntity:
        """Сохранить изменения существующей сущности."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def delete(self, entity: EventEntity) -> None:
        """Удалить сущность."""
        self._session.delete(entity)
        self._session.flush()
