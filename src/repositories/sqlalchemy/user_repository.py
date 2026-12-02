from __future__ import annotations

from collections.abc import Iterable

from sqlalchemy import exists, func, select
from sqlalchemy.engine import Row

from src.database.models import MaterialEntity, UserEntity, favorites

from ._common import SessionLike


class UserRepository:
    """Репозиторий пользователей (и их избранного)."""

    model = UserEntity

    def get_all(self) -> list[UserEntity]:
        """Вернуть всех пользователей по возрастанию id."""
        statement = select(UserEntity).order_by(UserEntity.id)
        return list(self._session.scalars(statement))

    def get_by_login(self, login: str) -> UserEntity | None:
        """Найти пользователя по логину (точное совпадение)."""
        statement = select(UserEntity).where(UserEntity.login == login)
        return self._session.scalars(statement).first()

    def get_by_email(self, email: str) -> UserEntity | None:
        """Найти пользователя по email без учёта регистра.

        `lower(email) = lower(:email)` совпадает с выражением уникального индекса
        `uq_users_lower_email`, поэтому поиск идёт по индексу.
        """
        statement = select(UserEntity).where(func.lower(UserEntity.email) == func.lower(email))
        return self._session.scalars(statement).first()

    def lock(self, user_id: int) -> bool:
        """Взять блокировку строки пользователя (`FOR NO KEY UPDATE`) до конца транзакции.

        Слабее `FOR UPDATE`: не мешает другим транзакциям добавлять строки со ссылкой на
        пользователя (события, закладки), но двое с `lock` выстраиваются в очередь.
        """
        statement = (
            select(UserEntity.id).where(UserEntity.id == user_id).with_for_update(key_share=True)
        )
        return self._session.scalar(statement) is not None

    def lock_many(self, user_ids: Iterable[int], *, exclusive: bool = False) -> set[int]:
        """Заблокировать строки пользователей в порядке возрастания id; вернуть найденные id.

        `ORDER BY id` стоит под блокировкой строк (`LockRows` в плане запроса), поэтому строки
        действительно берутся по возрастанию. Слабая блокировка — `FOR KEY SHARE`: такую же
        берёт внешний ключ при записи события, а мешает она только удалению пользователя.
        Сильная — `FOR UPDATE`, как у самого `DELETE`.
        """
        ids = sorted(set(user_ids))
        if not ids:
            return set()
        statement = (
            select(UserEntity.id)
            .where(UserEntity.id.in_(ids))
            .order_by(UserEntity.id)
            .with_for_update(read=not exclusive, key_share=not exclusive)
        )
        return set(self._session.scalars(statement))

    def add_favorite(self, user: UserEntity, material: MaterialEntity) -> None:
        """Добавить материал в избранное: связь «многие ко многим» через `relationship`."""
        user.favorite_materials.append(material)
        self._session.flush()

    def remove_favorite(self, user: UserEntity, material: MaterialEntity) -> None:
        """Убрать материал из избранного, если он там есть."""
        if material in user.favorite_materials:
            user.favorite_materials.remove(material)
            self._session.flush()

    def has_favorite(self, user_id: int, material_id: int) -> bool:
        """Вернуть, лежит ли материал в избранном пользователя."""
        statement = select(
            exists().where(favorites.c.user_id == user_id, favorites.c.material_id == material_id)
        )
        return bool(self._session.scalar(statement))

    def get_favorite_rows(self, user_id: int) -> list[Row]:
        """Вернуть строки избранного пользователя (с датой добавления), от старых к новым."""
        statement = (
            select(favorites)
            .where(favorites.c.user_id == user_id)
            .order_by(favorites.c.added_at, favorites.c.material_id)
        )
        return list(self._session.execute(statement))

    def get_favorite_row(self, user_id: int, material_id: int) -> Row | None:
        """Вернуть одну строку избранного или None."""
        statement = select(favorites).where(
            favorites.c.user_id == user_id, favorites.c.material_id == material_id
        )
        return self._session.execute(statement).first()

    def __init__(self, session: SessionLike) -> None:
        """Подключить зависимости репозитория."""
        self._session: SessionLike = session

    def add(self, entity: UserEntity) -> UserEntity:
        """Добавить сущность в сессию и отправить INSERT."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def get_by_id(self, entity_id: int) -> UserEntity | None:
        """Найти сущность по первичному ключу."""
        return self._session.get(self.model, entity_id)

    def update(self, entity: UserEntity) -> UserEntity:
        """Сохранить изменения существующей сущности."""
        self._session.add(entity)
        self._session.flush()
        return entity

    def delete(self, entity: UserEntity) -> None:
        """Удалить сущность."""
        self._session.delete(entity)
        self._session.flush()
