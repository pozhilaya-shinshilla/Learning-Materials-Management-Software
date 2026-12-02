from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, select

from src.database.models import PasswordResetTokenEntity

from ._common import SessionLike


class PasswordResetTokenRepository:
    """Репозиторий кодов восстановления пароля."""

    model = PasswordResetTokenEntity

    def get_by_hash(self, token_hash: str) -> PasswordResetTokenEntity | None:
        """Найти код по хешу."""
        statement = select(PasswordResetTokenEntity).where(
            PasswordResetTokenEntity.token_hash == token_hash
        )
        return self._session.scalars(statement).first()

    def delete_by_hash(self, token_hash: str) -> None:
        """Удалить код по хешу."""
        self._session.execute(
            delete(PasswordResetTokenEntity).where(
                PasswordResetTokenEntity.token_hash == token_hash
            )
        )

    def consume(self, token_hash: str, now: datetime) -> int | None:
        """Удалить действующий код одним `DELETE ... RETURNING` и вернуть id владельца.

        Проверка срока и удаление — один оператор, поэтому из двух одновременных вызовов
        строку удалит только первый: второй дождётся его фиксации и не найдёт строки.
        """
        statement = (
            delete(PasswordResetTokenEntity)
            .where(
                PasswordResetTokenEntity.token_hash == token_hash,
                PasswordResetTokenEntity.expires_at > now,
            )
            .returning(PasswordResetTokenEntity.user_id)
        )
        row = self._session.execute(statement).first()
        return None if row is None else int(row.user_id)

    def delete_by_user(self, user_id: int) -> None:
        """Удалить все коды пользователя."""
        self._session.execute(
            delete(PasswordResetTokenEntity).where(PasswordResetTokenEntity.user_id == user_id)
        )

    def delete_expired(self, now: datetime) -> None:
        """Удалить коды, срок которых истёк к моменту `now`."""
        self._session.execute(
            delete(PasswordResetTokenEntity).where(PasswordResetTokenEntity.expires_at < now)
        )

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session: SessionLike = session

    def add(self, entity: PasswordResetTokenEntity) -> PasswordResetTokenEntity:
        """Добавить сущность в сессию и отправить INSERT."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def get_by_id(self, entity_id: int) -> PasswordResetTokenEntity | None:
        """Найти сущность по первичному ключу."""
        return self._session.get(self.model, entity_id)

    def get_all(self) -> list[PasswordResetTokenEntity]:
        """Вернуть все сущности (порядок не гарантирован: его задают конкретные репозитории)."""
        statement = select(self.model)
        return list(self._session.scalars(statement))

    def update(self, entity: PasswordResetTokenEntity) -> PasswordResetTokenEntity:
        """Сохранить изменения существующей сущности."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def delete(self, entity: PasswordResetTokenEntity) -> None:
        """Удалить сущность."""
        self._session.delete(entity)
        self._session.flush()
