from __future__ import annotations

from collections.abc import Iterator

from fastapi import Request
from sqlalchemy.orm import Session

from core.db import get_sessionmaker
from skillmatch_api.state import AppState, refresh_if_stale


def get_db() -> Iterator[Session]:
    session = get_sessionmaker()()
    try:
        yield session
    finally:
        session.close()


def get_state(request: Request) -> AppState:
    st: AppState = request.app.state.sm
    refresh_if_stale(st)
    return st
