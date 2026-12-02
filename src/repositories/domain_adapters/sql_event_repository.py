from __future__ import annotations

from src.database.mappers import EventMapper
from src.domain.exceptions import AccountDeletedError
from src.domain.models import Event
from src.repositories import interfaces, sqlalchemy as orm
from src.repositories.sqlalchemy import SessionLike

from ._common import _translate_conflicts


class SqlEventRepository(interfaces.EventRepository):
    """Журнал событий в PostgreSQL."""

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session = session
        self._repository = orm.EventRepository(session)
        self._mapper = EventMapper()

    def add(self, event: Event) -> Event:
        """Сохранить событие и вернуть его с id; удаление пользователя откатывает операцию."""
        with _translate_conflicts(self._session, {"fk_events_user_id_users": AccountDeletedError}):
            entity = self._repository.add(self._mapper.to_entity(event))
        event.id = entity.id
        return event

    def list_all(self) -> list[Event]:
        """Вернуть все события журнала от старых к новым."""
        return [self._mapper.to_domain(e) for e in self._repository.get_all()]
