from __future__ import annotations

from src.database.mappers import DisciplineMapper
from src.domain.exceptions import DisciplineNotEmptyError, DuplicateDisciplineError
from src.domain.models import Discipline
from src.repositories import interfaces, sqlalchemy as orm
from src.repositories.sqlalchemy import SessionLike

from ._common import _ConflictMap, _translate_conflicts


class SqlDisciplineRepository(interfaces.DisciplineRepository):
    """Дисциплины в PostgreSQL."""

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session = session
        self._repository = orm.DisciplineRepository(session)
        self._mapper = DisciplineMapper()

    def _conflicts(self, discipline: Discipline) -> _ConflictMap:
        """Описать доменные ошибки для ограничений уникальности."""
        return {"uq_disciplines_lower_name": lambda: DuplicateDisciplineError(name=discipline.name)}

    def add(self, discipline: Discipline) -> Discipline:
        """Сохранить новую дисциплину и вернуть её с присвоенным id."""
        with _translate_conflicts(self._session, self._conflicts(discipline)):
            entity = self._repository.add(self._mapper.to_entity(discipline))
        discipline.id = entity.id
        return discipline

    def get_by_id(self, discipline_id: int) -> Discipline | None:
        """Вернуть дисциплину с указанным id или None, если её нет."""
        entity = self._repository.get_by_id(discipline_id)
        return self._mapper.to_domain(entity) if entity else None

    def update(self, discipline: Discipline) -> None:
        """Сохранить изменения существующей дисциплины."""
        entity = self._repository.get_by_id(discipline.id)
        if entity is not None:
            with _translate_conflicts(self._session, self._conflicts(discipline)):
                self._mapper.apply(entity, discipline)
                self._repository.update(entity)

    def delete(self, discipline_id: int) -> None:
        """Удалить дисциплину; внешний ключ БД не даёт удалить ту, в которой есть темы."""
        entity = self._repository.get_by_id(discipline_id)
        if entity is None:
            return
        name = entity.name
        conflicts: _ConflictMap = {
            "fk_topics_discipline_id_disciplines": lambda: DisciplineNotEmptyError(name=name)
        }
        with _translate_conflicts(self._session, conflicts):
            self._repository.delete(entity)

    def get_by_name(self, name: str) -> Discipline | None:
        """Вернуть дисциплину с указанным названием (без учёта регистра) или None."""
        entity = self._repository.get_by_name(name)
        return self._mapper.to_domain(entity) if entity else None

    def list_all(self) -> list[Discipline]:
        """Вернуть все дисциплины (по возрастанию id)."""
        return [self._mapper.to_domain(e) for e in self._repository.get_all()]
