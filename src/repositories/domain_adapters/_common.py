"""Адаптеры: интерфейсы сервисов (`interfaces.py`) поверх SQLAlchemy-репозиториев.

Сервисы и CLI работают с доменными dataclass-ами и ничего не знают об ORM. Репозитории из
`sqlalchemy.py` работают с ORM-моделями, как в методичке. Адаптер связывает их: берёт
ORM-модель из репозитория и превращает её в доменный объект классом-маппером
(`src/database/mappers.py`), а при записи переносит поля обратно.

Превращение происходит внутри открытой сессии, поэтому наружу не попадают ленивые связи
и не бывает `DetachedInstanceError`. Транзакцию адаптер не фиксирует: это делает владелец
сессии (`src/database/transaction.py`).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable as Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime as datetime

from sqlalchemy.exc import IntegrityError

from src.configs.config import MAX_REVISIONS_PER_MATERIAL as MAX_REVISIONS_PER_MATERIAL
from src.database.mappers import AuthTokenMapper as AuthTokenMapper, DisciplineMapper as DisciplineMapper, EventMapper as EventMapper, FavoriteMapper as FavoriteMapper, MaterialMapper as MaterialMapper, MaterialRevisionMapper as MaterialRevisionMapper, PasswordResetTokenMapper as PasswordResetTokenMapper, TopicMapper as TopicMapper, UserMapper as UserMapper
from src.database.models import FailedLoginEntity as FailedLoginEntity
from src.domain.exceptions import AccountDeletedError as AccountDeletedError, DisciplineNotEmptyError as DisciplineNotEmptyError, DomainError, DuplicateDisciplineError as DuplicateDisciplineError, DuplicateEmailError as DuplicateEmailError, DuplicateFavoriteError as DuplicateFavoriteError, DuplicateLoginError as DuplicateLoginError, DuplicateTopicError as DuplicateTopicError, MaterialNotFoundError as MaterialNotFoundError, TopicInUseError as TopicInUseError
from src.domain.models import AuthToken as AuthToken, Discipline as Discipline, Event as Event, Favorite as Favorite, Material as Material, MaterialMemento as MaterialMemento, PasswordResetToken as PasswordResetToken, Topic as Topic, User as User
from src.domain.search import MaterialSearchQuery as MaterialSearchQuery
from src.repositories import interfaces as interfaces
from src.repositories import sqlalchemy as orm
from src.repositories.sqlalchemy import SessionLike

type _ConflictMap = dict[str, Callable[[], DomainError]]


def _violated_constraint(error: IntegrityError) -> str:
    """Имя нарушенного ограничения (или уникального индекса) из ответа PostgreSQL."""
    diag = getattr(error.orig, "diag", None)
    return getattr(diag, "constraint_name", None) or ""


@contextmanager
def _translate_conflicts(session: SessionLike, conflicts: _ConflictMap) -> Iterator[None]:
    """Превратить нарушение ограничения БД в доменную ошибку.

    Проверки вида «такого логина ещё нет» выполняются до записи, а другая транзакция успевает
    занять логин между проверкой и `INSERT`. Тогда последнее слово за уникальным индексом БД, и
    пользователь должен увидеть обычное «Логин занят», а не трассировку `IntegrityError`.

    Запись идёт внутри SAVEPOINT: после ошибки откатывается только он, а сессия остаётся
    рабочей, и `TransactionManager` может спокойно зафиксировать или откатить транзакцию.
    Ограничения, которых нет в `conflicts`, пробрасываются как есть: это уже настоящий сбой.
    """
    try:
        with session.begin_nested():
            yield
    except IntegrityError as error:
        factory = conflicts.get(_violated_constraint(error))
        if factory is None:
            raise
        raise factory() from error


