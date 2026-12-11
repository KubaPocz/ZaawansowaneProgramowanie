import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import api, task_store
from app.config import IMAGES_DIR


class FakePublisher:
    def __init__(self):
        self.messages = []

    def publish(self, message: dict) -> None:
        self.messages.append(message)


@pytest.fixture
def publisher(monkeypatch):
    fake = FakePublisher()
    monkeypatch.setattr(api, "publisher", fake)
    return fake


@pytest.fixture
def client():
    return TestClient(api.app)


def jpeg_bytes() -> bytes:
    return cv2.imencode(".jpg", np.zeros((50, 50, 3), dtype=np.uint8))[1].tobytes()


def test_local_enqueues_task(client, publisher):
    (IMAGES_DIR / "test.jpg").write_bytes(jpeg_bytes())

    response = client.get("/detect/local", params={"path": "test.jpg"})

    assert response.status_code == 202
    task_id = response.json()["task_id"]
    assert publisher.messages[-1]["task_id"] == task_id
    assert publisher.messages[-1]["source_type"] == "local"
    assert task_store.get_task(task_id)["status"] == task_store.STATUS_QUEUED


def test_local_missing_file_returns_404(client, publisher):
    assert client.get("/detect/local", params={"path": "nie_ma.jpg"}).status_code == 404
    assert publisher.messages == []


def test_url_enqueues_task(client, publisher):
    response = client.get("/detect/url", params={"url": "https://example.com/zdjecie.jpg"})

    assert response.status_code == 202
    assert publisher.messages[-1]["source"] == "https://example.com/zdjecie.jpg"


def test_url_rejects_invalid_url(client, publisher):
    assert client.get("/detect/url", params={"url": "to-nie-jest-url"}).status_code == 422


def test_upload_enqueues_task(client, publisher):
    response = client.post("/detect/upload", files={"file": ("foto.jpg", jpeg_bytes(), "image/jpeg")})

    assert response.status_code == 202
    message = publisher.messages[-1]
    assert message["source_type"] == "upload"
    assert message["source"].endswith(".jpg")


def test_upload_rejects_non_image(client, publisher):
    response = client.post("/detect/upload", files={"file": ("a.txt", b"tekst", "text/plain")})

    assert response.status_code == 400
    assert publisher.messages == []


def test_unknown_task_returns_404(client):
    assert client.get("/tasks/nie-ma-takiego").status_code == 404
