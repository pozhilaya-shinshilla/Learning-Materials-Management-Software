from __future__ import annotations

from datetime import datetime

from src.database.mappers import PasswordResetTokenMapper
from src.domain.models import PasswordResetToken
from src.repositories import interfaces, sqlalchemy as orm
from src.repositories.sqlalchemy import SessionLike


class SqlPasswordResetTokenRepository(interfaces.PasswordResetTokenRepository):
    """Коды восстановления пароля в PostgreSQL (общие для всех процессов приложения)."""

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._repository = orm.PasswordResetTokenRepository(session)
        self._mapper = PasswordResetTokenMapper()

    def add(self, token: PasswordResetToken) -> PasswordResetToken:
        """Сохранить выданный код и вернуть его с присвоенным id."""
        entity = self._repository.add(self._mapper.to_entity(token))
        token.id = entity.id
        return token

    def get_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        """Вернуть код по его хешу или None, если такого нет."""
        entity = self._repository.get_by_hash(token_hash)
        return self._mapper.to_domain(entity) if entity else None

    def delete_by_hash(self, token_hash: str) -> None:
        """Удалить код (использован или истёк)."""
        self._repository.delete_by_hash(token_hash)

    def consume(self, token_hash: str, now: datetime) -> int | None:
        """Атомарно списать действующий код и вернуть id владельца (или None)."""
        return self._repository.consume(token_hash, now)

    def delete_by_user(self, user_id: int) -> None:
        """Удалить все коды пользователя."""
        self._repository.delete_by_user(user_id)

    def delete_expired(self, now: datetime) -> None:
        """Удалить все коды, срок которых истёк к моменту `now`."""
        self._repository.delete_expired(now)
