
import json
import logging

from pathlib import Path

logger = logging.getLogger(__name__)


def validate_studies(file_path):

    """Validate clinical trial records from a JSONL file."""

    file_path = Path(file_path)

    total_records = 0
    valid_records = 0
    missing_nct_id = 0
    missing_title = 0
    missing_status = 0
    invalid_json = 0

    nct_ids = set()
    duplicate_ids = set()

    with file_path.open("r", encoding="utf-8") as file:

        for line_number, line in enumerate(file, start=1):

            total_records += 1

            try:
                study = json.loads(line)

            except json.JSONDecodeError:
                invalid_json += 1
                logger.error(
                    "Invalid JSON at line %s",
                    line_number
                )
                continue

            protocol = study.get("protocolSection", {})

            identification = protocol.get(
                "identificationModule", {}
            )

            status = protocol.get("statusModule", {})

            nct_id = identification.get("nctId")
            title = identification.get("briefTitle")
            overall_status = status.get("overallStatus")

            record_is_valid = True

            if not nct_id:
                missing_nct_id += 1
                record_is_valid = False

            else:
                if nct_id in nct_ids:
                    duplicate_ids.add(nct_id)

                nct_ids.add(nct_id)

            if not title:
                missing_title += 1
                record_is_valid = False

            if not overall_status:
                missing_status += 1
                record_is_valid = False

            if record_is_valid:
                valid_records += 1

    report = {
        "total_records": total_records,
        "valid_records": valid_records,
        "missing_nct_id": missing_nct_id,
        "missing_title": missing_title,
        "missing_status": missing_status,
        "invalid_json": invalid_json,
        "duplicate_ids": len(duplicate_ids)
    }

    logger.info("Data quality report: %s", report)

    return report


if __name__ == "__main__":

    logging.basicConfig(level=logging.INFO)

    files = sorted(Path("data/raw").glob("*.jsonl"))

    for file_path in files:
        print(f"\nChecking: {file_path.name}")

        report = validate_studies(file_path)

        for metric, value in report.items():
            print(f"{metric}: {value}")
