from __future__ import annotations

from sqlalchemy import func, select

from src.database.models import TopicEntity

from ._common import SessionLike


class TopicRepository:
    """Репозиторий тем."""

    model = TopicEntity

    def get_by_name(self, discipline_id: int, name: str) -> TopicEntity | None:
        """Найти тему дисциплины по названию без учёта регистра."""
        statement = select(TopicEntity).where(
            TopicEntity.discipline_id == discipline_id,
            func.lower(TopicEntity.name) == func.lower(name),
        )
        return self._session.scalars(statement).first()

    def get_by_discipline(self, discipline_id: int) -> list[TopicEntity]:
        """Найти все темы дисциплины по возрастанию id."""
        statement = (
            select(TopicEntity)
            .where(TopicEntity.discipline_id == discipline_id)
            .order_by(TopicEntity.id)
        )
        return list(self._session.scalars(statement))

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session: SessionLike = session

    def add(self, entity: TopicEntity) -> TopicEntity:
        """Добавить сущность в сессию и отправить INSERT."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def get_by_id(self, entity_id: int) -> TopicEntity | None:
        """Найти сущность по первичному ключу."""
        return self._session.get(self.model, entity_id)

    def get_all(self) -> list[TopicEntity]:
        """Вернуть все сущности (порядок не гарантирован: его задают конкретные репозитории)."""
        statement = select(self.model)
        return list(self._session.scalars(statement))

    def update(self, entity: TopicEntity) -> TopicEntity:
        """Сохранить изменения существующей сущности."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def delete(self, entity: TopicEntity) -> None:
        """Удалить сущность."""
        self._session.delete(entity)
        self._session.flush()
