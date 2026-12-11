"""Wykrywanie osób na zdjęciu przy użyciu OpenCV DNN i modelu SSD MobileNet v2 (COCO)."""
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from app.config import CONFIDENCE_THRESHOLD, MODELS_DIR

PERSON_CLASS_ID = 1  # w zbiorze COCO klasa 1 to "person"
INPUT_SIZE = (300, 300)


@dataclass
class Detection:
    x1: int
    y1: int
    x2: int
    y2: int
    confidence: float


class PersonDetector:
    def __init__(self, models_dir: Path = MODELS_DIR, threshold: float = CONFIDENCE_THRESHOLD):
        weights = models_dir / "frozen_inference_graph.pb"
        config = models_dir / "ssd_mobilenet_v2_coco_2018_03_29.pbtxt"
        if not weights.exists() or not config.exists():
            raise FileNotFoundError(
                f"Brak modelu w {models_dir}. Uruchom: python -m scripts.download_model"
            )
        self.net = cv2.dnn.readNetFromTensorflow(str(weights), str(config))
        self.threshold = threshold

    def detect(self, image: np.ndarray) -> list[Detection]:
        height, width = image.shape[:2]
        blob = cv2.dnn.blobFromImage(image, size=INPUT_SIZE, swapRB=True, crop=False)
        self.net.setInput(blob)
        output = self.net.forward()  # kształt (1, 1, N, 7)

        detections = []
        for _, class_id, confidence, x1, y1, x2, y2 in output[0, 0]:
            if int(class_id) != PERSON_CLASS_ID or confidence < self.threshold:
                continue
            detections.append(Detection(
                x1=max(0, int(x1 * width)),
                y1=max(0, int(y1 * height)),
                x2=min(width - 1, int(x2 * width)),
                y2=min(height - 1, int(y2 * height)),
                confidence=float(confidence),
            ))
        return detections


def draw_detections(image: np.ndarray, detections: list[Detection]) -> np.ndarray:
    """Zwraca kopię zdjęcia z prostokątami wokół wykrytych osób."""
    result = image.copy()
    for d in detections:
        cv2.rectangle(result, (d.x1, d.y1), (d.x2, d.y2), (0, 255, 0), 2)
        cv2.putText(result, f"{d.confidence:.0%}", (d.x1, max(15, d.y1 - 5)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    cv2.putText(result, f"Osoby: {len(detections)}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
    return result


def load_image(path: Path) -> np.ndarray:
    image = cv2.imread(str(path))
    if image is None:
        raise ValueError(f"Nie można wczytać zdjęcia: {path}")
    return image


def decode_image(data: bytes) -> np.ndarray:
    image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Przesłane dane nie są poprawnym zdjęciem")
    return image
