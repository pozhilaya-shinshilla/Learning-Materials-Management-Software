from __future__ import annotations

from sqlalchemy import func, select

from src.database.models import DisciplineEntity

from ._common import SessionLike


class DisciplineRepository:
    """Репозиторий дисциплин."""

    model = DisciplineEntity

    def get_all(self) -> list[DisciplineEntity]:
        """Вернуть все дисциплины по возрастанию id."""
        statement = select(DisciplineEntity).order_by(DisciplineEntity.id)
        return list(self._session.scalars(statement))

    def get_by_name(self, name: str) -> DisciplineEntity | None:
        """Найти дисциплину по названию без учёта регистра."""
        statement = select(DisciplineEntity).where(
            func.lower(DisciplineEntity.name) == func.lower(name)
        )
        return self._session.scalars(statement).first()

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session: SessionLike = session

    def add(self, entity: DisciplineEntity) -> DisciplineEntity:
        """Добавить сущность в сессию и отправить INSERT."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def get_by_id(self, entity_id: int) -> DisciplineEntity | None:
        """Найти сущность по первичному ключу."""
        return self._session.get(self.model, entity_id)

    def update(self, entity: DisciplineEntity) -> DisciplineEntity:
        """Сохранить изменения существующей сущности."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def delete(self, entity: DisciplineEntity) -> None:
        """Удалить сущность."""
        self._session.delete(entity)
        self._session.flush()
