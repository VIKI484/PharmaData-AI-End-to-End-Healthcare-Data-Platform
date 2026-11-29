
import requests
import json
import logging

from datetime import datetime, timezone
from pathlib import Path
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

BASE_URL = "https://clinicaltrials.gov/api/v2/studies"


def create_session():
    """Create HTTP session with automatic retries."""

    session = requests.Session()

    retry_strategy = Retry(
        total=3,
        backoff_factor=2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )

    adapter = HTTPAdapter(max_retries=retry_strategy)

    session.mount("https://", adapter)

    return session


def fetch_clinical_trials(condition="cancer", page_size=100,
                          max_pages=5):
    """
    Fetch clinical trial records from ClinicalTrials.gov.

    Supports pagination through nextPageToken.
    """

    session = create_session()

    params = {
        "query.cond": condition,
        "pageSize": page_size
    }

    studies = []
    page_number = 0

    logger.info("Starting clinical trials ingestion")

    try:
        while page_number < max_pages:

            response = session.get(
                BASE_URL,
                params=params,
                timeout=30
            )

            response.raise_for_status()

            data = response.json()

            page_studies = data.get("studies", [])

            studies.extend(page_studies)

            page_number += 1

            logger.info(
                "Fetched page %s with %s studies",
                page_number,
                len(page_studies)
            )

            next_token = data.get("nextPageToken")

            if not next_token:
                break

            params["pageToken"] = next_token

        logger.info(
            "Successfully fetched %s studies",
            len(studies)
        )

        return studies

    except requests.exceptions.RequestException:
        logger.exception("API request failed")
        raise

    except ValueError:
        logger.exception("Could not parse API response")
        raise

    finally:
        session.close()


def save_raw_data(studies, output_dir="data/raw"):

    """Save original API response records as JSONL."""

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S"
    )

    file_path = directory / f"clinical_trials_{timestamp}.jsonl"

    with file_path.open("w", encoding="utf-8") as file:

        for study in studies:
            file.write(
                json.dumps(study, ensure_ascii=False) + "\n"
            )

    logger.info("Data saved to %s", file_path)

    return file_path


def normalize_study(study):
    """Normalize one ClinicalTrials.gov study for search and downstream use."""

    protocol = study.get("protocolSection") or {}
    identification = protocol.get("identificationModule") or {}
    status = protocol.get("statusModule") or {}
    design = protocol.get("designModule") or {}
    conditions = protocol.get("conditionsModule") or {}
    description = protocol.get("descriptionModule") or {}
    arms = protocol.get("armsInterventionsModule") or {}
    outcomes = protocol.get("outcomesModule") or {}
    eligibility = protocol.get("eligibilityModule") or {}
    contacts_locations = protocol.get("contactsLocationsModule") or {}
    results = study.get("resultsSection") or {}

    nct_id = identification.get("nctId")
    interventions = arms.get("interventions") or []

    return {
        "nct_id": nct_id,
        "brief_title": identification.get("briefTitle"),
        "official_title": identification.get("officialTitle"),
        "status": status.get("overallStatus"),
        "start_date": status.get("startDateStruct"),
        "completion_date": status.get("completionDateStruct"),
        "study_type": design.get("studyType"),
        "phases": design.get("phases") or [],
        "conditions": conditions.get("conditions") or [],
        "summary": description.get("briefSummary"),
        "detailed_description": description.get("detailedDescription"),
        "interventions": [
            {
                "name": intervention.get("name"),
                "type": intervention.get("type"),
                "description": intervention.get("description"),
            }
            if isinstance(intervention, dict)
            else {"name": str(intervention), "type": None, "description": None}
            for intervention in interventions
        ],
        "primary_outcomes": outcomes.get("primaryOutcomes") or [],
        "secondary_outcomes": outcomes.get("secondaryOutcomes") or [],
        "minimum_age": eligibility.get("minimumAge"),
        "maximum_age": eligibility.get("maximumAge"),
        "sex": eligibility.get("sex"),
        "healthy_volunteers": eligibility.get("healthyVolunteers"),
        "locations": contacts_locations.get("locations") or [],
        "has_results": bool(study.get("hasResults", False)),
        "results": results,
        "adverse_events": (
            results.get("adverseEventsModule")
            if isinstance(results, dict)
            else None
        ),
        "source_url": (
            f"https://clinicaltrials.gov/study/{nct_id}"
            if nct_id
            else None
        ),
    }


def normalize_studies(studies):
    """Normalize studies and remove duplicate NCT identifiers."""

    normalized_by_id = {}

    for study in studies:
        normalized = normalize_study(study)
        nct_id = normalized["nct_id"]

        if nct_id:
            normalized_by_id[nct_id] = normalized

    return list(normalized_by_id.values())


def save_processed_data(studies, raw_file_path=None,
                        output_dir="data/processed"):
    """Save normalized studies as JSONL for search and downstream databases."""

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    if raw_file_path:
        timestamp = Path(raw_file_path).stem.replace(
            "clinical_trials_", ""
        )
        file_name = f"clinical_trials_processed_{timestamp}.jsonl"
    else:
        timestamp = datetime.now(timezone.utc).strftime(
            "%Y%m%d_%H%M%S"
        )
        file_name = f"clinical_trials_processed_{timestamp}.jsonl"

    file_path = directory / file_name

    with file_path.open("w", encoding="utf-8") as file:
        for study in studies:
            file.write(
                json.dumps(study, ensure_ascii=False) + "\n"
            )

    logger.info("Processed data saved to %s", file_path)
    return file_path


def run_ingestion():

    """Execute the complete ingestion process."""

    studies = fetch_clinical_trials(
        condition="cancer",
        page_size=100,
        max_pages=5
    )

    if not studies:
        logger.warning("No studies returned from API")
        return None

    file_path = save_raw_data(studies)

    normalized_studies = normalize_studies(studies)
    processed_path = save_processed_data(
        normalized_studies,
        raw_file_path=file_path,
    )

    logger.info(
        "Ingestion pipeline completed: %s raw and %s processed",
        file_path,
        processed_path,
    )

    return str(file_path)


if __name__ == "__main__":
    run_ingestion()