livekit: /usr/local/bin/livekit-server --dev --bind 0.0.0.0 --port 7891
api: .venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port 8011 --reload
worker: .venv/bin/python -m backend.worker.entrypoint dev --url ws://127.0.0.1:7891