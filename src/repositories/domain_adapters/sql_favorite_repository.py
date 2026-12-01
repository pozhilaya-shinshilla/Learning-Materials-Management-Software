from __future__ import annotations

from ._common import (
    AccountDeletedError,
    DuplicateFavoriteError,
    Favorite,
    FavoriteMapper,
    MaterialNotFoundError,
    SessionLike,
    _translate_conflicts,
    interfaces,
    orm,
)


class SqlFavoriteRepository(interfaces.FavoriteRepository):
    """Избранное в PostgreSQL: связь «многие ко многим» пользователей и материалов."""

    def __init__(self, session: SessionLike) -> None:
        self._session = session
        self._users = orm.UserRepository(session)
        self._materials = orm.MaterialRepository(session)
        self._mapper = FavoriteMapper()

    def add(self, favorite: Favorite) -> Favorite:
        """Добавить материал в избранное; дубль отклонит составной первичный ключ.

        Дату добавления ставит БД (`DEFAULT now()`), поэтому возвращается строка из таблицы.
        """
        user = self._users.get_by_id(favorite.user_id)
        material = self._materials.get_by_id(favorite.material_id)
        # Сервис уже проверил оба id, но между проверкой и записью другой пользователь
        # мог удалить материал или учётную запись.
        if user is None:
            raise AccountDeletedError()
        if material is None:
            raise MaterialNotFoundError(material_id=favorite.material_id)
        with _translate_conflicts(
            self._session,
            {
                "pk_favorites": lambda: DuplicateFavoriteError(title=material.title),
                "fk_favorites_material_id_materials": lambda: MaterialNotFoundError(
                    material_id=favorite.material_id
                ),
                "fk_favorites_user_id_users": AccountDeletedError,
            },
        ):
            self._users.add_favorite(user, material)
        row = self._users.get_favorite_row(favorite.user_id, favorite.material_id)
        return self._mapper.to_domain(row)

    def remove(self, user_id: int, material_id: int) -> None:
        """Удалить закладку из избранного, если она есть."""
        user = self._users.get_by_id(user_id)
        material = self._materials.get_by_id(material_id)
        if user is not None and material is not None:
            self._users.remove_favorite(user, material)

    def list_by_user(self, user_id: int) -> list[Favorite]:
        """Вернуть все закладки указанного пользователя (от старых к новым)."""
        return [self._mapper.to_domain(row) for row in self._users.get_favorite_rows(user_id)]

    def exists(self, user_id: int, material_id: int) -> bool:
        """Вернуть, добавил ли пользователь материал в избранное."""
        return self._users.has_favorite(user_id, material_id)

