"""Pobiera przykładowe zdjęcia z ludźmi ze zbioru COCO val2017 do katalogu images/.

Zostawia tylko zdjęcia, na których model wykrył co najmniej jedną osobę, a ich adresy
zapisuje w images/urls.txt (używane przez endpoint /detect/url podczas demo).

Uruchomienie: python -m scripts.download_sample_images [--limit 60]
"""
import argparse

import requests

from app.config import IMAGES_DIR
from app.detector import PersonDetector, decode_image

COCO_URL = "http://images.cocodataset.org/val2017/{:012d}.jpg"
CANDIDATE_IDS = [
    139, 285, 632, 724, 776, 785, 802, 872, 885, 1000, 1268, 1296, 1353, 1425, 1490, 1503,
    1532, 1584, 1761, 1818, 1993, 2006, 2149, 2153, 2157, 2261, 2299, 2431, 2473, 2532,
    2587, 2592, 2685, 2923, 3156, 3255, 3501, 3553, 3661, 3845, 3934, 4134, 4395, 4495,
    4765, 4795, 5001, 5037, 5060, 5193, 5477, 5503, 5529, 5586, 5600, 5992, 6012, 6040,
    6213, 6460, 6471, 6614, 6723, 6763, 6771, 6818, 6894, 6954, 7088, 7108, 7278, 7281,
    7386, 7511, 7574, 7784, 7795, 7816, 7818, 7888, 7977, 7991, 8021, 8211, 8277, 8532,
    8629, 8690, 8762, 8844, 8899, 9378, 9400, 9448, 9483, 9590, 9769, 9772, 9891, 9914,
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=60, help="ile zdjęć z ludźmi pobrać")
    args = parser.parse_args()

    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    detector = PersonDetector()
    urls = []

    for image_id in CANDIDATE_IDS:
        if len(urls) >= args.limit:
            break
        url = COCO_URL.format(image_id)
        try:
            response = requests.get(url, timeout=20)
            response.raise_for_status()
            people = len(detector.detect(decode_image(response.content)))
        except (requests.RequestException, ValueError) as error:
            print(f"pomijam {url}: {error}")
            continue
        if people == 0:
            continue
        (IMAGES_DIR / f"coco_{image_id:012d}.jpg").write_bytes(response.content)
        urls.append(url)
        print(f"[{len(urls)}] {url}: {people} os.")

    (IMAGES_DIR / "urls.txt").write_text("\n".join(urls) + "\n", encoding="utf-8")
    print(f"Zapisano {len(urls)} zdjęć w {IMAGES_DIR}")


if __name__ == "__main__":
    main()
