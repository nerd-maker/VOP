"""
MinIO object storage utility.
Provides bucket initialization and simulation result upload functions.
"""
import json
import io
import logging

from minio import Minio
from minio.error import S3Error
from app.config import settings

logger = logging.getLogger(__name__)

SIMULATION_BUCKET = "simulation-results"
REPORT_BUCKET = "regulatory-reports"  # Used from Phase 5


def get_minio_client() -> Minio:
    """Create a MinIO client from application settings."""
    return Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_ACCESS_KEY,
        secret_key=settings.MINIO_SECRET_KEY,
        secure=False,  # True in production with HTTPS
    )


def init_buckets():
    """Create required MinIO buckets. Safe to call multiple times (idempotent)."""
    client = get_minio_client()
    for bucket in [SIMULATION_BUCKET, REPORT_BUCKET]:
        try:
            if not client.bucket_exists(bucket):
                client.make_bucket(bucket)
                logger.info(f"Created MinIO bucket: {bucket}")
            else:
                logger.info(f"MinIO bucket already exists: {bucket}")
        except S3Error as e:
            logger.error(f"MinIO bucket init failed for {bucket}: {e}")
            raise


def upload_simulation_result(job_id: str, result_data: dict) -> str:
    """Upload simulation result JSON to MinIO. Returns object path."""
    client = get_minio_client()
    data = json.dumps(result_data).encode()
    object_name = f"{job_id}/result.json"
    client.put_object(
        SIMULATION_BUCKET,
        object_name,
        io.BytesIO(data),
        length=len(data),
        content_type="application/json",
    )
    return f"{SIMULATION_BUCKET}/{object_name}"
