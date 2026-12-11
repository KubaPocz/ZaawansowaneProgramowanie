"""Pobiera gotowy model SSD MobileNet v2 (COCO) z TensorFlow Object Detection API
oraz plik konfiguracyjny .pbtxt przygotowany dla OpenCV DNN.

Uruchomienie: python -m scripts.download_model
"""
import tarfile
import tempfile
from pathlib import Path

import requests

from app.config import MODELS_DIR

MODEL_NAME = "ssd_mobilenet_v2_coco_2018_03_29"
MODEL_URL = f"http://download.tensorflow.org/models/object_detection/{MODEL_NAME}.tar.gz"
CONFIG_URL = f"https://raw.githubusercontent.com/opencv/opencv_extra/4.x/testdata/dnn/{MODEL_NAME}.pbtxt"


def download(url: str, destination: Path) -> None:
    print(f"Pobieram {url}")
    with requests.get(url, stream=True, timeout=60) as response:
        response.raise_for_status()
        with open(destination, "wb") as file:
            for chunk in response.iter_content(chunk_size=1 << 20):
                file.write(chunk)


def main() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    weights_path = MODELS_DIR / "frozen_inference_graph.pb"
    config_path = MODELS_DIR / f"{MODEL_NAME}.pbtxt"

    if not weights_path.exists():
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "model.tar.gz"
            download(MODEL_URL, archive)
            with tarfile.open(archive) as tar:
                member = tar.getmember(f"{MODEL_NAME}/frozen_inference_graph.pb")
                member.name = weights_path.name
                tar.extract(member, MODELS_DIR)

    if not config_path.exists():
        download(CONFIG_URL, config_path)

    print(f"Model gotowy w {MODELS_DIR}")


if __name__ == "__main__":
    main()
