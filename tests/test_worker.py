from pathlib import Path

import cv2
import numpy as np
import pytest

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
