
import boto3
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def upload_to_s3(file_path, bucket_name, s3_prefix="raw/clinical_trials"):

    """Upload a local file to AWS S3."""

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(file_path)

    s3_client = boto3.client("s3")

    s3_key = f"{s3_prefix.rstrip('/')}/{file_path.name}"

    try:

        s3_client.upload_file(
            str(file_path),
            bucket_name,
            s3_key
        )

        logger.info(
            "Uploaded %s to s3://%s/%s",
            file_path,
            bucket_name,
            s3_key
        )

        return s3_key

    except Exception:
        logger.exception("S3 upload failed")
        raise
