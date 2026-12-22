import os, sys
from datetime import datetime, timedelta, timezone
import time
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app.pipeline.orchestrator import PipelineOrchestrator

from app.database.init_db import init_db
from app.config import settings
from app.pipeline.orchestrator import lock
_ = settings.secret_key
init_db()
run_id = PipelineOrchestrator().start("simulated", "mock", datetime.now(timezone.utc)-timedelta(days=30), datetime.now(timezone.utc), settings.demo_seed, "SYSTEM")
with lock:
    print(run_id)
