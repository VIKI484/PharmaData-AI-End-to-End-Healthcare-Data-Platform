from pathlib import Path
from typing import Any

import duckdb


def search_drug_interventions(
    file_path: str | Path,
    condition: str | None = None,
    phase: str | None = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Sök läkemedelsinterventioner och returnera källinformation."""

    path = Path(file_path).expanduser()

    if not path.is_file():
        raise FileNotFoundError(path)

    if limit < 1:
        raise ValueError("limit must be at least 1")

    filters = ["i.type = 'DRUG'"]
    parameters: list[object] = [str(path)]

    if condition and condition.strip():
        filters.append(
            "contains(lower(array_to_string(t.conditions, ' ')), lower(?))"
        )
        parameters.append(condition.strip())

    if phase and phase.strip():
        filters.append("list_contains(t.phases, ?)")
        parameters.append(phase.strip().upper().replace(" ", ""))

    query = f"""
        SELECT
            t.nct_id,
            t.brief_title,
            i.name AS intervention,
            i.type,
            i.description,
            t.source_url
        FROM read_json_auto(?) AS t
        CROSS JOIN UNNEST(t.interventions) AS u(i)
        WHERE {" AND ".join(filters)}
        ORDER BY t.nct_id, i.name
        LIMIT ?
    """
    parameters.append(limit)

    connection = duckdb.connect(":memory:")
    try:
        cursor = connection.execute(query, parameters)
        column_names = [column[0] for column in cursor.description]
        return [
            dict(zip(column_names, row))
            for row in cursor.fetchall()
        ]
    finally:
        connection.close()