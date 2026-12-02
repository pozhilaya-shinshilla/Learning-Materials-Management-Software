from __future__ import annotations

import pytest

from src.auth.service import AuthService
from src.auth.session import SessionService
from src.bootstrap import ApplicationContext
from src.catalog.service import CatalogService
from src.events.service import EventLogService
from src.favorites.service import FavoriteService
from src.materials.search import SearchService
from src.materials.service import MaterialService
from src.notifications.email_sender import EmailSender
from src.storage.file_storage import LocalFileStorage
from src.users.service import UserManagementService
from src.domain.enums import Role
from tests.fakes import PlainPasswordHasher, RecordingEmailSender
from tests.memory import InMemoryRepositories


@pytest.fixture
def mail() -> EmailSender:
    return RecordingEmailSender()


@pytest.fixture
def repository_factory() -> InMemoryRepositories:
    """Изолированное семейство репозиториев в памяти для CLI-тестов."""
    return InMemoryRepositories()


@pytest.fixture
def app(tmp_path, mail, repositories) -> ApplicationContext:
    """Контекст из актуальных сервисов и in-memory репозиториев без автоадминистратора."""
    hasher = PlainPasswordHasher()
    log = EventLogService(repositories.events)
    auth = AuthService(
        repositories.users, repositories.password_reset_tokens, hasher, log, mail
    )
    users = UserManagementService(repositories.users, hasher, log, repositories.auth_tokens)
    material = MaterialService(
        repositories.materials,
        repositories.disciplines,
        repositories.topics,
        repositories.material_revisions,
        log,
        LocalFileStorage(tmp_path / "storage"),
    )
    catalog = CatalogService(repositories.disciplines, repositories.topics, log)
    search = SearchService(repositories.materials)
    favorite = FavoriteService(repositories.favorites, repositories.materials, log)
    session = SessionService(auth, repositories.users, repositories.auth_tokens)
    return ApplicationContext(
        auth=auth,
        user_management=users,
        material=material,
        search=search,
        favorite=favorite,
        event_log=log,
        catalog=catalog,
        session=session,
    )


@pytest.fixture
def admin(app):
    from src.domain.models import User

    return app.user_management_service._user_repository.add(
        User(0, "boss", "boss@example.org", "hashed:Password1!", Role.ADMIN)
    )


@pytest.fixture
def make_account(app, admin):
    def _make(login: str, role: Role = Role.STUDENT):
        return app.user_management_service.create_user(
            admin, login, f"{login}@example.org", "Password1!", role
        )

    return _make


@pytest.fixture
def teacher(make_account):
    return make_account("teacher", Role.TEACHER)


@pytest.fixture
def student(make_account):
    return make_account("student", Role.STUDENT)


@pytest.fixture
def seeded(app, teacher, tmp_path):
    """Каталог с одной дисциплиной, двумя темами и одним материалом."""
    math = app.catalog_service.create_discipline(teacher, "Математика")
    algebra = app.catalog_service.create_topic(teacher, "Алгебра", math.id)
    app.catalog_service.create_topic(teacher, "Геометрия", math.id)
    source = tmp_path / "lecture.pdf"
    source.write_bytes(b"content")
    material = app.material_service.create_material(
        teacher, "Линейные уравнения", "Решение систем", math.id, algebra.id, source
    )
    return math, algebra, material
