from __future__ import annotations

from src.database.mappers import MaterialMapper
from src.domain.exceptions import AccountDeletedError
from src.domain.models import Material
from src.domain.search import MaterialSearchQuery
from src.repositories import interfaces, sqlalchemy as orm
from src.repositories.sqlalchemy import SessionLike

from ._common import _translate_conflicts


class SqlMaterialRepository(interfaces.MaterialRepository):
    """Материалы в PostgreSQL."""

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session = session
        self._repository = orm.MaterialRepository(session)
        self._users = orm.UserRepository(session)
        self._mapper = MaterialMapper()

    def add(self, material: Material) -> Material:
        """Сохранить материал с id; удаление автора во время загрузки завершает сеанс."""
        with _translate_conflicts(
            self._session, {"fk_materials_author_id_users": AccountDeletedError}
        ):
            entity = self._repository.add(self._mapper.to_entity(material))
        material.id = entity.id
        return material

    def get_by_id(self, material_id: int) -> Material | None:
        """Вернуть материал с указанным id или None, если его нет."""
        entity = self._repository.get_by_id(material_id)
        return self._mapper.to_domain(entity) if entity else None

    def get_by_id_for_update(
        self, material_id: int, *, acting_user_id: int | None = None
    ) -> Material | None:
        """Вернуть материал, заблокировав его строку; чужие правки выстраиваются в очередь.

        Сначала блокируются пользователи (действующий и автор, по возрастанию id), потом сам
        материал: тот же порядок, в котором идёт удаление пользователя. Автор известен только
        из материала, поэтому его читают без блокировки; он меняется лишь при удалении автора
        (`SET NULL`), а это пользователь, которого мы как раз блокируем.
        """
        exists, author_id = self._repository.find_author(material_id)
        if not exists:
            return None
        wanted = {uid for uid in (acting_user_id, author_id) if uid is not None}
        locked = self._users.lock_many(wanted)
        if acting_user_id is not None and acting_user_id not in locked:
            raise AccountDeletedError()
        entity = self._repository.get_for_update(material_id)
        return self._mapper.to_domain(entity) if entity else None

    def list_all(self) -> list[Material]:
        """Вернуть все материалы (по возрастанию id)."""
        return [self._mapper.to_domain(e) for e in self._repository.get_all()]

    def search(self, query: MaterialSearchQuery) -> list[Material]:
        """Найти материалы по запросу: отбор, полнотекстовый поиск и сортировка делает БД."""
        return [self._mapper.to_domain(e) for e in self._repository.search(query)]

    def count(self, query: MaterialSearchQuery) -> int:
        """Посчитать материалы, подходящие под запрос (без страницы)."""
        return self._repository.count(query)

    def update(self, material: Material) -> None:
        """Сохранить изменения существующего материала (`updated_at` обновится само)."""
        entity = self._repository.get_by_id(material.id)
        if entity is not None:
            self._mapper.apply(entity, material)
            self._repository.update(entity)

    def delete(self, material_id: int) -> None:
        """Удалить материал; закладки на него удалит БД (CASCADE)."""
        entity = self._repository.get_by_id(material_id)
        if entity is not None:
            self._repository.delete(entity)
            self._session.expire_all()
