"""Komunikacja z RabbitMQ (pika)."""
import json
import threading

import pika

from app.config import QUEUE_NAME, RABBITMQ_HOST, RABBITMQ_PASSWORD, RABBITMQ_PORT, RABBITMQ_USER


def connection_parameters() -> pika.ConnectionParameters:
    return pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASSWORD),
        heartbeat=600,
    )


def declare_queue(channel) -> None:
    channel.queue_declare(queue=QUEUE_NAME, durable=True)


class Publisher:
    """Wysyła zadania do kolejki. Połączenia pika nie są bezpieczne wątkowo,
    a FastAPI obsługuje zwykłe endpointy w puli wątków, więc każdy wątek ma własne połączenie."""

    def __init__(self):
        self._local = threading.local()

    def _channel(self):
        channel = getattr(self._local, "channel", None)
        if channel is None or channel.is_closed:
            connection = pika.BlockingConnection(connection_parameters())
            channel = connection.channel()
            declare_queue(channel)
            self._local.connection = connection
            self._local.channel = channel
        return channel

    def publish(self, message: dict) -> None:
        body = json.dumps(message)
        properties = pika.BasicProperties(delivery_mode=pika.DeliveryMode.Persistent, content_type="application/json")
        try:
            self._channel().basic_publish(exchange="", routing_key=QUEUE_NAME, body=body, properties=properties)
        except pika.exceptions.AMQPError:
            # połączenie mogło zostać zerwane - jedna ponowna próba na świeżym połączeniu
            self._local.channel = None
            self._channel().basic_publish(exchange="", routing_key=QUEUE_NAME, body=body, properties=properties)
