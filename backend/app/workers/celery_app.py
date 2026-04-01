"""
Celery application configuration.
Uses Redis as message broker and result backend.
"""
from celery import Celery
from app.config import settings

celery = Celery(
    "virtualpharma",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.workers.simulation_tasks", "app.workers.monte_carlo_tasks"],
)

celery.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    result_expires=86400,  # Results expire after 24 hours
)
