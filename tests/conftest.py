import os
import tempfile
from pathlib import Path

# Testy pracują na tymczasowych katalogach i bazie - ustawiamy je przed importem app.config
_tmp = Path(tempfile.mkdtemp(prefix="person_detection_tests_"))
for name in ("IMAGES_DIR", "UPLOADS_DIR", "OUTPUT_DIR"):
    os.environ[name] = str(_tmp / name.lower())
os.environ["DB_PATH"] = str(_tmp / "tasks.db")
