from __future__ import annotations

import logging

import pika

from app.config import Settings
from app.schemas import ApplicationEnvelope

logger = logging.getLogger(__name__)


class PublishError(RuntimeError):
    pass


def declare_queues(channel: pika.channel.Channel, settings: Settings) -> None:
    dead_letter_exchange = f"{settings.rabbitmq_queue}.dlx"
    channel.exchange_declare(
        exchange=dead_letter_exchange,
        exchange_type="direct",
        durable=True,
    )
    channel.queue_declare(queue=settings.rabbitmq_dead_letter_queue, durable=True)
    channel.queue_bind(
        queue=settings.rabbitmq_dead_letter_queue,
        exchange=dead_letter_exchange,
        routing_key=settings.rabbitmq_dead_letter_queue,
    )
    channel.queue_declare(
        queue=settings.rabbitmq_queue,
        durable=True,
        arguments={
            "x-dead-letter-exchange": dead_letter_exchange,
            "x-dead-letter-routing-key": settings.rabbitmq_dead_letter_queue,
        },
    )


class RabbitPublisher:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def publish(self, envelope: ApplicationEnvelope) -> None:
        connection: pika.BlockingConnection | None = None
        try:
            connection = pika.BlockingConnection(
                pika.URLParameters(self._settings.rabbitmq_url)
            )
            channel = connection.channel()
            declare_queues(channel, self._settings)
            channel.confirm_delivery()
            channel.basic_publish(
                exchange="",
                routing_key=self._settings.rabbitmq_queue,
                body=envelope.model_dump_json().encode("utf-8"),
                properties=pika.BasicProperties(
                    content_type="application/json",
                    content_encoding="utf-8",
                    delivery_mode=pika.DeliveryMode.Persistent,
                    message_id=str(envelope.application_id),
                ),
                mandatory=True,
            )

        except (pika.exceptions.AMQPError, OSError) as exc:
            logger.exception(
                "rabbitmq publish failed application_id=%s",
                envelope.application_id,
            )
            raise PublishError("message broker is unavailable") from exc
        finally:
            if connection is not None and connection.is_open:
                connection.close()
