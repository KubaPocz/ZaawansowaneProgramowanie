from pathlib import Path

import cv2
import numpy as np
import pytest
import requests

from app import task_store, worker
from app.config import IMAGES_DIR, ensure_dirs
from app.detector import Detection, PersonDetector, decode_image, draw_detections


class FakeDetector:
    def detect(self, image):
        return [Detection(1, 1, 10, 10, 0.9), Detection(20, 20, 40, 40, 0.8)]


@pytest.fixture(autouse=True)
def setup_store():
    ensure_dirs()
    task_store.init_db()


def write_image(name: str) -> Path:
    path = IMAGES_DIR / name
    cv2.imwrite(str(path), np.zeros((60, 60, 3), dtype=np.uint8))
    return path


def test_process_task_saves_result_and_image():
    path = write_image("worker.jpg")
    task_id = task_store.create_task("local", str(path))

    worker.process_task(FakeDetector(), {"task_id": task_id, "source_type": "local", "source": str(path)})

    task = task_store.get_task(task_id)
    assert task["status"] == task_store.STATUS_DONE
    assert task["people_count"] == 2
    assert Path(task["output_path"]).is_file()


def test_process_task_marks_failure():
    task_id = task_store.create_task("local", "brak.jpg")

    worker.process_task(FakeDetector(), {"task_id": task_id, "source_type": "local", "source": "brak.jpg"})

    task = task_store.get_task(task_id)
    assert task["status"] == task_store.STATUS_FAILED
    assert task["error"]


def test_decode_image_rejects_garbage():
    with pytest.raises(ValueError):
        decode_image(b"to nie jest obraz")


def test_draw_detections_keeps_original():
    image = np.zeros((60, 60, 3), dtype=np.uint8)
    result = draw_detections(image, FakeDetector().detect(image))
    assert result.shape == image.shape
    assert image.sum() == 0 and result.sum() > 0


def test_real_detector_finds_nobody_on_empty_image():
    assert PersonDetector().detect(np.zeros((300, 300, 3), dtype=np.uint8)) == []


def test_real_detector_finds_person():
    # prosta sylwetka nie wystarczy, więc test korzysta z prawdziwego zdjęcia, jeśli jest pobrane
    sample = Path(__file__).resolve().parent.parent / "images" / "basketball1.png"
    if not sample.exists():
        pytest.skip("brak przykładowego zdjęcia images/basketball1.png")
    assert len(PersonDetector().detect(cv2.imread(str(sample)))) == 2


def jpeg_bytes() -> bytes:
    return cv2.imencode(".jpg", np.zeros((20, 20, 3), dtype=np.uint8))[1].tobytes()


def fake_downloads(monkeypatch, results):
    """Podmienia pobieranie: kolejne wywołania zwracają/rzucają elementy z listy results."""
    calls = []

    def download_once(url):
        calls.append(url)
        result = results[len(calls) - 1]
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(worker, "_download_once", download_once)
    monkeypatch.setattr(worker.time, "sleep", lambda seconds: None)
    return calls


def http_error(status: int) -> requests.HTTPError:
    response = requests.Response()
    response.status_code = status
    return requests.HTTPError(response=response)


def test_download_retries_temporary_errors(monkeypatch):
    calls = fake_downloads(monkeypatch, [requests.ConnectionError(), requests.ReadTimeout(), jpeg_bytes()])

    image = worker.download_image("http://example.com/a.jpg")

    assert image.shape == (20, 20, 3)
    assert len(calls) == 3


def test_download_gives_up_after_max_attempts(monkeypatch):
    calls = fake_downloads(monkeypatch, [requests.ReadTimeout()] * worker.DOWNLOAD_ATTEMPTS)

    with pytest.raises(requests.ReadTimeout):
        worker.download_image("http://example.com/a.jpg")
    assert len(calls) == worker.DOWNLOAD_ATTEMPTS


def test_download_does_not_retry_404(monkeypatch):
    calls = fake_downloads(monkeypatch, [http_error(404)])

    with pytest.raises(requests.HTTPError):
        worker.download_image("http://example.com/nie-ma.jpg")
    assert len(calls) == 1


def test_download_retries_503(monkeypatch):
    calls = fake_downloads(monkeypatch, [http_error(503), jpeg_bytes()])

    worker.download_image("http://example.com/a.jpg")
    assert len(calls) == 2
