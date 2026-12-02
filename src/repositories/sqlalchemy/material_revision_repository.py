from __future__ import annotations

from sqlalchemy import select

from src.database.models import MaterialRevisionEntity

from ._common import SessionLike


class MaterialRevisionRepository:
    """Репозиторий снимков материала."""

    model = MaterialRevisionEntity

    def get_by_material(self, material_id: int) -> list[MaterialRevisionEntity]:
        """Снимки материала от новых к старым."""
        statement = (
            select(MaterialRevisionEntity)
            .where(MaterialRevisionEntity.material_id == material_id)
            .order_by(MaterialRevisionEntity.id.desc())
        )
        return list(self._session.scalars(statement))

    def get_latest(self, material_id: int) -> MaterialRevisionEntity | None:
        """Последний снимок материала или None."""
        statement = (
            select(MaterialRevisionEntity)
            .where(MaterialRevisionEntity.material_id == material_id)
            .order_by(MaterialRevisionEntity.id.desc())
            .limit(1)
        )
        return self._session.scalars(statement).first()

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session: SessionLike = session

    def add(self, entity: MaterialRevisionEntity) -> MaterialRevisionEntity:
        """Добавить сущность в сессию и отправить INSERT."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def get_by_id(self, entity_id: int) -> MaterialRevisionEntity | None:
        """Найти сущность по первичному ключу."""
        return self._session.get(self.model, entity_id)

    def get_all(self) -> list[MaterialRevisionEntity]:
        """Вернуть все сущности (порядок не гарантирован: его задают конкретные репозитории)."""
        statement = select(self.model)
        return list(self._session.scalars(statement))

    def update(self, entity: MaterialRevisionEntity) -> MaterialRevisionEntity:
        """Сохранить изменения существующей сущности."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def delete(self, entity: MaterialRevisionEntity) -> None:
        """Удалить сущность."""
        self._session.delete(entity)
        self._session.flush()
