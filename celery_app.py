"""Celery worker entry point; Redis is the broker/result backend."""
import os
try:
    from celery import Celery
except ImportError:
    Celery = None

if Celery:
    broker = os.getenv("CELERY_BROKER_URL", os.getenv("REDIS_URL", "redis://localhost:6379/0"))
    celery_app = Celery("a_jent", broker=broker, backend=os.getenv("CELERY_RESULT_BACKEND", broker))
    celery_app.conf.update(task_serializer="json", accept_content=["json"], result_serializer="json",
                           task_track_started=True, timezone="UTC", enable_utc=True)
    @celery_app.task(name="a_jent.health_check")
    def health_check():
        return {"status": "ok", "service": "a-jent-worker"}
else:
    celery_app = None
