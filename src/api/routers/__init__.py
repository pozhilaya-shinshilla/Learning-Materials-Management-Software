"""Роутеры REST API: по одному модулю на раздел."""

from fastapi import APIRouter

from src.auth import router as auth
from src.disciplines import router as disciplines
from src.events import router as events
from src.favorites import router as favorites
from src.materials import router as materials
from src.topics import router as topics
from src.users import router as users

ALL_ROUTERS: list[APIRouter] = [
    auth.router,
    materials.router,
    disciplines.router,
    topics.router,
    favorites.router,
    users.router,
    events.router,
]
