
import json

from Ingestion.data_quality import validate_studies
from Ingestion.clinical_trials import normalize_study, normalize_studies


def test_normalize_study():
    study = {
        "hasResults": True,
        "protocolSection": {
            "identificationModule": {
                "nctId": "NCT00000001",
                "briefTitle": "Test Clinical Trial",
                "officialTitle": "Official Test Title",
            },
            "statusModule": {
                "overallStatus": "COMPLETED",
            },
            "designModule": {
                "studyType": "INTERVENTIONAL",
                "phases": ["PHASE3"],
            },
            "conditionsModule": {
                "conditions": ["Breast Cancer"],
            },
            "descriptionModule": {
                "briefSummary": "A trial summary.",
            },
            "armsInterventionsModule": {
                "interventions": [
                    {
                        "name": "Drug A",
                        "type": "DRUG",
                        "description": "Experimental drug",
                    }
                ]
            },
            "outcomesModule": {
                "primaryOutcomes": [
                    {"measure": "Overall survival"}
                ]
            },
        },
        "resultsSection": {
            "adverseEventsModule": {
                "frequencyThreshold": "5",
            }
        },
    }

    normalized = normalize_study(study)

    assert normalized["nct_id"] == "NCT00000001"
    assert normalized["brief_title"] == "Test Clinical Trial"
    assert normalized["phases"] == ["PHASE3"]
    assert normalized["conditions"] == ["Breast Cancer"]
    assert normalized["interventions"][0]["name"] == "Drug A"
    assert normalized["primary_outcomes"][0]["measure"] == "Overall survival"
    assert normalized["adverse_events"]["frequencyThreshold"] == "5"
    assert normalized["has_results"] is True
    assert normalized["source_url"] == (
        "https://clinicaltrials.gov/study/NCT00000001"
    )


def test_normalize_studies_removes_duplicate_nct_ids():
    study = {
        "protocolSection": {
            "identificationModule": {
                "nctId": "NCT00000001",
                "briefTitle": "First title",
            }
        }
    }
    duplicate = {
        "protocolSection": {
            "identificationModule": {
                "nctId": "NCT00000001",
                "briefTitle": "Updated title",
            }
        }
    }

    normalized = normalize_studies([study, duplicate])

    assert len(normalized) == 1
    assert normalized[0]["brief_title"] == "Updated title"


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
