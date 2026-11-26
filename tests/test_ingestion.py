
import json

from Ingestion.data_quality import validate_studies


def test_valid_studies(tmp_path):

    sample_data = [
        {
            "protocolSection": {
                "identificationModule": {
                    "nctId": "NCT00000001",
                    "briefTitle": "Test Clinical Trial"
                },
                "statusModule": {
                    "overallStatus": "RECRUITING"
                }
            }
        }
    ]

    file_path = tmp_path / "studies.jsonl"

    with file_path.open("w", encoding="utf-8") as file:
        for study in sample_data:
            file.write(json.dumps(study) + "\n")

    report = validate_studies(file_path)

    assert report["total_records"] == 1
    assert report["valid_records"] == 1
    assert report["missing_nct_id"] == 0
    assert report["missing_title"] == 0
    assert report["missing_status"] == 0
    assert report["invalid_json"] == 0


def test_missing_nct_id(tmp_path):

    study = {
        "protocolSection": {
            "identificationModule": {
                "briefTitle": "Missing ID Study"
            },
            "statusModule": {
                "overallStatus": "RECRUITING"
            }
        }
    }

    file_path = tmp_path / "invalid_study.jsonl"
    file_path.write_text(json.dumps(study) + "\n")

    report = validate_studies(file_path)

    assert report["missing_nct_id"] == 1
    assert report["valid_records"] == 0


def test_duplicate_nct_ids(tmp_path):

    study = {
        "protocolSection": {
            "identificationModule": {
                "nctId": "NCT00000001",
                "briefTitle": "Test Study"
            },
            "statusModule": {
                "overallStatus": "RECRUITING"
            }
        }
    }

    file_path = tmp_path / "duplicates.jsonl"

    with file_path.open("w", encoding="utf-8") as file:
        file.write(json.dumps(study) + "\n")
        file.write(json.dumps(study) + "\n")

    report = validate_studies(file_path)

    assert report["duplicate_ids"] == 1
