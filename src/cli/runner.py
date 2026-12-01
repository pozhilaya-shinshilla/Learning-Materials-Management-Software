"""Подготовка окружения и запуск интерактивного консольного интерфейса."""

from __future__ import annotations

import logging

from src.cli.app import CliApplication
from src.cli.console_io import ConsoleIO
from src.configs.settings import load_server_settings
from src.domain.exceptions import DomainError
from src.runtime import (
    build_runtime_context,
    check_configuration,
    prepare_database,
    shutdown_runtime,
)


def run_cli() -> None:
    """Запустить консольную версию после проверки настроек и подготовки PostgreSQL."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    try:
        check_configuration()
        prepare_database(load_server_settings())
        context = build_runtime_context()
        CliApplication(context, ConsoleIO()).run()
    except DomainError as error:
        logging.error("Не удалось запустить консольное приложение: %s", error)
        raise SystemExit(1) from error
    finally:
        shutdown_runtime()
