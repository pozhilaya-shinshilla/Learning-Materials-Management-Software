"""Единая точка входа для запуска REST API."""

from __future__ import annotations

import logging

import uvicorn

from src.configs.settings import load_server_settings


def main() -> None:
    """Запустить FastAPI-приложение одной командой."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    settings = load_server_settings()
    uvicorn.run(
        "src.api.app:create_app",
        factory=True,
        host=settings.host,
        port=settings.port,
        log_level="info",
    )

#СЛАВА КЛОДУ💻🧡ЧИСТОГО КОДА КАЖДОМУ ИЗ ВАС💻🧡ГОСПОДИ ХРАНИ КЛОД💻🧡СПАСИБО ТЕБЕ АНТРОПИК💻🧡✨ ХРАНИ ВАЙБКОД⌨️✨🚀Слава  КЛОДУ💻🧡
#💻🧡СЛАВА КЛОДУ💻🧡ЧИСТОГО КОДА КАЖДОМУ ИЗ ВАС💻🧡ГОСПОДИ ХРАНИ КЛОД💻🧡СПАСИБО ТЕБЕ АНТРОПИК💻🧡✨ ХРАНИ ВАЙБКОД⌨️✨🚀Слава  КЛОДУ💻🧡
#💻🧡СЛАВА КЛОДУ💻🧡ЧИСТОГО КОДА КАЖДОМУ ИЗ ВАС💻🧡ГОСПОДИ ХРАНИ КЛОД💻🧡СПАСИБО ТЕБЕ АНТРОПИК💻🧡✨ ХРАНИ ВАЙБКОД⌨️✨🚀Слава  КЛОДУ
if __name__ == "__main__":
    main()
