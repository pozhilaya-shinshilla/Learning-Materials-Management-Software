from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable

from src.domain.models import User


class UserRepository(ABC):
    """Контракт хранения пользователей."""

    @abstractmethod
    def add(self, user: User) -> User:
        """Сохранить нового пользователя и вернуть его с присвоенным id."""

    @abstractmethod
    def get_by_id(self, user_id: int) -> User | None:
        """Вернуть пользователя с указанным id или None, если его нет."""

    @abstractmethod
    def get_by_login(self, login: str) -> User | None:
        """Вернуть пользователя с указанным логином или None, если его нет."""

    @abstractmethod
    def get_by_email(self, email: str) -> User | None:
        """Вернуть пользователя с указанным email (без учёта регистра) или None."""

    @abstractmethod
    def list_all(self) -> list[User]:
        """Вернуть всех зарегистрированных пользователей."""

    @abstractmethod
    def update(self, user: User) -> None:
        """Сохранить изменения существующего пользователя."""

    @abstractmethod
    def delete(self, user_id: int) -> None:
        """Удалить пользователя по id."""

    @abstractmethod
    def lock(self, user_id: int) -> bool:
        """Заблокировать строку пользователя до конца транзакции.

        Другая транзакция, которая тоже вызовет `lock` для этого пользователя, дождётся
        фиксации первой. Возвращает False, если пользователя уже нет.
        """

    @abstractmethod
    def lock_many(self, user_ids: Iterable[int], *, exclusive: bool = False) -> set[int]:
        """Заблокировать строки пользователей до конца транзакции и вернуть id существующих.

        Строки берутся в порядке возрастания id. Единый порядок исключает взаимные ожидания двух
        транзакций, которые берут одни и те же строки в разном порядке (PostgreSQL разрывает их
        как взаимную блокировку, и одна транзакция гибнет).

        По умолчанию блокировка слабая: она лишь не даёт удалить пользователя, пока операция не
        завершена, а изменению роли или статуса не мешает. `exclusive=True` блокирует так же, как
        само удаление. Несуществующие id в результат не попадают.
        """
