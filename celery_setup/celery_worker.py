"""
Celery Worker Entry Point

This file allows you to start the Celery worker by running:
    python -m celery_setup.celery_worker
    
Or directly:
    python celery_setup/celery_worker.py

Alternatively, use the celery command:
    celery -A celery_setup.celery_app worker --loglevel=info
"""
import sys
from pathlib import Path

# Add server directory to path to ensure imports work
server_dir = Path(__file__).parent.parent
if str(server_dir) not in sys.path:
    sys.path.insert(0, str(server_dir))

from celery_setup.celery_app import celery_app

if __name__ == "__main__":
    # Start the Celery worker
    # This is equivalent to: celery -A celery_setup.celery_app worker --loglevel=info
    celery_app.worker_main([
        'worker',
        '--loglevel=info',          # Log level: debug, info, warning, error
        '--concurrency=1',          # Number of worker processes/threads
        '--pool=solo',              # Use solo pool (good for development, works on all platforms)
        '--without-gossip',         # Disable gossip protocol (simpler for single worker)
        '--without-mingle',         # Disable mingle (simpler for single worker)
        '--without-heartbeat',      # Disable heartbeat (simpler for single worker)
    ])