from __future__ import annotations

from typing import Any

from sqlalchemy import func, literal_column, select
from sqlalchemy.dialects.postgresql import to_tsquery
from sqlalchemy.sql import ColumnElement, Select

from src.database.models import SEARCH_CONFIG, MaterialEntity, material_search_vector
from src.domain.search import MaterialSearchQuery
from src.repositories.sorting import DEFAULT_SORT_STRATEGIES

from ._common import SessionLike, build_tsquery


class MaterialRepository:
    """Репозиторий материалов."""

    model = MaterialEntity

    def search(self, query: MaterialSearchQuery) -> list[MaterialEntity]:
        """Найти материалы одним SQL-запросом: условия, полнотекстовый поиск, сортировка."""
        statement = self._filtered(select(MaterialEntity), query).order_by(
            *DEFAULT_SORT_STRATEGIES[query.sort_field].order_by(query.sort_order)
        )
        if query.limit is not None:
            statement = statement.limit(query.limit).offset(query.offset)
        return list(self._session.scalars(statement))

    def count(self, query: MaterialSearchQuery) -> int:
        """Посчитать материалы, подходящие под запрос (без страницы)."""
        statement = self._filtered(select(func.count()).select_from(MaterialEntity), query)
        return int(self._session.scalar(statement) or 0)

    def _filtered[T: tuple[Any, ...]](
        self, statement: Select[T], query: MaterialSearchQuery
    ) -> Select[T]:
        """Добавить к запросу условия отбора из `query`."""
        if query.discipline_id is not None:
            statement = statement.where(MaterialEntity.discipline_id == query.discipline_id)
        if query.topic_id is not None:
            statement = statement.where(MaterialEntity.topic_id == query.topic_id)
        if query.file_type is not None:
            statement = statement.where(MaterialEntity.file_type == query.file_type)
        if query.uploaded_from is not None:
            statement = statement.where(MaterialEntity.uploaded_at >= query.uploaded_from)
        if query.uploaded_before is not None:
            statement = statement.where(MaterialEntity.uploaded_at < query.uploaded_before)
        text_condition = self._text_condition(query.text)
        if text_condition is not None:
            statement = statement.where(text_condition)
        return statement

    def _text_condition(self, text: str | None) -> ColumnElement[bool] | None:
        """Условие полнотекстового поиска или `None`, если искать по тексту не нужно.

        Если запрос состоит только из стоп-слов («по», «и»), PostgreSQL выбрасывает их все:
        такой запрос не ограничивает выдачу, как и пустой.
        """
        source = build_tsquery(text)
        if source is None:
            return None
        tsquery = to_tsquery(literal_column(f"'{SEARCH_CONFIG}'::regconfig"), source)
        if not self._session.scalar(select(func.numnode(tsquery))):
            return None
        return material_search_vector().bool_op("@@")(tsquery)

    def get_all(self) -> list[MaterialEntity]:
        """Вернуть все материалы по возрастанию id."""
        statement = select(MaterialEntity).order_by(MaterialEntity.id)
        return list(self._session.scalars(statement))

    def get_for_update(self, material_id: int) -> MaterialEntity | None:
        """Прочитать материал с блокировкой строки (`FOR NO KEY UPDATE`).

        `populate_existing` обновляет уже загруженный в сессию объект: после ожидания чужой
        фиксации нужно состояние из базы, а не старая копия.
        """
        statement = (
            select(MaterialEntity)
            .where(MaterialEntity.id == material_id)
            .with_for_update(key_share=True)
            .execution_options(populate_existing=True)
        )
        return self._session.scalars(statement).first()

    def find_author(self, material_id: int) -> tuple[bool, int | None]:
        """Узнать без блокировки, есть ли материал и кто его автор: `(есть, id автора или None)`."""
        row = self._session.execute(
            select(MaterialEntity.author_id).where(MaterialEntity.id == material_id)
        ).first()
        return (False, None) if row is None else (True, row.author_id)

    def get_by_author(self, author_id: int) -> list[MaterialEntity]:
        """Найти все материалы автора по возрастанию id."""
        statement = (
            select(MaterialEntity)
            .where(MaterialEntity.author_id == author_id)
            .order_by(MaterialEntity.id)
        )
        return list(self._session.scalars(statement))

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session: SessionLike = session

    def add(self, entity: MaterialEntity) -> MaterialEntity:
        """Добавить сущность в сессию и отправить INSERT."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def get_by_id(self, entity_id: int) -> MaterialEntity | None:
        """Найти сущность по первичному ключу."""
        return self._session.get(self.model, entity_id)

    def update(self, entity: MaterialEntity) -> MaterialEntity:
        """Сохранить изменения существующей сущности."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def delete(self, entity: MaterialEntity) -> None:
        """Удалить сущность."""
        self._session.delete(entity)
        self._session.flush()
