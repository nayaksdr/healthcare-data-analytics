
from pathlib import Path
from datetime import datetime

import pandas as pd
from sqlalchemy import text

from dashbord.db_connection import get_engine

BASE_DIR = Path(__file__).resolve().parents[2]
REPORT_DIR = BASE_DIR / "reports"

REPORT_DIR.mkdir(parents=True, exist_ok=True)

# SQL validation rules
CHECKS = [
    {
        "table": "patients",
        "check": "Missing Patient ID",
        "sql": """
            SELECT COUNT(*)
            FROM patients
            WHERE patient_id IS NULL
        """
    },
    {
        "table": "patients",
        "check": "Duplicate Patient ID",
        "sql": """
            SELECT COUNT(*)
            FROM (
                SELECT patient_id
                FROM patients
                GROUP BY patient_id
                HAVING COUNT(*) > 1
            ) AS duplicates
        """
    },
    {
        "table": "appointments",
        "check": "Invalid Patient Reference",
        "sql": """
            SELECT COUNT(*)
            FROM appointments a
            LEFT JOIN patients p
                ON a.patient_id = p.patient_id
            WHERE a.patient_id IS NOT NULL
              AND p.patient_id IS NULL
        """
    },
    {
        "table": "admissions",
        "check": "Invalid Admission Dates",
        "sql": """
            SELECT COUNT(*)
            FROM admissions
            WHERE discharge_date IS NOT NULL
              AND admission_date IS NOT NULL
              AND discharge_date < admission_date
        """
    },
    {
        "table": "admissions",
        "check": "Invalid Patient Reference",
        "sql": """
            SELECT COUNT(*)
            FROM admissions a
            LEFT JOIN patients p
                ON a.patient_id = p.patient_id
            WHERE a.patient_id IS NOT NULL
              AND p.patient_id IS NULL
        """
    },
    {
        "table": "billing",
        "check": "Negative Billing Amount",
        "sql": """
            SELECT COUNT(*)
            FROM billing
            WHERE amount_inr < 0
        """
    },
    {
        "table": "billing",
        "check": "Invalid Patient Reference",
        "sql": """
            SELECT COUNT(*)
            FROM billing b
            LEFT JOIN patients p
                ON b.patient_id = p.patient_id
            WHERE b.patient_id IS NOT NULL
              AND p.patient_id IS NULL
        """
    },
    {
        "table": "lab_reports",
        "check": "Negative Turnaround",
        "sql": """
            SELECT COUNT(*)
            FROM lab_reports
            WHERE turnaround_minutes < 0
        """
    },
    {
        "table": "lab_reports",
        "check": "Invalid Patient Reference",
        "sql": """
            SELECT COUNT(*)
            FROM lab_reports l
            LEFT JOIN patients p
                ON l.patient_id = p.patient_id
            WHERE l.patient_id IS NOT NULL
              AND p.patient_id IS NULL
        """
    }
]

def calculate_quality_score(report_df):

    if report_df.empty:
        return 0.0

    total_checks = len(report_df)

    passed_checks = int(
        (report_df["Status"] == "PASS").sum()
    )

    quality_score = (
        passed_checks / total_checks
    ) * 100

    return round(quality_score, 2)

# def calculate_quality_score(report_df):
    
#     if report_df.empty:
#         return 0.0
    
#     total_checks = len(report_df)
    
#     passed_checks = int (
#         (report_df["Status"]) == "PASS".sum()
#     )
    
#     return round(
#         (passed_checks / total_checks * 100 , 2)
#     )

def run_quality_checks():

    print("\nHEALTHCARE DATA QUALITY CHECK STARTED")
    print("=" * 55)

    engine = get_engine()
    results = []

    try:
        with engine.connect() as connection:

            for check in CHECKS:

                failed_records = connection.execute(
                    text(check["sql"])
                ).scalar_one()

                failed_records = int(failed_records)

                status = (
                    "PASS" if failed_records == 0 else "FAIL"
                )

                results.append({
                    "Table": check["table"],
                    "Check": check["check"],
                    "Failed Records": failed_records,
                    "Status": status
                })

                print(
                    f'{check["table"]} | '
                    f'{check["check"]} | '
                    f'{status} | '
                    f'Failed: {failed_records}'
                )

        # Create report
        report_df = pd.DataFrame(results)

        total_checks = len(report_df)
        passed_checks = int(
            (report_df["Status"] == "PASS").sum()
        )
        failed_checks = total_checks - passed_checks

        quality_score = calculate_quality_score(report_df)

        # Save CSV report
        report_path = REPORT_DIR / "data_quality_report.csv"

        report_df.to_csv(
            report_path,
            index=False,
            encoding="utf-8-sig"
        )

        print("\nQUALITY SUMMARY")
        print("=" * 55)
        print("Total Checks:", total_checks)
        print("Passed Checks:", passed_checks)
        print("Failed Checks:", failed_checks)
        print(f"Quality Score: {quality_score:.2f}%")
        print("Report saved:", report_path)

        return report_df

    except Exception as error:
        print("\nDATA QUALITY CHECK FAILED")
        print("Error:", error)
        raise

    finally:
        engine.dispose()

if __name__ == "__main__":
    run_quality_checks()