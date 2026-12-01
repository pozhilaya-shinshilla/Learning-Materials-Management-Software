"""Единая точка входа: консольный режим по умолчанию или REST API по APP_MODE=api."""

from __future__ import annotations

import logging
import os

import uvicorn

from src.cli.runner import run_cli
from src.configs.settings import load_server_settings


def run_api() -> None:
    """Запустить REST API через Uvicorn."""
    settings = load_server_settings()
    uvicorn.run(
        "src.api.app:create_app",
        factory=True,
        host=settings.host,
        port=settings.port,
        log_level="info",
    )


def main() -> None:
    """Запустить CLI (по умолчанию) или REST API в зависимости от APP_MODE."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    mode = os.getenv("APP_MODE", "cli").strip().lower()
    if mode == "api":
        run_api()
    elif mode == "cli":
        run_cli()
    else:
        raise SystemExit("APP_MODE должен быть 'cli' или 'api'.")


if __name__ == "__main__":
    main()

