"""Фикстуры тестов БД. Общие (`db_engine`, `db_session`, ...) лежат в `tests/conftest.py`."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.domain.enums import Role


@pytest.fixture
def repositories(db_repositories):
    """В тестах каталога `db` репозитории настоящие: PostgreSQL."""
    return db_repositories


@pytest.fixture
def repos(repositories) -> SimpleNamespace:
    """Набор из шести репозиториев PostgreSQL на одной сессии теста."""
    return SimpleNamespace(
        users=repositories.users,
        disciplines=repositories.disciplines,
        topics=repositories.topics,
        materials=repositories.materials,
        favorites=repositories.favorites,
        events=repositories.events,
    )


@pytest.fixture
def build_app(session_factory, tmp_path):
    """Фабрика «процессов» приложения: каждый вызов — новый контекст со своим менеджером
    транзакций и своим отправщиком писем, но над одной и той же БД (как несколько воркеров
    веб-приложения или перезапуск процесса)."""
    from src.bootstrap import build_application_context
    from src.configs.settings import AdminSettings
    from src.database.transaction import TransactionManager
    from src.bootstrap import RepositorySet
    from src.repositories.domain_adapters import (
        SqlAuthTokenRepository, SqlDisciplineRepository, SqlEventRepository,
        SqlFailedLoginRepository, SqlFavoriteRepository, SqlMaterialRepository,
        SqlMaterialRevisionRepository, SqlPasswordResetTokenRepository, SqlTopicRepository,
        SqlUserRepository,
    )
    from tests.fakes import RecordingEmailSender

    def build():
        transactions = TransactionManager(session_factory)
        sender = RecordingEmailSender()
        repositories = RepositorySet(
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
        )
        context = build_application_context(
            repositories,
            email_sender=sender,
            upload_root=tmp_path / "uploads",
            admin=AdminSettings("admin", "admin@example.org", "Admin12345!"),
            transaction_scope=transactions.transaction,
            transaction_hooks=transactions,
        )
        return SimpleNamespace(context=context, mail=sender)

    return build


@pytest.fixture
def apps(build_app):
    """Два независимых «процесса» с администратором, вошедшим в каждом."""
    first, second = build_app(), build_app()
    for app in (first, second):
        app.admin = app.context.auth.login("admin", "Admin12345!")
    return first, second


@pytest.fixture
def bob(apps):
    first, _ = apps
    return first.context.user_management.create_user(
        first.admin, "bob", "bob@example.org", "Password123!", Role.STUDENT
    )


def make_catalog(app):
    """Дисциплина и тема для материалов."""
    catalog = app.context.catalog
    discipline = catalog.create_discipline(app.admin, "Математика")
    return discipline, catalog.create_topic(app.admin, "Алгебра", discipline.id)


def make_material(app, tmp_path, title: str, author=None):
    """Материал с файлом; автор по умолчанию — администратор процесса."""
    discipline, topic = make_catalog(app)
    source = tmp_path / "lecture.pdf"
    source.write_bytes(b"12345")
    return app.context.material.create_material(
        author or app.admin, title, "описание", discipline.id, topic.id, source
    )


@pytest.fixture
def material(apps, tmp_path):
    return make_material(apps[0], tmp_path, "A")
