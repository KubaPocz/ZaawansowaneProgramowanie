# ZaawansowaneProgramowanie

Repozytorium na potrzeby przedmiotu Zaawansowane Programowanie.

## Projekt: liczenie osób na zdjęciu (branch `person_detection`)

API w FastAPI, które liczy osoby na zdjęciach. Każdy endpoint tylko zapisuje zadanie
i wrzuca je do kolejki RabbitMQ, a zdjęcia równolegle analizują workery (konsumery).
Detekcja: OpenCV DNN z gotowym modelem YOLOv8n (COCO) w formacie ONNX, plik `models/yolov8n.onnx`
jest w repozytorium. Do uruchomienia nie trzeba PyTorcha, wystarczy OpenCV.

Najpierw był używany SSD MobileNet v2 z TensorFlow Object Detection API, ale na zdjęciu tłumu
(28 osób) wykrywał 23, w tym jeden fałszywy prostokąt na całe zdjęcie. YOLOv8n wykrywa wszystkie 28
i jest przy tym szybszy (ok. 40 ms na zdjęcie zamiast ok. 65 ms).
Jak powstał plik ONNX: `scripts/export_yolo_model.py`.
Każde przetworzone zdjęcie jest zapisywane w `output/<task_id>.jpg` z prostokątami wokół wykrytych osób.

```
klient ──> API (FastAPI) ──> RabbitMQ: kolejka detection_jobs ──> worker 1..N ──> output/*.jpg
              │                                                      │
              └────────────── SQLite (tasks.db): status i wynik ─────┘
```

### Endpointy

| Metoda | Ścieżka | Opis |
|---|---|---|
| GET | `/detect/local?path=...` | zdjęcie z dysku (ścieżka względna do `images/` lub bezwzględna) |
| GET | `/detect/url?url=...` | zdjęcie z Internetu, pobiera je worker |
| POST | `/detect/upload` | przesłanie zdjęcia (`multipart/form-data`, pole `file`) |
| GET | `/tasks/{task_id}` | status zadania (`queued`, `processing`, `done`, `failed`) i liczba osób |

Endpointy `/detect/*` od razu zwracają `202` z ID zadania:

```json
{"task_id": "1c54b4ba-4a9f-4b8c-8264-826b28081d73", "status": "queued"}
```

Interaktywna dokumentacja: http://localhost:8000/docs

### Instalacja (jednorazowo)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m scripts.download_sample_images  # ok. 50 zdjęć z ludźmi (COCO) do images/
```

### Uruchomienie

Skrypty z `scripts\*.ps1` same korzystają z `.venv`, więc nie trzeba go aktywować.

```powershell
docker compose up -d                      # RabbitMQ + dashboard
.\scripts\start_api.ps1                   # API (osobny terminal, Ctrl+C zatrzymuje)
.\scripts\start_workers.ps1 -Count 8      # 8 workerów w tle, logi w logs\
```

- Zatrzymanie workerów: `.\scripts\stop_workers.ps1`, a RabbitMQ: `docker compose down`.
- Workery uruchomione przy wyłączonym RabbitMQ nie padają, tylko czekają i ponawiają połączenie.
- Logi workera: `Get-Content logs\worker_1.log -Encoding utf8`.
- Czysty start (np. przed prezentacją): zatrzymaj API (Ctrl+C) i uruchom `.\scripts\reset_data.ps1`.
  Skrypt zatrzymuje workery i czyści `tasks.db`, `output\` oraz `uploads\`.

Pozostałe komendy `python ...` z tego README wymagają aktywnego środowiska (`.\.venv\Scripts\Activate.ps1`).
Jeśli PowerShell blokuje aktywację, wystarczy raz uruchomić `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### Prezentacja: 1000 zdjęć i równoległe workery

1. Uruchom RabbitMQ i API (jak wyżej), ale **jeszcze bez workerów**.
2. Otwórz dashboard RabbitMQ: http://localhost:15672 (login `guest`, hasło `guest`),
   zakładka **Queues and Streams** i kolejka `detection_jobs`.
3. Zakolejkuj 1000 zdjęć, rozłożonych po równo na trzy endpointy:
   ```powershell
   python -m scripts.enqueue_bulk --count 1000 --no-wait
   ```
   Na wykresie widać skok publikowania, a licznik `Ready` rośnie do 1000.
4. Uruchom kilka lub kilkanaście workerów:
   ```powershell
   .\scripts\start_workers.ps1 -Count 10
   ```
   Wykres **Message rates** pokazuje konsumowanie (`deliver` / `ack`), kolejka maleje do zera,
   a zakładka **Consumers** pokazuje 10 podłączonych konsumerów.
5. Wynik dowolnego zadania: `GET /tasks/{task_id}` (w miejsce `{task_id}` wklej ID zwrócone
   przez `/detect/...`, a nie adres zdjęcia), a zdjęcia z prostokątami są w `output/`.

Można też zrobić wszystko jednym poleceniem, gdy workery już działają (skrypt pokazuje postęp):
`python -m scripts.enqueue_bulk --count 1000`. Na 8 workerach 1000 zdjęć przetwarza się w ok. 45 s.

### Testy

```powershell
python -m pytest
python -m pycodestyle app scripts tests
```
