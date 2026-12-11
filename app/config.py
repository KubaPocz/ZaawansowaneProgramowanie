"""Wspólna konfiguracja projektu. Każdą wartość można nadpisać zmienną środowiskową."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Katalogi z danymi
MODELS_DIR = Path(os.getenv("MODELS_DIR", BASE_DIR / "models"))
IMAGES_DIR = Path(os.getenv("IMAGES_DIR", BASE_DIR / "images"))
UPLOADS_DIR = Path(os.getenv("UPLOADS_DIR", BASE_DIR / "uploads"))
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", BASE_DIR / "output"))
DB_PATH = Path(os.getenv("DB_PATH", BASE_DIR / "tasks.db"))

# Detekcja
MODEL_PATH = Path(os.getenv("MODEL_PATH", MODELS_DIR / "yolov8n.onnx"))
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.35"))
NMS_THRESHOLD = float(os.getenv("NMS_THRESHOLD", "0.45"))

# RabbitMQ
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "localhost")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "guest")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD", "guest")
QUEUE_NAME = os.getenv("QUEUE_NAME", "detection_jobs")


def ensure_dirs() -> None:
    for directory in (MODELS_DIR, IMAGES_DIR, UPLOADS_DIR, OUTPUT_DIR):
        directory.mkdir(parents=True, exist_ok=True)
