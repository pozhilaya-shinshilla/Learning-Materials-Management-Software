"""Адаптеры: интерфейсы сервисов (`interfaces/`) поверх SQLAlchemy-репозиториев.

Сервисы и CLI работают с доменными dataclass-ами и ничего не знают об ORM. Репозитории из
`sqlalchemy/` работают с ORM-моделями, как в методичке. Адаптер связывает их: берёт
ORM-модель из репозитория и превращает её в доменный объект классом-маппером
(`src/database/mappers.py`), а при записи переносит поля обратно.

Превращение происходит внутри открытой сессии, поэтому наружу не попадают ленивые связи
и не бывает `DetachedInstanceError`. Транзакцию адаптер не фиксирует: это делает владелец
сессии (`src/database/transaction.py`).
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager

from sqlalchemy.exc import IntegrityError

from src.domain.exceptions import DomainError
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
