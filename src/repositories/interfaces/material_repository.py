from __future__ import annotations

from abc import ABC, abstractmethod

from src.domain.models import Material
from src.domain.search import MaterialSearchQuery


class MaterialRepository(ABC):
    """Контракт хранения материалов."""

    @abstractmethod
    def add(self, material: Material) -> Material:
        """Сохранить новый материал и вернуть его с присвоенным id."""

    @abstractmethod
    def get_by_id(self, material_id: int) -> Material | None:
        """Вернуть материал с указанным id или None, если его нет."""

    @abstractmethod
    def list_all(self) -> list[Material]:
        """Вернуть все материалы."""

    @abstractmethod
    def search(self, query: MaterialSearchQuery) -> list[Material]:
        """Вернуть материалы, подходящие под запрос, в запрошенном порядке.

        Отбор и сортировка выполняются в хранилище, а не после загрузки всего каталога.
        Если задан `limit`, возвращается только запрошенная страница (`offset` — сколько
        материалов пропустить).
        """

    @abstractmethod
    def count(self, query: MaterialSearchQuery) -> int:
        """Вернуть, сколько материалов подходит под запрос (без учёта `limit` и `offset`)."""

    @abstractmethod
    def get_by_id_for_update(
        self, material_id: int, *, acting_user_id: int | None = None
    ) -> Material | None:
        """Вернуть материал, заблокировав его строку до конца транзакции.

        Читает самое свежее состояние: если материал менялся в другой транзакции, дождётся её
        фиксации. Так две правки одного материала выполняются по очереди, а не вслепую
        поверх друг друга. None, если материала нет (в том числе уже удалён).

        `acting_user_id` — пользователь, от чьего имени материал меняют. Его строка и строка
        автора блокируются раньше самого материала (порядок «пользователь, затем материал»,
        как у удаления пользователя, которое обнуляет `author_id` у его материалов). Если
        пользователя уже удалили, выбрасывается `AccountDeletedError`: его сеанс закончился.
        """

    @abstractmethod
    def update(self, material: Material) -> None:
        """Сохранить изменения существующего материала."""

    @abstractmethod
    def delete(self, material_id: int) -> None:
        """Удалить материал по id."""
