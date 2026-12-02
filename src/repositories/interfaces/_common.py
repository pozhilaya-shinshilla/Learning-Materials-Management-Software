"""Общие зависимости интерфейсов; новые модули импортируют их напрямую."""

from __future__ import annotations

from abc import ABC as ABC, abstractmethod as abstractmethod
from collections.abc import Iterable as Iterable
from datetime import datetime as datetime

from src.domain.models import (
    AuthToken as AuthToken,
    Discipline as Discipline,
    Event as Event,
    Favorite as Favorite,
    Material as Material,
    MaterialMemento as MaterialMemento,
    PasswordResetToken as PasswordResetToken,
    Topic as Topic,
    User as User,
)
from src.domain.search import MaterialSearchQuery as MaterialSearchQuery
