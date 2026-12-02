from __future__ import annotations

from sqlalchemy import delete, func, select

from src.database.models import FailedLoginEntity

from ._common import FAILED_LOGIN_LOCK_NAMESPACE, SessionLike


class FailedLoginRepository:
    """Репозиторий неудачных попыток входа."""

    model = FailedLoginEntity

    def lock_login(self, login: str) -> None:
        """Взять консультативную блокировку логина до конца транзакции.

        Без неё две параллельные неудачные попытки (в `READ COMMITTED` каждая видит только
        свою строку) обе насчитали бы порог и обе отправили бы оповещение. Блокировка не
        привязана к строке: строк у несуществующих логинов может не быть вовсе. Ключ состоит из
        номера «пространства» блокировок и хеша логина; совпадение хешей двух логинов лишь
        заставит их подождать друг друга.
        """
        self._session.execute(
            select(func.pg_advisory_xact_lock(FAILED_LOGIN_LOCK_NAMESPACE, func.hashtext(login)))
        )

    def count_by_login(self, login: str) -> int:
        """Сколько неудачных попыток записано для логина."""
        statement = (
            select(func.count())
            .select_from(FailedLoginEntity)
            .where(FailedLoginEntity.login == login)
        )
        return int(self._session.scalar(statement) or 0)

    def delete_by_login(self, login: str) -> None:
        """Удалить все попытки логина."""
        self._session.execute(delete(FailedLoginEntity).where(FailedLoginEntity.login == login))

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session: SessionLike = session

    def add(self, entity: FailedLoginEntity) -> FailedLoginEntity:
        """Добавить сущность в сессию и отправить INSERT."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def get_by_id(self, entity_id: int) -> FailedLoginEntity | None:
        """Найти сущность по первичному ключу."""
        return self._session.get(self.model, entity_id)

    def get_all(self) -> list[FailedLoginEntity]:
        """Вернуть все сущности (порядок не гарантирован: его задают конкретные репозитории)."""
        statement = select(self.model)
        return list(self._session.scalars(statement))

    def update(self, entity: FailedLoginEntity) -> FailedLoginEntity:
        """Сохранить изменения существующей сущности."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def delete(self, entity: FailedLoginEntity) -> None:
        """Удалить сущность."""
        self._session.delete(entity)
        self._session.flush()
