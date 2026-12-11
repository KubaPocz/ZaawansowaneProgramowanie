"""Konsumer kolejki: pobiera zadania, liczy osoby, zapisuje zdjęcie z prostokątami i wynik.

Uruchomienie: python -m app.worker
Kilka workerów naraz = kilka procesów (patrz scripts/start_workers.ps1).
"""
import json
import os
import socket
import time

import cv2
import numpy as np
import pika
import requests

from app import task_store
from app.broker import connection_parameters, declare_queue
from app.config import OUTPUT_DIR, QUEUE_NAME, ensure_dirs
from app.detector import PersonDetector, decode_image, draw_detections, load_image

WORKER_NAME = f"{socket.gethostname()}-{os.getpid()}"
MAX_DOWNLOAD_BYTES = 20 * 1024 * 1024
HTTP_HEADERS = {"User-Agent": "person-detection-worker/1.0"}
DOWNLOAD_TIMEOUT = (5, 10)  # (nawiązanie połączenia, czekanie na kolejne dane) w sekundach
DOWNLOAD_ATTEMPTS = 3
RETRY_STATUS_CODES = {429, 500, 502, 503, 504}  # chwilowe błędy serwera - warto spróbować ponownie


def _download_once(url: str) -> bytes:
    with requests.get(url, headers=HTTP_HEADERS, timeout=DOWNLOAD_TIMEOUT, stream=True) as response:
        response.raise_for_status()
        data = bytearray()
        for chunk in response.iter_content(chunk_size=64 * 1024):
            data.extend(chunk)
            if len(data) > MAX_DOWNLOAD_BYTES:
                raise ValueError("Zdjęcie jest za duże (limit 20 MB)")
    return bytes(data)


def _is_temporary(error: requests.RequestException) -> bool:
    """Zerwane połączenie lub timeout można ponowić; np. 404 nie zniknie przy kolejnej próbie."""
    if isinstance(error, requests.HTTPError):
        return error.response is not None and error.response.status_code in RETRY_STATUS_CODES
    return True


def download_image(url: str) -> np.ndarray:
    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        try:
            return decode_image(_download_once(url))
        except requests.RequestException as error:
            if attempt == DOWNLOAD_ATTEMPTS or not _is_temporary(error):
                raise
            print(f"[{WORKER_NAME}] Pobieranie {url} nieudane ({type(error).__name__}), "
                  f"próba {attempt + 1}/{DOWNLOAD_ATTEMPTS}", flush=True)
            time.sleep(attempt)  # 1 s, potem 2 s


def load_source(source_type: str, source: str) -> np.ndarray:
    if source_type in ("local", "upload"):
        return load_image(source)
    if source_type == "url":
        return download_image(source)
    raise ValueError(f"Nieznany typ źródła: {source_type}")


def process_task(detector: PersonDetector, message: dict) -> None:
    task_id = message["task_id"]
    task_store.mark_processing(task_id, WORKER_NAME)
    try:
        image = load_source(message["source_type"], message["source"])
        detections = detector.detect(image)
        output_path = OUTPUT_DIR / f"{task_id}.jpg"
        cv2.imwrite(str(output_path), draw_detections(image, detections))
        task_store.mark_done(task_id, len(detections), str(output_path))
        print(f"[{WORKER_NAME}] {task_id}: {len(detections)} os.", flush=True)
    except Exception as error:
        task_store.mark_failed(task_id, str(error))
        print(f"[{WORKER_NAME}] {task_id}: BŁĄD {error}", flush=True)


def consume(detector: PersonDetector, on_connected) -> None:
    """Jedno połączenie z RabbitMQ: pobiera i przetwarza zadania, dopóki połączenie działa."""
    connection = pika.BlockingConnection(connection_parameters())
    try:
        channel = connection.channel()
        declare_queue(channel)
        # worker bierze tylko jedną wiadomość naraz - dzięki temu praca rozkłada się równo
        channel.basic_qos(prefetch_count=1)

        def on_message(ch, method, properties, body):
            process_task(detector, json.loads(body))
            ch.basic_ack(delivery_tag=method.delivery_tag)

        channel.basic_consume(queue=QUEUE_NAME, on_message_callback=on_message)
        on_connected()
        print(f"[{WORKER_NAME}] Czekam na zadania z kolejki '{QUEUE_NAME}'...", flush=True)
        channel.start_consuming()
    finally:
        if connection.is_open:
            connection.close()


def main() -> None:
    ensure_dirs()
    task_store.init_db()
    detector = PersonDetector()

    retry_delay = 1

    def reset_delay():
        nonlocal retry_delay
        retry_delay = 1

    while True:
        try:
            consume(detector, reset_delay)
        except KeyboardInterrupt:
            print(f"[{WORKER_NAME}] Zatrzymano", flush=True)
            return
        except pika.exceptions.AMQPError as error:
            # RabbitMQ nie działa albo zerwał połączenie - czekamy i próbujemy ponownie.
            # Niepotwierdzone zadanie wraca do kolejki, więc nic nie ginie.
            print(f"[{WORKER_NAME}] Brak połączenia z RabbitMQ ({type(error).__name__}), "
                  f"ponawiam za {retry_delay} s", flush=True)
            time.sleep(retry_delay)
            retry_delay = min(retry_delay * 2, 30)


if __name__ == "__main__":
    main()
