from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.models import Base

logger = logging.getLogger(__name__)
settings = get_settings()

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def initialize_database() -> None:
    last_error: Exception | None = None
    for attempt in range(1, settings.database_connect_attempts + 1):
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            Base.metadata.create_all(engine)
            logger.info("database is ready")
            return
        except Exception as exc:  # startup retry handles driver/network failures
            last_error = exc
            logger.warning(
                "database unavailable attempt=%s/%s",
                attempt,
                settings.database_connect_attempts,
            )
            if attempt < settings.database_connect_attempts:
                time.sleep(settings.retry_delay_seconds)
    raise RuntimeError("database did not become ready") from last_error


@contextmanager
def session_scope() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
