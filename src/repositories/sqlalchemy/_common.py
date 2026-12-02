"""SQLAlchemy-репозитории: конкретные репозитории моделей.

Здесь всё как в методичке (раздел 12): репозиторий работает с ORM-моделями, получает
`Session` снаружи, делает `flush()`, но не фиксирует транзакцию, и не содержит
бизнес-правил. Доменные dataclass-ы и мапперы сюда не попадают: их подключает слой
адаптеров `src/repositories/domain_adapters.py`.
"""

from __future__ import annotations

import re
from collections.abc import Iterable as Iterable
from datetime import datetime as datetime

from sqlalchemy import delete as delete, exists as exists, func as func, literal_column as literal_column, select as select
from sqlalchemy.dialects.postgresql import to_tsquery as to_tsquery
from sqlalchemy.engine import Row as Row
from sqlalchemy.orm import Session, scoped_session

from src.database.models import SEARCH_CONFIG as SEARCH_CONFIG, AuthTokenEntity as AuthTokenEntity, DisciplineEntity as DisciplineEntity, EventEntity as EventEntity, FailedLoginEntity as FailedLoginEntity, MaterialEntity as MaterialEntity, MaterialRevisionEntity as MaterialRevisionEntity, PasswordResetTokenEntity as PasswordResetTokenEntity, TopicEntity as TopicEntity, UserEntity as UserEntity, favorites as favorites, material_search_vector as material_search_vector
from src.domain.search import MaterialSearchQuery as MaterialSearchQuery
from src.repositories.sorting import DEFAULT_SORT_STRATEGIES as DEFAULT_SORT_STRATEGIES

# Номер «пространства» консультативных блокировок счётчика неудачных входов: блокировки
# PostgreSQL общие на всю базу, и чужие ключи не должны совпасть с нашими.
FAILED_LOGIN_LOCK_NAMESPACE = 7001

# Ограничиваем длину tsquery и допускаем только буквенно-цифровые токены.
_QUERY_WORD = re.compile(r"[0-9a-zа-яё]+")
_MAX_QUERY_WORDS = 20

# `scoped_session` ведёт себя как `Session`; его выдаёт TransactionManager (сессия на операцию).
type SessionLike = Session | scoped_session[Session]






def build_tsquery(text: str | None) -> str | None:
    """Превратить строку поиска в текст запроса `to_tsquery`: все слова, каждое как префикс.

    «лекции по пределам» → `'лекции':* & 'по':* & 'пределам':*`. Слова берутся только из букв
    и цифр, поэтому служебные символы `tsquery` (`& | ! ( ) :`) в запрос попасть не могут.
    Префикс `:*` позволяет находить материалы по началу слова («лек»), а морфологию
    (основы слов, «ё», стоп-слова) выполняет сам PostgreSQL. Пустая строка даёт `None`.
    """
    if not text:
        return None
    words = _QUERY_WORD.findall(text.casefold())[:_MAX_QUERY_WORDS]
    return " & ".join(f"'{word}':*" for word in words) or None
