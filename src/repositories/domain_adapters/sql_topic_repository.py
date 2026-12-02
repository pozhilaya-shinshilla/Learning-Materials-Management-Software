from __future__ import annotations

from src.database.mappers import TopicMapper
from src.domain.exceptions import DuplicateTopicError, TopicInUseError
from src.domain.models import Topic
from src.repositories import interfaces, sqlalchemy as orm
from src.repositories.sqlalchemy import SessionLike

from ._common import _ConflictMap, _translate_conflicts


class SqlTopicRepository(interfaces.TopicRepository):
    """Темы в PostgreSQL."""

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session = session
        self._repository = orm.TopicRepository(session)
        self._mapper = TopicMapper()

    def _conflicts(self, topic: Topic) -> _ConflictMap:
        """Описать доменные ошибки для ограничений уникальности."""
        return {"uq_topics_discipline_id_lower_name": lambda: DuplicateTopicError(name=topic.name)}

    def add(self, topic: Topic) -> Topic:
        """Сохранить новую тему и вернуть её с присвоенным id."""
        with _translate_conflicts(self._session, self._conflicts(topic)):
            entity = self._repository.add(self._mapper.to_entity(topic))
        topic.id = entity.id
        return topic

    def get_by_id(self, topic_id: int) -> Topic | None:
        """Вернуть тему с указанным id или None, если её нет."""
        entity = self._repository.get_by_id(topic_id)
        return self._mapper.to_domain(entity) if entity else None

    def update(self, topic: Topic) -> None:
        """Сохранить изменения существующей темы."""
        entity = self._repository.get_by_id(topic.id)
        if entity is not None:
            with _translate_conflicts(self._session, self._conflicts(topic)):
                self._mapper.apply(entity, topic)
                self._repository.update(entity)

    def delete(self, topic_id: int) -> None:
        """Удалить тему; составной внешний ключ БД не даёт удалить ту, к которой есть материалы."""
        entity = self._repository.get_by_id(topic_id)
        if entity is None:
            return
        name = entity.name
        conflicts: _ConflictMap = {
            "fk_materials_topic_id_discipline_id_topics": lambda: TopicInUseError(name=name)
        }
        with _translate_conflicts(self._session, conflicts):
            self._repository.delete(entity)

    def get_by_name(self, discipline_id: int, name: str) -> Topic | None:
        """Вернуть тему дисциплины с указанным названием (без учёта регистра) или None."""
        entity = self._repository.get_by_name(discipline_id, name)
        return self._mapper.to_domain(entity) if entity else None

    def list_by_discipline(self, discipline_id: int) -> list[Topic]:
        """Вернуть все темы указанной дисциплины (по возрастанию id)."""
        return [
            self._mapper.to_domain(e) for e in self._repository.get_by_discipline(discipline_id)
        ]
