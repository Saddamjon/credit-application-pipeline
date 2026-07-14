from __future__ import annotations

import logging
import time

import pika
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.config import get_settings
from app.database import SessionLocal, initialize_database
from app.decision import make_decision
from app.logging_config import configure_logging
from app.messaging import declare_queues
from app.models import CreditApplicationRecord
from app.schemas import ApplicationEnvelope

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()


def process_message(
    channel: pika.channel.Channel,
    method: pika.spec.Basic.Deliver,
    _properties: pika.BasicProperties,
    body: bytes,
) -> None:
    try:
        envelope = ApplicationEnvelope.model_validate_json(body)
    except ValidationError:
        logger.exception("invalid message sent to dead-letter queue")
        channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
        return

    session = SessionLocal()
    try:
        outcome = make_decision(envelope.application)
        session.add(CreditApplicationRecord.from_result(envelope, outcome))
        session.commit()
        channel.basic_ack(delivery_tag=method.delivery_tag)
        logger.info(
            "application processed application_id=%s client_id=%s decision=%s score=%s",
            envelope.application_id,
            envelope.application.client_id,
            outcome.decision.value,
            outcome.score,
        )
    except IntegrityError:
        session.rollback()
        duplicate = session.scalar(
            select(CreditApplicationRecord.application_id).where(
                CreditApplicationRecord.client_id == envelope.application.client_id
            )
        )
        if duplicate is not None:
            channel.basic_ack(delivery_tag=method.delivery_tag)
            logger.warning(
                "duplicate client ignored client_id=%s existing_application_id=%s",
                envelope.application.client_id,
                duplicate,
            )
        else:
            logger.exception(
                "database integrity error application_id=%s",
                envelope.application_id,
            )
            channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
    except SQLAlchemyError:
        session.rollback()
        logger.exception(
            "database error; message will be retried application_id=%s",
            envelope.application_id,
        )
        time.sleep(settings.retry_delay_seconds)
        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
    except Exception:
        session.rollback()
        logger.exception(
            "unexpected processing error application_id=%s",
            envelope.application_id,
        )
        channel.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
    finally:
        session.close()


def consume() -> None:
    initialize_database()
    while True:
        connection: pika.BlockingConnection | None = None
        try:
            connection = pika.BlockingConnection(
                pika.URLParameters(settings.rabbitmq_url)
            )
            channel = connection.channel()
            declare_queues(channel, settings)
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(
                queue=settings.rabbitmq_queue,
                on_message_callback=process_message,
            )
            logger.info("worker started queue=%s", settings.rabbitmq_queue)
            channel.start_consuming()
        except (pika.exceptions.AMQPError, OSError):
            logger.exception("rabbitmq connection lost; reconnecting")
            time.sleep(settings.retry_delay_seconds)
        finally:
            if connection is not None and connection.is_open:
                connection.close()


if __name__ == "__main__":
    consume()
