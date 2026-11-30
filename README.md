# PharmaData AI — Clinical Trial Explorer

A cloud-based healthcare data platform for discovering medicines investigated in clinical studies.

The project fetches public clinical-trial data from [ClinicalTrials.gov](https://clinicaltrials.gov/), normalizes the records into JSONL, validates the data, and exposes a searchable Streamlit application.

## Live application

Use the deployed application here:

<https://pharmadata-ai-end-to-end-healthcare-data-platform-o7ktlsdtmpsb.streamlit.app/>

The app lets users:

- Search clinical studies by disease or condition
- Filter results by study phase
- Find drug interventions
- Read intervention descriptions
- Open the original study on ClinicalTrials.gov

## Architecture

```text
ClinicalTrials.gov API
          |
          v
  Ingestion and pagination
          |
          v
   JSONL raw study data
          |
          v
 Normalization and validation
          |
          v
 JSONL processed study data
          |
          +--> Streamlit Clinical Trial Explorer
          |
          +--> Optional S3 storage through Airflow
```

### Main components

- `app.py` — Streamlit user interface and search workflow
- `Ingestion/clinical_trials.py` — API ingestion, normalization, and JSONL output
- `Ingestion/search.py` — DuckDB-based search over processed JSONL files
- `Ingestion/data_quality.py` — basic data-quality validation
- `dags/Clinical_trials_dag.py` — daily Airflow ingestion and S3 upload pipeline
- `docker-compose.yaml` — local Apache Airflow environment
- `tests/` — automated tests for ingestion and data quality

## How the application gets data

When processed data exists locally, the app searches the newest file in `data/processed/`.

When deployed without the local `data/` directory, the app fetches up to five pages of matching studies from ClinicalTrials.gov when the user submits a search. The results are normalized and cached in the running application container for subsequent searches.

## Local setup

### Requirements

- Python 3.10 or newer
- Internet access for ClinicalTrials.gov queries

Create and activate a virtual environment, then install the dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Start the Streamlit application:

```bash
streamlit run app.py
```

The application will be available at <http://localhost:8501>.

## Run the ingestion pipeline manually

To fetch and normalize the default cancer dataset:

```bash
python -m Ingestion.clinical_trials
```

This creates JSONL files in:

- `data/raw/` — original API records
- `data/processed/` — normalized records used by the application

The generated data directories are intentionally ignored by Git because they can become large and are regenerated from the public API.

## Data quality checks

Run the data-quality checker against raw JSONL files with:

```bash
python -m Ingestion.data_quality
```

The report checks for invalid JSON, missing NCT identifiers, missing titles, missing statuses, and duplicate study identifiers.

## Tests

Run the test suite with:

```bash
pytest
```

## Airflow and S3

The repository includes an Airflow DAG that runs the ingestion pipeline daily and uploads raw and processed files to Amazon S3.

Start Airflow locally with:

```bash
docker compose up airflow
```

The Airflow UI is available at <http://localhost:8080>.

Configure the following environment variables before using the S3 tasks:

```env
AWS_PROFILE=pharma-data
AWS_DEFAULT_REGION=eu-north-1
S3_BUCKET=your-bucket-name
```

The Docker Compose setup mounts the local AWS configuration read-only into the Airflow container. Do not commit credentials or `.env` files.

## Project structure

```text
.
├── app.py
├── Ingestion/
│   ├── clinical_trials.py
│   ├── data_quality.py
│   ├── search.py
│   └── storage.py
├── dags/
│   └── Clinical_trials_dag.py
├── tests/
├── requirements.txt
├── docker-compose.yaml
└── README.md
```

## Data source and scope

The application uses public data from ClinicalTrials.gov. It is intended for exploration and demonstration purposes and should not be used as medical advice or as a substitute for reviewing the original study record.

## Deployment

The Streamlit application is deployed from the repository's `main` branch with `app.py` as the main file. Streamlit Community Cloud installs the packages in `requirements.txt` and redeploys when changes are pushed to the branch.

For a new deployment, use:

```text
Repository: VIKI484/PharmaData-AI-End-to-End-Healthcare-Data-Platform
Branch: main
Main file: app.py
```
