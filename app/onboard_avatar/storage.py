import logging
from typing import Optional

from config import settings

logger = logging.getLogger(__name__)

# Import boto3 lazily; allow the app to start even when boto3 is not installed.
try:
    import boto3  # type: ignore
    from botocore.exceptions import BotoCoreError, ClientError  # type: ignore
    _HAS_BOTO3 = True
except Exception:
    boto3 = None  # type: ignore
    BotoCoreError = Exception  # type: ignore
    ClientError = Exception  # type: ignore
    _HAS_BOTO3 = False
    logger.warning("boto3 not installed; S3 uploads will be disabled until boto3 is installed.")


def _build_s3_client():
    if not _HAS_BOTO3:
        return None

    if not settings.S3_ACCESS_KEY or not settings.S3_SECRET_KEY or not settings.S3_BUCKET_NAME:
        return None

    session = boto3.session.Session()
    client = session.client(
        "s3",
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        region_name=settings.S3_REGION,
        endpoint_url=settings.S3_ENDPOINT,
        use_ssl=settings.S3_USE_SSL,
    )
    return client


def upload_bytes_to_s3(file_bytes: bytes, key: str, content_type: str = "image/png") -> Optional[str]:
    """Uploads bytes to configured S3 bucket and returns a public URL (best-effort).

    If S3 or boto3 is not configured, returns None.
    """
    if not _HAS_BOTO3:
        logger.warning("Attempted S3 upload but boto3 is not installed. key=%s", key)
        return None

    client = _build_s3_client()
    if client is None:
        logger.warning("S3 not configured; skipping upload for key=%s", key)
        return None

    try:
        put_kwargs = {
            "Bucket": settings.S3_BUCKET_NAME,
            "Key": key,
            "Body": file_bytes,
            "ContentType": content_type,
            "ACL": "public-read",
        }

        try:
            client.put_object(**put_kwargs)
        except ClientError as e:
            error_code = getattr(e, "response", {}).get("Error", {}).get("Code")
            if error_code == "AccessControlListNotSupported":
                logger.warning("Bucket does not allow ACLs; retrying without ACL for key=%s", key)
                put_kwargs.pop("ACL", None)
                client.put_object(**put_kwargs)
            else:
                raise

        # Construct a public URL. Prefer custom endpoint when provided.
        if settings.S3_ENDPOINT:
            endpoint = settings.S3_ENDPOINT.rstrip("/")
            return f"{endpoint}/{settings.S3_BUCKET_NAME}/{key}"

        region = settings.S3_REGION
        if region:
            return f"https://{settings.S3_BUCKET_NAME}.s3.{region}.amazonaws.com/{key}"

        # Fallback generic url
        return f"https://{settings.S3_BUCKET_NAME}.s3.amazonaws.com/{key}"

    except (BotoCoreError, ClientError) as e:
        logger.exception("Failed uploading key=%s to S3: %s", key, e)
        return None
