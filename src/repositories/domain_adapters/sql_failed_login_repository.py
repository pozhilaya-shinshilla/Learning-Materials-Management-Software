from __future__ import annotations

from src.database.models import FailedLoginEntity
from src.repositories import interfaces, sqlalchemy as orm
from src.repositories.sqlalchemy import SessionLike


class SqlFailedLoginRepository(interfaces.FailedLoginRepository):
    """Неудачные попытки входа в PostgreSQL: счётчик общий для всех процессов."""

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._repository = orm.FailedLoginRepository(session)

    def register(self, login: str) -> int:
        """Записать неудачную попытку и вернуть число попыток подряд для этого логина."""
        self._repository.lock_login(login)
        self._repository.add(FailedLoginEntity(login=login))
        return self._repository.count_by_login(login)

    def reset(self, login: str) -> None:
        """Забыть попытки логина (успешный вход или отправленное оповещение)."""
        self._repository.delete_by_login(login)
