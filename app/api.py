"""API do liczenia osób na zdjęciach.

Endpointy tylko zapisują zadanie i wrzucają je do kolejki RabbitMQ,
właściwą detekcję wykonują workery (app/worker.py).

Uruchomienie: uvicorn app.api:app
Dokumentacja: http://localhost:8000/docs
"""
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from pydantic import HttpUrl

from app import task_store
from app.broker import Publisher
from app.config import IMAGES_DIR, UPLOADS_DIR, ensure_dirs
from app.detector import decode_image

MAX_UPLOAD_BYTES = 20 * 1024 * 1024

app = FastAPI(title="Liczenie osób na zdjęciu")
ensure_dirs()
task_store.init_db()
publisher = Publisher()


def enqueue(source_type: str, source: str) -> dict:
    task_id = task_store.create_task(source_type, source)
    publisher.publish({"task_id": task_id, "source_type": source_type, "source": source})
    return {"task_id": task_id, "status": task_store.STATUS_QUEUED}


def resolve_local_path(path: str) -> Path:
    """Ścieżka względna jest liczona od katalogu images/, bezwzględna jest używana wprost."""
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = IMAGES_DIR / candidate
    if not candidate.is_file():
        raise HTTPException(status_code=404, detail=f"Nie znaleziono pliku: {candidate}")
    return candidate.resolve()


@app.get("/detect/local", status_code=202)
def detect_local(path: str = Query(..., description="Ścieżka do zdjęcia na dysku (względna do images/ lub bezwzględna)")):
    return enqueue("local", str(resolve_local_path(path)))


@app.get("/detect/url", status_code=202)
def detect_url(url: HttpUrl = Query(..., description="Adres URL zdjęcia w Internecie (http/https)")):
    return enqueue("url", str(url))


@app.post("/detect/upload", status_code=202)
def detect_upload(file: UploadFile = File(..., description="Zdjęcie do analizy (jpg, png, ...)")):
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Plik jest za duży (limit 20 MB)")
    try:
        decode_image(data)  # od razu odrzucamy pliki, które nie są zdjęciami
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    suffix = Path(file.filename or "").suffix.lower() or ".jpg"
    upload_path = UPLOADS_DIR / f"{uuid.uuid4()}{suffix}"
    upload_path.write_bytes(data)
    return enqueue("upload", str(upload_path))


@app.get("/tasks/{task_id}")
def get_task(task_id: str):
    task = task_store.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Nie ma takiego zadania")
    return task
