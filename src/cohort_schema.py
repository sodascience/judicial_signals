"""Step-1 contract for an eligible, full-cohort survival table (no model fitting).

Validate a future CSV with: python -m src.cohort_schema path/to/cohort.csv
Dates are strict ISO calendar dates; CSV nulls are empty strings. Validation
checks internal consistency, not source completeness or citation ascertainment.
"""

import argparse
import csv
from datetime import date
import json
from pathlib import Path
import re
from typing import Mapping, Optional


SPEC_PATH = Path(__file__).resolve().parents[1] / "analysis" / "cohort_spec.json"
REQUIRED_COLUMNS = (
    "spec_version", "ecli", "judgment_source", "judgment_type", "court_code",
    "judgment_date", "judgment_date_source", "subject", "first_citation_date",
    "first_citation_publication_id", "citation_date_source", "citation_series",
    "citation_method", "observation_end", "event", "follow_up_days",
)


def iso_date(value: str) -> date:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("expected YYYY-MM-DD")
    return date.fromisoformat(value)


def load_spec(path: Path = SPEC_PATH) -> dict:
    spec = json.loads(path.read_text())
    start, end, coverage, cutoff = (
        iso_date(spec[key]) for key in (
            "judgment_start", "judgment_end", "citation_coverage_start", "observation_end"
        )
    )
    if not coverage <= start <= end <= cutoff:
        raise ValueError("Require coverage_start <= judgment_start <= judgment_end <= observation_end")
    codes = spec["eligible_court_codes"]
    if not codes or len(codes) != len(set(codes)) or "PAHR" in codes:
        raise ValueError("Eligible court codes must be unique and exclude PAHR")
    return spec


def validate_record(row: Mapping[str, str], spec: Optional[dict] = None) -> list:
    """Return every detected violation; unknown/missing outcomes never become 0."""
    spec = load_spec() if spec is None else spec
    errors = []
    missing = [key for key in REQUIRED_COLUMNS if key not in row]
    if missing:
        return ["missing columns: " + ", ".join(missing)]

    for key in ("spec_version", "judgment_source", "judgment_type", "observation_end"):
        if row[key] != spec[key]:
            errors.append(f"{key}: expected {spec[key]}")
    code = row["court_code"]
    if code not in spec["eligible_court_codes"]:
        errors.append("court_code: ineligible or unknown court")
    match = re.fullmatch(r"ECLI:NL:([A-Z]+):(\d{4}):[A-Z0-9.]+", row["ecli"] or "")
    if not match or match.group(1) != code:
        errors.append("ecli: expected canonical Dutch ECLI matching court_code")
    if not (row["judgment_date_source"] or "").strip():
        errors.append("judgment_date_source: source provenance is required")

    dates = {}
    for key in ("judgment_date", "observation_end", "first_citation_date"):
        if key == "first_citation_date" and row[key] == "":
            continue
        try:
            dates[key] = iso_date(row[key])
        except (ValueError, TypeError):
            errors.append(f"{key}: expected valid YYYY-MM-DD")

    judgment = dates.get("judgment_date")
    citation = dates.get("first_citation_date")
    cutoff = iso_date(spec["observation_end"])
    if judgment is not None:
        if not iso_date(spec["judgment_start"]) <= judgment <= iso_date(spec["judgment_end"]):
            errors.append("judgment_date: outside eligible cohort window")
        if judgment < iso_date(spec["citation_coverage_start"]):
            errors.append("judgment_date: predates citation coverage")

    if row["event"] not in ("0", "1"):
        errors.append("event: expected 0 or 1")
    evidence = ("first_citation_publication_id", "citation_date_source", "citation_series", "citation_method")
    if row["event"] == "1":
        if citation is None:
            errors.append("event: citation date required for an event")
        for key in evidence:
            if not (row[key] or "").strip():
                errors.append(f"{key}: required for an event")
        for key in ("citation_series", "citation_method"):
            if row[key] != spec[key]:
                errors.append(f"{key}: expected {spec[key]}")
    elif row["event"] == "0":
        if any(row[key] != "" for key in ("first_citation_date",) + evidence):
            errors.append("event: censored rows must have empty citation fields")

    if citation is not None:
        if not iso_date(spec["citation_coverage_start"]) <= citation <= cutoff:
            errors.append("first_citation_date: outside observation window")
        if judgment is not None and citation < judgment:
            errors.append("first_citation_date: precedes judgment; quarantine for review")

    duration = row["follow_up_days"]
    if not isinstance(duration, str) or not re.fullmatch(r"0|[1-9]\d*", duration):
        errors.append("follow_up_days: expected nonnegative integer days")
    elif judgment is not None and row["event"] in ("0", "1"):
        endpoint = citation if row["event"] == "1" else cutoff
        if endpoint is not None and int(duration) != (endpoint - judgment).days:
            errors.append("follow_up_days: does not equal endpoint minus judgment_date")
    return errors


def validate_csv(path: Path, spec: Optional[dict] = None) -> list:
    """Validate the table contract, including unique ECLIs and nonempty input."""
    spec = load_spec() if spec is None else spec
    errors = []
    seen = set()
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        columns = reader.fieldnames or []
        missing = set(REQUIRED_COLUMNS) - set(columns)
        if missing:
            return ["missing columns: " + ", ".join(sorted(missing))]
        if len(columns) != len(set(columns)):
            return ["duplicate column names"]
        count = 0
        for line, row in enumerate(reader, 2):
            count += 1
            if None in row or any(value is None for value in row.values()):
                errors.append(f"row {line}: wrong number of fields")
                continue
            errors.extend(f"row {line}: {message}" for message in validate_record(row, spec))
            if row["ecli"] in seen:
                errors.append(f"row {line}: duplicate ecli {row['ecli']}")
            seen.add(row["ecli"])
        if count == 0:
            errors.append("cohort contains no records")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--spec", type=Path, default=SPEC_PATH)
    args = parser.parse_args()
    try:
        errors = validate_csv(args.csv, load_spec(args.spec))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Validation failed: {exc}\n")
    if errors:
        print("\n".join(errors))
        return 1
    print("Valid cohort schema and chronology; source coverage still requires audit.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
