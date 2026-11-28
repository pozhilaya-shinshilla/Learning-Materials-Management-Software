"""Файлы развёртывания: защита от случайных поломок (Docker в тестах не запускается)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def test_dockerfile_starts_the_single_entry_point_as_non_root():
    dockerfile = read("Dockerfile")
    assert 'CMD ["python", "-m", "src.main"]' in dockerfile
    assert "USER app" in dockerfile
    assert "HEALTHCHECK" in dockerfile and "/api/health" in dockerfile
    assert "--frozen" in dockerfile  # версии зависимостей строго из uv.lock


def test_dockerfile_copies_what_the_app_needs():
    dockerfile = read("Dockerfile")
    for required in ("alembic.ini", "migrations", "src"):
        assert f"COPY {required}" in dockerfile


def test_secrets_and_junk_stay_out_of_the_image():
    ignored = set(read(".dockerignore").split())
    assert {".env", ".venv", ".git", "data"} <= ignored
    assert "!.env.example" in ignored


def test_compose_runs_app_after_a_healthy_database():
    compose = read("docker-compose.yaml")
    assert "  app:" in compose and "  db:" in compose
    assert "condition: service_healthy" in compose
    assert "@db:5432" in compose  # внутри сети compose база доступна по имени сервиса
    assert "lms_uploads:/app/data" in compose  # загрузки переживают пересоздание контейнера
    assert "restart: unless-stopped" in compose
