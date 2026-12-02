from __future__ import annotations

from src.configs.config import MAX_REVISIONS_PER_MATERIAL
from src.database.mappers import MaterialRevisionMapper
from src.domain.models import MaterialMemento
from src.repositories import interfaces, sqlalchemy as orm
from src.repositories.sqlalchemy import SessionLike


class SqlMaterialRevisionRepository(interfaces.MaterialRevisionRepository):
    """Снимки материалов в PostgreSQL: история правок переживает перезапуск и общая для процессов.

    Это опекун из паттерна Memento: хранит снимки, но не заглядывает внутрь. На материал
    хранится не более `MAX_REVISIONS_PER_MATERIAL` последних.
    """

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._repository = orm.MaterialRevisionRepository(session)
        self._mapper = MaterialRevisionMapper()

    def push(self, material_id: int, memento: MaterialMemento) -> None:
        """Запомнить состояние материала перед изменением; лишние старые снимки удаляются."""
        self._repository.add(self._mapper.to_entity(material_id, memento))
        for old in self._repository.get_by_material(material_id)[MAX_REVISIONS_PER_MATERIAL:]:
            self._repository.delete(old)

    def pop(self, material_id: int) -> MaterialMemento | None:
        """Достать и удалить последний снимок или вернуть None, если отменять нечего."""
        entity = self._repository.get_latest(material_id)
        if entity is None:
            return None
        memento = self._mapper.to_domain(entity)
        self._repository.delete(entity)
        return memento

    def has_history(self, material_id: int) -> bool:
        """Вернуть, есть ли у материала изменения, которые можно отменить."""
        return self._repository.get_latest(material_id) is not None
