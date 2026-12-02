from __future__ import annotations

from collections.abc import Iterable

from src.database.mappers import UserMapper
from src.domain.exceptions import DuplicateEmailError, DuplicateLoginError
from src.domain.models import User
from src.repositories import interfaces, sqlalchemy as orm
from src.repositories.sqlalchemy import SessionLike

from ._common import _translate_conflicts


class SqlUserRepository(interfaces.UserRepository):
    """Пользователи в PostgreSQL."""

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session = session
        self._repository = orm.UserRepository(session)
        self._mapper = UserMapper()

    def add(self, user: User) -> User:
        """Сохранить нового пользователя и вернуть его с присвоенным id."""
        with _translate_conflicts(
            self._session,
            {
                "uq_users_login": lambda: DuplicateLoginError(login=user.login),
                "uq_users_lower_email": lambda: DuplicateEmailError(email=user.email),
            },
        ):
            entity = self._repository.add(self._mapper.to_entity(user))
        user.id = entity.id
        return user

    def get_by_id(self, user_id: int) -> User | None:
        """Вернуть пользователя с указанным id или None, если его нет."""
        entity = self._repository.get_by_id(user_id)
        return self._mapper.to_domain(entity) if entity else None

    def get_by_login(self, login: str) -> User | None:
        """Вернуть пользователя с указанным логином или None, если его нет."""
        entity = self._repository.get_by_login(login)
        return self._mapper.to_domain(entity) if entity else None

    def get_by_email(self, email: str) -> User | None:
        """Вернуть пользователя с указанным email (без учёта регистра) или None."""
        entity = self._repository.get_by_email(email)
        return self._mapper.to_domain(entity) if entity else None

    def list_all(self) -> list[User]:
        """Вернуть всех зарегистрированных пользователей (по возрастанию id)."""
        return [self._mapper.to_domain(e) for e in self._repository.get_all()]

    def update(self, user: User) -> None:
        """Сохранить изменения существующего пользователя."""
        entity = self._repository.get_by_id(user.id)
        if entity is not None:
            with _translate_conflicts(
                self._session,
                {
                    "uq_users_login": lambda: DuplicateLoginError(login=user.login),
                    "uq_users_lower_email": lambda: DuplicateEmailError(email=user.email),
                },
            ):
                self._mapper.apply(entity, user)
                self._repository.update(entity)

    def delete(self, user_id: int) -> None:
        """Удалить пользователя и обновить состояние сессии после каскадных изменений БД."""
        entity = self._repository.get_by_id(user_id)
        if entity is not None:
            self._repository.delete(entity)
            self._session.expire_all()

    def lock(self, user_id: int) -> bool:
        """Заблокировать строку пользователя до конца транзакции; False, если его нет."""
        return self._repository.lock(user_id)

    def lock_many(self, user_ids: Iterable[int], *, exclusive: bool = False) -> set[int]:
        """Заблокировать строки пользователей по возрастанию id; вернуть id существующих."""
        return self._repository.lock_many(user_ids, exclusive=exclusive)
