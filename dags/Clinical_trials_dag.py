
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator

# The Compose file mounts Ingestion/ at /opt/airflow/ingestion.
sys.path.insert(0, "/opt/airflow")

from ingestion.clinical_trials import run_ingestion
from ingestion.storage import upload_to_s3


def upload_ingested_file(**context):
    """Upload the JSONL file created by the ingestion task to S3."""
    file_path = context["ti"].xcom_pull(task_ids="fetch_clinical_trials")

    if not file_path:
        raise ValueError("Ingestion did not return a data file to upload")

    bucket_name = os.getenv("S3_BUCKET")
    if not bucket_name:
        raise ValueError("S3_BUCKET is not set; add it to the project .env file")

    return upload_to_s3(file_path, bucket_name)


def upload_processed_file(**context):
    """Upload the normalized JSONL file created after ingestion."""
    raw_file_path = context["ti"].xcom_pull(task_ids="fetch_clinical_trials")

    if not raw_file_path:
        raise ValueError("Ingestion did not return a data file to upload")

    bucket_name = os.getenv("S3_BUCKET")
    if not bucket_name:
        raise ValueError("S3_BUCKET is not set; add it to the project .env file")

    raw_path = Path(raw_file_path)
    timestamp = raw_path.stem.replace("clinical_trials_", "")
    processed_path = (
        raw_path.parent.parent
        / "processed"
        / f"clinical_trials_processed_{timestamp}.jsonl"
    )

    return upload_to_s3(
        processed_path,
        bucket_name,
        s3_prefix="processed/clinical_trials",
    )


default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5)
}


with DAG(
    dag_id="clinical_trials_pipeline",

    description="Fetch clinical trial data from ClinicalTrials.gov",

    default_args=default_args,

    start_date=datetime(2025, 1, 1, tzinfo=timezone.utc),

    schedule="@daily",

    catchup=False,

    tags=["healthcare", "data-engineering", "api"]

) as dag:

    ingest_data = PythonOperator(
        task_id="fetch_clinical_trials",
        python_callable=run_ingestion
    )

    upload_data = PythonOperator(
        task_id="upload_to_s3",
        python_callable=upload_ingested_file,
    )

    upload_processed = PythonOperator(
        task_id="upload_processed_to_s3",
        python_callable=upload_processed_file,
    )

    ingest_data >> [upload_data, upload_processed]
