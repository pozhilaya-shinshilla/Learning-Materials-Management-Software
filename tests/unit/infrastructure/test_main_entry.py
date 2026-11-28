"""Проверка единой точки входа приложения."""

from __future__ import annotations

from src import main as entry
from src.configs.settings import ServerSettings


def test_main_starts_uvicorn_with_application_factory(monkeypatch):
    calls = []
    settings = ServerSettings(host="127.0.0.1", port=8123)
    monkeypatch.setattr(entry, "load_server_settings", lambda: settings)
    monkeypatch.setattr(entry.uvicorn, "run", lambda app, **kwargs: calls.append((app, kwargs)))

    entry.main()

    assert calls == [
        (
            "src.api.app:create_app",
            {
                "factory": True,
                "host": "127.0.0.1",
                "port": 8123,
                "log_level": "info",
            },
        )
    ]
