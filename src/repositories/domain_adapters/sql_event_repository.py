from __future__ import annotations

from ._common import (
    AccountDeletedError,
    Event,
    EventMapper,
    SessionLike,
    _translate_conflicts,
    interfaces,
    orm,
)


class SqlEventRepository(interfaces.EventRepository):
    """Журнал событий в PostgreSQL."""

    def __init__(self, session: SessionLike) -> None:
        self._session = session
        self._repository = orm.EventRepository(session)
        self._mapper = EventMapper()

    def add(self, event: Event) -> Event:
        """Сохранить новое событие и вернуть его с присвоенным id."""
        # Пользователя могли удалить посреди его же операции: операция откатится целиком.
        with _translate_conflicts(self._session, {"fk_events_user_id_users": AccountDeletedError}):
            entity = self._repository.add(self._mapper.to_entity(event))
        event.id = entity.id
        return event

    def list_all(self) -> list[Event]:
        """Вернуть все события журнала от старых к новым."""
        return [self._mapper.to_domain(e) for e in self._repository.get_all()]

