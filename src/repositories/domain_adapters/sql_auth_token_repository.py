from __future__ import annotations

from datetime import datetime

from src.database.mappers import AuthTokenMapper
from src.domain.models import AuthToken
from src.repositories import interfaces, sqlalchemy as orm
from src.repositories.sqlalchemy import SessionLike


class SqlAuthTokenRepository(interfaces.AuthTokenRepository):
    """Токены доступа к API в PostgreSQL (общие для всех процессов приложения)."""

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._repository = orm.AuthTokenRepository(session)
        self._mapper = AuthTokenMapper()

    def add(self, token: AuthToken) -> AuthToken:
        """Сохранить выданный токен и вернуть его с присвоенным id."""
        entity = self._repository.add(self._mapper.to_entity(token))
        token.id = entity.id
        return token

    def get_by_hash(self, token_hash: str) -> AuthToken | None:
        """Вернуть токен по его хешу или None, если такого нет."""
        entity = self._repository.get_by_hash(token_hash)
        return self._mapper.to_domain(entity) if entity else None

    def delete_by_hash(self, token_hash: str) -> None:
        """Удалить токен (выход из системы)."""
        self._repository.delete_by_hash(token_hash)

    def delete_by_user(self, user_id: int) -> None:
        """Удалить все токены пользователя."""
        self._repository.delete_by_user(user_id)

    def delete_expired(self, now: datetime) -> None:
        """Удалить токены, срок которых истёк к моменту `now`."""
        self._repository.delete_expired(now)
