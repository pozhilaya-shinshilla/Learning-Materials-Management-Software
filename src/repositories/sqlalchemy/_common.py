"""SQLAlchemy-репозитории: конкретные репозитории моделей.

Здесь всё как в методичке (раздел 12): репозиторий работает с ORM-моделями, получает
`Session` снаружи, делает `flush()`, но не фиксирует транзакцию, и не содержит
бизнес-правил. Доменные dataclass-ы и мапперы сюда не попадают: их подключает слой
адаптеров `src/repositories/domain_adapters/`.
"""

from __future__ import annotations

import re

from sqlalchemy.orm import Session, scoped_session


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
