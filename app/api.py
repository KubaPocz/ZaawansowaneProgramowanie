"""API do liczenia osób na zdjęciach.

Uruchomienie: uvicorn app.api:app --reload
Dokumentacja: http://localhost:8000/docs
"""
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query

from app.config import IMAGES_DIR, ensure_dirs
from app.detector import PersonDetector, load_image

app = FastAPI(title="Liczenie osób na zdjęciu")
ensure_dirs()


@lru_cache
def get_detector() -> PersonDetector:
    return PersonDetector()


def resolve_local_path(path: str) -> Path:
    """Ścieżka względna jest liczona od katalogu images/, bezwzględna jest używana wprost."""
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = IMAGES_DIR / candidate
    if not candidate.is_file():
        raise HTTPException(status_code=404, detail=f"Nie znaleziono pliku: {candidate}")
    return candidate


@app.get("/detect/local")
def detect_local(path: str = Query(..., description="Ścieżka do zdjęcia na dysku (względna do images/ lub bezwzględna)")):
    image_path = resolve_local_path(path)
    try:
        image = load_image(image_path)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    detections = get_detector().detect(image)
    return {"path": str(image_path), "people_count": len(detections)}
