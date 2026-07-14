from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str
    rabbitmq_url: str
    rabbitmq_queue: str
    rabbitmq_dead_letter_queue: str
    database_connect_attempts: int
    retry_delay_seconds: float
    log_level: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            database_url=os.getenv(
                "DATABASE_URL",
                "postgresql+psycopg://credit:credit@localhost:5432/credit",
            ),
            rabbitmq_url=os.getenv(
                "RABBITMQ_URL",
                "amqp://credit:credit@localhost:5672/%2F",
            ),
            rabbitmq_queue=os.getenv("RABBITMQ_QUEUE", "credit_applications"),
            rabbitmq_dead_letter_queue=os.getenv(
                "RABBITMQ_DEAD_LETTER_QUEUE",
                "credit_applications.dead",
            ),
            database_connect_attempts=int(os.getenv("DATABASE_CONNECT_ATTEMPTS", "30")),
            retry_delay_seconds=float(os.getenv("RETRY_DELAY_SECONDS", "2")),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        )


@lru_cache
def get_settings() -> Settings:
    return Settings.from_env()
