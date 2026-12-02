from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass
from pathlib import Path
from typing import cast, TypeVar

from sqlalchemy.orm import Session, sessionmaker

from src.auth.service import AuthService
from src.auth.session import SessionService
from src.auth.token_revocation import TokenRevocationObserver
from src.catalog.service import CatalogService
from src.configs.settings import (
    AdminSettings,
    load_admin_settings,
    load_app_timezone,
    load_smtp_settings,
)
from src.database.transaction import TransactionalService, TransactionManager
from src.database.transaction_hooks import TransactionHooks
from src.domain.enums import Role
from src.domain.models import User
from src.events.service import EventLogService
from src.favorites.service import FavoriteService
from src.materials.search import SearchService
from src.materials.service import MaterialService
from src.notifications.email_sender import (
    ConsoleEmailSender,
    EmailSender,
    LoggingEmailSender,
    RetryingEmailSender,
)
from src.notifications.login_alerts import FailedLoginAlertObserver
from src.notifications.smtp_sender import SmtpEmailSender
from src.repositories.domain_adapters import (
    SqlAuthTokenRepository,
    SqlDisciplineRepository,
    SqlEventRepository,
    SqlFailedLoginRepository,
    SqlFavoriteRepository,
    SqlMaterialRepository,
    SqlMaterialRevisionRepository,
    SqlPasswordResetTokenRepository,
    SqlTopicRepository,
    SqlUserRepository,
)
from src.repositories.interfaces import (
    AuthTokenRepository,
    DisciplineRepository,
    EventRepository,
    FailedLoginRepository,
    FavoriteRepository,
    MaterialRepository,
    MaterialRevisionRepository,
    PasswordResetTokenRepository,
    TopicRepository,
    UserRepository,
)
from src.security.password_hasher import PasswordHasher, Pbkdf2PasswordHasher
from src.storage.file_storage import LocalFileStorage
from src.users.service import UserManagementService

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_UPLOAD_STORAGE_ROOT = _PROJECT_ROOT / "data" / "uploads"


@dataclass
class RepositorySet:
    """Набор независимых репозиториев, созданных в корне приложения."""

    users: UserRepository
    disciplines: DisciplineRepository
    topics: TopicRepository
    materials: MaterialRepository
    favorites: FavoriteRepository
    events: EventRepository
    password_reset_tokens: PasswordResetTokenRepository
    auth_tokens: AuthTokenRepository
    failed_logins: FailedLoginRepository
    material_revisions: MaterialRevisionRepository


@dataclass
class ApplicationContext:
    """Объединяет все готовые к работе сервисы, от которых зависит интерфейс."""

    auth: AuthService
    user_management: UserManagementService
    material: MaterialService
    search: SearchService
    favorite: FavoriteService
    event_log: EventLogService
    catalog: CatalogService
    session: SessionService

    @property
    def auth_service(self) -> AuthService:
        """Сервис авторизации для консольного интерфейса."""
        return self.auth

    @property
    def user_management_service(self) -> UserManagementService:
        """Сервис пользователей для консольного интерфейса."""
        return self.user_management

    @property
    def material_service(self) -> MaterialService:
        """Сервис материалов для консольного интерфейса."""
        return self.material

    @property
    def search_service(self) -> SearchService:
        """Сервис поиска для консольного интерфейса."""
        return self.search

    @property
    def favorite_service(self) -> FavoriteService:
        """Сервис избранного для консольного интерфейса."""
        return self.favorite

    @property
    def event_log_service(self) -> EventLogService:
        """Сервис журнала событий для консольного интерфейса."""
        return self.event_log

    @property
    def catalog_service(self) -> CatalogService:
        """Сервис каталога для консольного интерфейса."""
        return self.catalog

    @property
    def session_service(self) -> SessionService:
        """Сервис сессий для консольного интерфейса."""
        return self.session


