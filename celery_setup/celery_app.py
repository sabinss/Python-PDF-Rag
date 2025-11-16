from celery import Celery
import os

REDIS_URL = os.getenv("REDIS_URI", "redis://localhost:6379")

# Debug: Print Redis URL
print("=" * 60)
print("🔍 CELERY CONFIGURATION DEBUG")
print("=" * 60)
print(f"📡 Redis URL: {REDIS_URL}")
print("=" * 60)

celery_app = Celery(
    "pdf_chat_fastapi",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

# Basic configuration
celery_app.conf.update(
    broker_connection_retry_on_startup=True,  # Retry connecting to Redis if it's not ready
    task_serializer="json",                   # Serialize tasks as JSON
    accept_content=["json"],                  # Only accept JSON payloads
    result_serializer="json",                 # Serialize results as JSON
    timezone="UTC",                           # Use UTC everywhere
    enable_utc=True,
    task_ignore_result=False,                 # Store results to check task status
    task_track_started=True,                  # Track when task starts
    task_time_limit=30 * 60,                  # Hard limit (30 min)
    task_soft_time_limit=25 * 60,             # Soft limit (25 min)
    result_expires=3600,                      # Results expire after 1 hour
)

# Auto-discover tasks from the tasks module
celery_app.autodiscover_tasks(['celery_setup.tasks'])

