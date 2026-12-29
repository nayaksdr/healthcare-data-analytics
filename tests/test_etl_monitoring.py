
import csv
import pytest

from src import load_to_postgres as etl


def test_execution_report_file_created(
    tmp_path,
    monkeypatch
):

    report_file = tmp_path / "etl_report.csv"

    monkeypatch.setattr(
        etl,
        "REPORT_FILE",
        report_file
    )

    report = {
        "run_timestamp": "2026-12-29T12:00:00+05:30",
        "status": "SUCCESS",
        "duration_seconds": 12.5,
        "records_extracted": 100,
        "records_transformed": 95,
        "records_loaded": 95,
        "failed_records": 0,
        "refresh_mode": False,
        "error_message": ""
    }

    etl.write_execution_report(report)

    assert report_file.exists()

    with open(
        report_file,
        newline="",
        encoding="utf-8"
    ) as file:

        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert rows[0]["status"] == "SUCCESS"
    assert rows[0]["records_loaded"] == "95"


def test_execution_report_appends_history(
    tmp_path,
    monkeypatch
):

    report_file = tmp_path / "etl_report.csv"

    monkeypatch.setattr(
        etl,
        "REPORT_FILE",
        report_file
    )

    base_report = {
        "run_timestamp": "2026-12-29T12:00:00+05:30",
        "status": "SUCCESS",
        "duration_seconds": 10,
        "records_extracted": 100,
        "records_transformed": 100,
        "records_loaded": 100,
        "failed_records": 0,
        "refresh_mode": False,
        "error_message": ""
    }

    etl.write_execution_report(base_report)

    second_report = base_report.copy()
    second_report["status"] = "FAILED"
    second_report["error_message"] = "Test error"

    etl.write_execution_report(second_report)

    with open(
        report_file,
        newline="",
        encoding="utf-8"
    ) as file:

        rows = list(csv.DictReader(file))

    assert len(rows) == 2
    assert rows[0]["status"] == "SUCCESS"
    assert rows[1]["status"] == "FAILED"


def test_pipeline_failure_is_logged(
    tmp_path,
    monkeypatch
):

    report_file = tmp_path / "etl_report.csv"

    monkeypatch.setattr(
        etl,
        "REPORT_FILE",
        report_file
    )

    def mock_database_engine():
        raise ConnectionError("Test database failure")

    monkeypatch.setattr(
        etl,
        "get_database_engine",
        mock_database_engine
    )

    with pytest.raises(RuntimeError):
        etl.run_pipeline()

    with open(
        report_file,
        newline="",
        encoding="utf-8"
    ) as file:

        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert rows[0]["status"] == "FAILED"
    assert "Test database failure" in rows[0]["error_message"]
