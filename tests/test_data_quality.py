
import pandas as pd
import pytest

from src.data_quality.quality_checks import (
    calculate_quality_score,
    CHECKS
)


def test_quality_score_100_percent():

    data = pd.DataFrame({
        "Status": ["PASS", "PASS", "PASS"]
    })

    score = calculate_quality_score(data)

    assert score == 100.00


def test_quality_score_50_percent():

    data = pd.DataFrame({
        "Status": ["PASS", "FAIL"]
    })

    score = calculate_quality_score(data)

    assert score == 50.00


def test_quality_score_zero_percent():

    data = pd.DataFrame({
        "Status": ["FAIL", "FAIL"]
    })

    score = calculate_quality_score(data)

    assert score == 0.00


def test_empty_report_score():

    data = pd.DataFrame({
        "Status": []
    })

    score = calculate_quality_score(data)

    assert score == 0.00


def test_quality_checks_are_configured():

    assert len(CHECKS) > 0

    for check in CHECKS:
        assert "table" in check
        assert "check" in check
        assert "sql" in check
        assert check["sql"].strip() != ""


def test_quality_report_status_values():

    data = pd.DataFrame({
        "Status": ["PASS", "FAIL", "PASS"]
    })

    assert set(data["Status"].unique()).issubset(
        {"PASS", "FAIL"}
    )

    assert len(data) == 3
