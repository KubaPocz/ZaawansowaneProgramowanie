"""Wykrywanie osób na zdjęciu przy użyciu OpenCV DNN i modelu YOLOv8n (COCO, format ONNX)."""
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from app.config import CONFIDENCE_THRESHOLD, MODEL_PATH, NMS_THRESHOLD

PERSON_CLASS_ID = 0  # w YOLO (COCO, 80 klas) klasa 0 to "person"
INPUT_SIZE = 640
PADDING_COLOR = (114, 114, 114)


@dataclass
class Detection:
    x1: int
    y1: int
    x2: int
    y2: int
    confidence: float


class PersonDetector:
    def __init__(self, model_path: Path = MODEL_PATH,
                 threshold: float = CONFIDENCE_THRESHOLD, nms_threshold: float = NMS_THRESHOLD):
        if not model_path.exists():
            raise FileNotFoundError(f"Brak modelu: {model_path}")
        self.net = cv2.dnn.readNetFromONNX(str(model_path))
        self.threshold = threshold
        self.nms_threshold = nms_threshold

    @staticmethod
    def _letterbox(image: np.ndarray) -> tuple[np.ndarray, float, int, int]:
        """Skaluje zdjęcie do 640x640 z zachowaniem proporcji (puste miejsce wypełnia szarym)."""
        height, width = image.shape[:2]
        scale = min(INPUT_SIZE / width, INPUT_SIZE / height)
        new_width, new_height = round(width * scale), round(height * scale)
        left, top = (INPUT_SIZE - new_width) // 2, (INPUT_SIZE - new_height) // 2
        canvas = np.full((INPUT_SIZE, INPUT_SIZE, 3), PADDING_COLOR, dtype=np.uint8)
        canvas[top:top + new_height, left:left + new_width] = cv2.resize(image, (new_width, new_height))
        return canvas, scale, left, top

    def detect(self, image: np.ndarray) -> list[Detection]:
        height, width = image.shape[:2]
        canvas, scale, left, top = self._letterbox(image)
        blob = cv2.dnn.blobFromImage(canvas, 1 / 255.0, (INPUT_SIZE, INPUT_SIZE), swapRB=True, crop=False)
        self.net.setInput(blob)
        # wyjście (1, 84, 8400): dla każdej z 8400 propozycji środek, rozmiar i 80 wyników klas
        output = self.net.forward()[0].T

        scores = output[:, 4 + PERSON_CLASS_ID]
        candidates = scores >= self.threshold
        scores = scores[candidates]
        boxes = []
        for cx, cy, box_width, box_height in output[candidates, :4]:
            boxes.append([
                (cx - box_width / 2 - left) / scale,
                (cy - box_height / 2 - top) / scale,
                box_width / scale,
                box_height / scale,
            ])

        # Non-Maximum Suppression usuwa powtórzone prostokąty tej samej osoby
        keep = cv2.dnn.NMSBoxes(boxes, scores.tolist(), self.threshold, self.nms_threshold)
        detections = []
        for index in np.array(keep, dtype=int).flatten():
            x, y, box_width, box_height = boxes[index]
            detections.append(Detection(
                x1=max(0, int(x)),
                y1=max(0, int(y)),
                x2=min(width - 1, int(x + box_width)),
                y2=min(height - 1, int(y + box_height)),
                confidence=float(scores[index]),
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
