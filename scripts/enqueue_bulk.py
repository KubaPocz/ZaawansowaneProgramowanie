"""Kolejkuje wiele zdjęć do analizy przez API (domyślnie 1000) i pokazuje postęp workerów.

Zdjęcia są brane w pętli z images/ (i z images/urls.txt), a zadania rozkładane
po kolei na trzy endpointy: GET /detect/local, GET /detect/url i POST /detect/upload.

Uruchomienie: python -m scripts.enqueue_bulk --count 1000 --mode mix
"""
import argparse
import itertools
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone

import requests

from app.config import DB_PATH, IMAGES_DIR

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}


def build_jobs(count: int, mode: str) -> list[tuple[str, str]]:
    images = sorted(p for p in IMAGES_DIR.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS)
    urls_file = IMAGES_DIR / "urls.txt"
    urls = urls_file.read_text(encoding="utf-8").split() if urls_file.exists() else []
    if not images:
        raise SystemExit("Brak zdjęć w images/. Uruchom: python -m scripts.download_sample_images")

    kinds = {"mix": ["local", "url", "upload"], "local": ["local"], "url": ["url"], "upload": ["upload"]}[mode]
    if "url" in kinds and not urls:
        raise SystemExit("Brak images/urls.txt. Uruchom: python -m scripts.download_sample_images")

    image_cycle, url_cycle = itertools.cycle(images), itertools.cycle(urls or [""])
    jobs = []
    for kind in itertools.islice(itertools.cycle(kinds), count):
        jobs.append((kind, next(url_cycle) if kind == "url" else str(next(image_cycle))))
    return jobs


def send(api: str, session: requests.Session, kind: str, source: str) -> str:
    if kind == "local":
        response = session.get(f"{api}/detect/local", params={"path": source})
    elif kind == "url":
        response = session.get(f"{api}/detect/url", params={"url": source})
    else:
        with open(source, "rb") as file:
            response = session.post(f"{api}/detect/upload", files={"file": (source, file)})
    response.raise_for_status()
    return response.json()["task_id"]


def batch_progress(started_at: str) -> dict:
    with closing(sqlite3.connect(DB_PATH, timeout=30)) as connection:
        rows = connection.execute(
            "SELECT status, COUNT(*) FROM tasks WHERE created_at >= ? GROUP BY status", (started_at,)
        ).fetchall()
    return dict(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=1000)
    parser.add_argument("--mode", choices=["mix", "local", "url", "upload"], default="mix")
    parser.add_argument("--api", default="http://localhost:8000")
    parser.add_argument("--threads", type=int, default=16, help="ile żądań do API wysyłać równolegle")
    parser.add_argument("--no-wait", action="store_true", help="nie czekaj na zakończenie przetwarzania")
    args = parser.parse_args()

    jobs = build_jobs(args.count, args.mode)
    started_at = datetime.now(timezone.utc).isoformat()
    start = time.perf_counter()
    session = requests.Session()

    with ThreadPoolExecutor(max_workers=args.threads) as pool:
        task_ids = list(pool.map(lambda job: send(args.api, session, *job), jobs))
    print(f"Zakolejkowano {len(task_ids)} zadań w {time.perf_counter() - start:.1f} s")

    if args.no_wait:
        return
    while True:
        progress = batch_progress(started_at)
        finished = progress.get("done", 0) + progress.get("failed", 0)
        print(f"  {time.perf_counter() - start:6.1f} s  {progress}", flush=True)
        if finished >= len(task_ids):
            break
        time.sleep(2)
    print(f"Gotowe: {len(task_ids)} zadań w {time.perf_counter() - start:.1f} s")


if __name__ == "__main__":
    main()
