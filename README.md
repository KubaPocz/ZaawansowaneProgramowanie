# ZaawansowaneProgramowanie

Repozytorium na potrzeby przedmiotu Zaawansowane Programowanie.

## Projekt: liczenie osób na zdjęciu (branch `person_detection`)

API w FastAPI, które liczy osoby na zdjęciach. Zadania trafiają do kolejki RabbitMQ
i są przetwarzane równolegle przez workery (OpenCV DNN, model SSD MobileNet v2 COCO).

### Przygotowanie środowiska

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
docker compose up -d
```

Dashboard RabbitMQ: http://localhost:15672 (login `guest`, hasło `guest`).
