from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, select

from src.database.models import AuthTokenEntity

from ._common import SessionLike


class AuthTokenRepository:
    """Репозиторий токенов доступа к API."""

    model = AuthTokenEntity

    def get_by_hash(self, token_hash: str) -> AuthTokenEntity | None:
        """Найти токен по хешу."""
        statement = select(AuthTokenEntity).where(AuthTokenEntity.token_hash == token_hash)
        return self._session.scalars(statement).first()

    def delete_by_hash(self, token_hash: str) -> None:
        """Удалить токен по хешу (выход)."""
        self._session.execute(
            delete(AuthTokenEntity).where(AuthTokenEntity.token_hash == token_hash)
        )

    def delete_by_user(self, user_id: int) -> None:
        """Удалить все токены пользователя."""
        self._session.execute(delete(AuthTokenEntity).where(AuthTokenEntity.user_id == user_id))

    def delete_expired(self, now: datetime) -> None:
        """Удалить токены, срок которых истёк к моменту `now`."""
        self._session.execute(delete(AuthTokenEntity).where(AuthTokenEntity.expires_at < now))

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session: SessionLike = session

    def add(self, entity: AuthTokenEntity) -> AuthTokenEntity:
        """Добавить сущность в сессию и отправить INSERT."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def get_by_id(self, entity_id: int) -> AuthTokenEntity | None:
        """Найти сущность по первичному ключу."""
        return self._session.get(self.model, entity_id)

    def get_all(self) -> list[AuthTokenEntity]:
        """Вернуть все сущности (порядок не гарантирован: его задают конкретные репозитории)."""
        statement = select(self.model)
        return list(self._session.scalars(statement))

    def update(self, entity: AuthTokenEntity) -> AuthTokenEntity:
        """Сохранить изменения существующей сущности."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def delete(self, entity: AuthTokenEntity) -> None:
        """Удалить сущность."""
        self._session.delete(entity)
        self._session.flush()