def build_application_context(
    repositories: RepositorySet,
    email_sender: EmailSender | None = None,
    upload_root: Path | None = None,
    admin: AdminSettings | None = None,
    transaction_scope: Callable[[], AbstractContextManager[None]] | None = None,
    transaction_hooks: TransactionHooks | None = None,
) -> ApplicationContext:
    """Собрать сервисы из переданных репозиториев и создать администратора.

    `repositories` обязателен: при запуске используются реализации SQLAlchemy,
    а в тестах допускаются реализации в памяти. `transaction_scope` — контекстный менеджер
    транзакции: каждая операция сервиса выполняется внутри него, а фиксирует транзакцию
    владелец сессии, а не репозиторий. Без него транзакцией управляет вызывающий код
    (так собираются тесты).
    `transaction_hooks` — тот же владелец транзакции (`TransactionManager`) в роли «по исходу»:
    письма и удаление файлов откладываются до фиксации, а копия файла убирается при откате.
    Область транзакции и хуки задаются вместе: письмо, отправленное из открытой транзакции,
    держало бы соединение с БД и могло уйти, хотя транзакция откатится.
    `email_sender`, `upload_root` и `admin` можно подменить: без подмены письма выводятся в консоль,
    файлы сохраняются в `data/uploads`, а данные администратора берутся из переменных окружения
    или `.env` (см. `load_admin_settings`).

    Применяемые паттерны: «Заместитель»
    (транзакция на операцию сервиса), «Декоратор» (повтор и лог отправки писем), «Адаптер»
    (SMTP), «Наблюдатель» (письмо о неудачных входах, отзыв токенов после смены пароля),
    «Хранитель» (история правок в БД), «Фасад» (`SessionService`: вход по токену для REST API).
    """
    if (transaction_scope is None) != (transaction_hooks is None):
        raise ValueError("transaction_scope и transaction_hooks задаются только вместе")
    user_repository = repositories.users
    discipline_repository = repositories.disciplines
    topic_repository = repositories.topics
    material_repository = repositories.materials
    favorite_repository = repositories.favorites
    event_repository = repositories.events

    password_hasher = Pbkdf2PasswordHasher()
    file_storage = LocalFileStorage(upload_root or _UPLOAD_STORAGE_ROOT)
    mail = LoggingEmailSender(RetryingEmailSender(email_sender or _default_email_sender()))
    event_log = EventLogService(event_repository)
    event_log.subscribe(
        FailedLoginAlertObserver(
            user_repository,
            repositories.failed_logins,
            mail,
            transaction_hooks=transaction_hooks,
        )
    )
    auth_token_repository = repositories.auth_tokens
    event_log.subscribe(TokenRevocationObserver(auth_token_repository))
    auth = AuthService(
        user_repository,
        repositories.password_reset_tokens,
        password_hasher,
        event_log,
        mail,
        transaction_hooks=transaction_hooks,
    )
    user_management = UserManagementService(
        user_repository, password_hasher, event_log, auth_token_repository
    )
    material = MaterialService(
        material_repository,
        discipline_repository,
        topic_repository,
        repositories.material_revisions,
        event_log,
        file_storage,
        transaction_hooks=transaction_hooks,
    )
    search = SearchService(material_repository, load_app_timezone())
    favorite = FavoriteService(favorite_repository, material_repository, event_log)
    catalog = CatalogService(discipline_repository, topic_repository, event_log)
    session = SessionService(auth, user_repository, auth_token_repository)

    with (transaction_scope or nullcontext)():
        _seed_admin(user_repository, password_hasher, admin or load_admin_settings())

    return ApplicationContext(
        auth=wrap_service(auth, transaction_scope),
        user_management=wrap_service(user_management, transaction_scope),
        material=wrap_service(material, transaction_scope),
        search=wrap_service(search, transaction_scope),
        favorite=wrap_service(favorite, transaction_scope),
        event_log=wrap_service(event_log, transaction_scope),
        catalog=wrap_service(catalog, transaction_scope),
        session=wrap_service(session, transaction_scope),
    )


ServiceT = TypeVar("ServiceT")


def wrap_service(
    service: ServiceT,
    transaction_scope: Callable[[], AbstractContextManager[None]] | None,
) -> ServiceT:
    """Вернуть сервис или его транзакционный заместитель."""
    if transaction_scope is None:
        return service
    return cast(ServiceT, TransactionalService(service, transaction_scope))


def _default_email_sender() -> EmailSender:
    """Выбрать отправщика писем: SMTP, если он настроен, иначе имитация в консоли."""
    smtp_settings = load_smtp_settings()
    if smtp_settings is None:
        return ConsoleEmailSender()
    return SmtpEmailSender(smtp_settings)


def _seed_admin(
    user_repository: UserRepository,
    password_hasher: PasswordHasher,
    admin: AdminSettings,
) -> None:
    """Создать администратора с заданными учётными данными, если его ещё нет."""
    if user_repository.get_by_login(admin.login) is not None:
        return
    user_repository.add(
        User(
            id=0,
            login=admin.login,
            email=admin.email,
            password_hash=password_hasher.hash(admin.password),
            role=Role.ADMIN,
        )
    )


def build_transactional_context(
    session_factory: sessionmaker[Session],
    *,
    admin: AdminSettings | None = None,
    email_sender: EmailSender | None = None,
    upload_root: Path | None = None,
) -> ApplicationContext:
    """Собрать приложение поверх PostgreSQL: сессия — единица работы (Unit of Work).

    Единственное место, где `TransactionManager` соединяется с репозиториями и сервисами.
    Им пользуются REST API и тесты, поэтому правила транзакций,
    блокировок и отложенных писем у них одинаковые.
    """
    transactions = TransactionManager(session_factory)
    return build_application_context(
        repositories=RepositorySet(
            users=SqlUserRepository(transactions.session),
            disciplines=SqlDisciplineRepository(transactions.session),
            topics=SqlTopicRepository(transactions.session),
            materials=SqlMaterialRepository(transactions.session),
            favorites=SqlFavoriteRepository(transactions.session),
            events=SqlEventRepository(transactions.session),
            password_reset_tokens=SqlPasswordResetTokenRepository(transactions.session),
            auth_tokens=SqlAuthTokenRepository(transactions.session),
            failed_logins=SqlFailedLoginRepository(transactions.session),
            material_revisions=SqlMaterialRevisionRepository(transactions.session),
        ),
        email_sender=email_sender,
        upload_root=upload_root,
        admin=admin,
        transaction_scope=transactions.transaction,
        transaction_hooks=transactions,
    )
