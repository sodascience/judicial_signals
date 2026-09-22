"""Boundary and failure tests for the survival data contract, using synthetic IDs."""

import csv
from pathlib import Path
import tempfile
import unittest

from src.cohort_schema import REQUIRED_COLUMNS, load_spec, validate_csv, validate_record


def record(**changes):
    row = dict.fromkeys(REQUIRED_COLUMNS, "")
    row.update(
        spec_version="1.0", ecli="ECLI:NL:HR:2025:TEST", court_code="HR",
        judgment_source="Rechtspraak.nl", judgment_type="Uitspraak",
        judgment_date="2025-12-30", judgment_date_source="synthetic.xml#decision-date",
        observation_end="2025-12-31", event="0", follow_up_days="1",
    )
    row.update(changes)
    return row


def event_record(**changes):
    row = record(
        event="1", first_citation_date="2025-12-31",
        first_citation_publication_id="synthetic-stb",
        citation_date_source="synthetic-stb.xml#publication-date",
        citation_series="Staatsblad", citation_method="explicit_ecli",
    )
    row.update(changes)
    return row


class CohortContractTests(unittest.TestCase):
    def test_spec_excludes_advocate_general(self):
        self.assertNotIn("PAHR", load_spec()["eligible_court_codes"])

    def test_censored_and_cutoff_event(self):
        self.assertEqual(validate_record(record()), [])
        self.assertEqual(validate_record(event_record()), [])

    def test_same_day_and_zero_followup_retained(self):
        self.assertEqual(validate_record(event_record(
            first_citation_date="2025-12-30", follow_up_days="0")), [])
        self.assertEqual(validate_record(record(
            judgment_date="2025-12-31", follow_up_days="0")), [])

    def test_leap_day_duration(self):
        self.assertEqual(validate_record(event_record(
            judgment_date="2024-02-28", first_citation_date="2024-03-01",
            follow_up_days="2")), [])

    def test_invalid_records_fail(self):
        cases = [
            record(judgment_date="2012-12-31"),
            record(judgment_date="2026-01-01"),
            record(judgment_date="2025-02-29"),
            record(judgment_date=""),
            record(judgment_date_source=""),
            record(judgment_type="Conclusie"),
            record(court_code="PAHR", ecli="ECLI:NL:PAHR:2025:TEST"),
            record(court_code="RVS"),
            record(event=""),
            record(first_citation_date="2025-12-31"),
            record(observation_end="2026-01-01"),
            record(follow_up_days="2"),
            record(follow_up_days="-1"),
            event_record(first_citation_date="2025-12-29"),
            event_record(first_citation_date="2026-01-01"),
            event_record(first_citation_date=""),
            event_record(citation_date_source=""),
            event_record(citation_series="Staatscourant"),
            event_record(citation_method="case_name"),
        ]
        for row in cases:
            with self.subTest(row=row):
                self.assertTrue(validate_record(row))

    def test_csv_uniqueness_and_empty_table(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "cohort.csv"
            with path.open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=REQUIRED_COLUMNS)
                writer.writeheader()
            self.assertTrue(validate_csv(path))
            with path.open("a", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=REQUIRED_COLUMNS)
                writer.writerow(record())
            self.assertEqual(validate_csv(path), [])
            with path.open("a", newline="") as stream:
                csv.DictWriter(stream, fieldnames=REQUIRED_COLUMNS).writerow(record())
            self.assertTrue(any("duplicate ecli" in e for e in validate_csv(path)))

    def test_missing_columns(self):
        self.assertTrue(validate_record({"ecli": "ECLI:NL:HR:2025:TEST"}))


if __name__ == "__main__":
    unittest.main()
