"""Jak powstał models/yolov8n.onnx (plik jest już w repozytorium, tego skryptu nie trzeba uruchamiać).

Eksport wymaga pakietu ultralytics (z PyTorchem), więc najlepiej robić go w osobnym środowisku:
    python -m venv .venv-export
    .\\.venv-export\\Scripts\\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
    .\\.venv-export\\Scripts\\python.exe -m pip install ultralytics onnx onnxslim
    .\\.venv-export\\Scripts\\python.exe scripts\\export_yolo_model.py
"""
import shutil
from pathlib import Path

from ultralytics import YOLO

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"


def main() -> None:
    onnx_path = YOLO("yolov8n.pt").export(format="onnx", imgsz=640, opset=12)
    MODELS_DIR.mkdir(exist_ok=True)
    shutil.move(onnx_path, MODELS_DIR / "yolov8n.onnx")
    print(f"Zapisano {MODELS_DIR / 'yolov8n.onnx'}")


if __name__ == "__main__":
    main()
