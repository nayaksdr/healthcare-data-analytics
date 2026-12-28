import streamlit as st
import pandas as pd

from common import run_query

st.set_page_config(
    page_title="Data Quality",
    page_icon="🔍",
    layout="wide"
)

st.title("🔍 Healthcare Data Quality")

checks = []


# Check 1: Missing patient IDs

result = run_query("""
    SELECT COUNT(*) AS failed
    FROM patients
    WHERE patient_id IS NULL
""")

checks.append({
    "Table": "patients",
    "Check": "Missing Patient IDs",
    "Failed Records": int(result.iloc[0]["failed"])
})


# Check 2: Duplicate patient IDs

result = run_query("""
    SELECT COUNT(*) AS failed
    FROM (
        SELECT patient_id
        FROM patients
        GROUP BY patient_id
        HAVING COUNT(*) > 1
    ) AS duplicates
""")

checks.append({
    "Table": "patients",
    "Check": "Duplicate Patient IDs",
    "Failed Records": int(result.iloc[0]["failed"])
})


# Check 3: Invalid admission dates

result = run_query("""
    SELECT COUNT(*) AS failed
    FROM admissions
    WHERE discharge_date < admission_date
""")

checks.append({
    "Table": "admissions",
    "Check": "Invalid Admission Dates",
    "Failed Records": int(result.iloc[0]["failed"])
})


# Check 4: Negative billing

result = run_query("""
    SELECT COUNT(*) AS failed
    FROM billing
    WHERE amount_inr < 0
""")

checks.append({
    "Table": "billing",
    "Check": "Negative Billing Amount",
    "Failed Records": int(result.iloc[0]["failed"])
})


# Check 5: Negative lab turnaround

result = run_query("""
    SELECT COUNT(*) AS failed
    FROM lab_reports
    WHERE turnaround_minutes < 0
""")

checks.append({
    "Table": "lab_reports",
    "Check": "Negative Turnaround",
    "Failed Records": int(result.iloc[0]["failed"])
})


# Create report

quality_df = pd.DataFrame(checks)

quality_df["Status"] = quality_df["Failed Records"].apply(
    lambda x: "PASS" if x == 0 else "FAIL"
)

total_checks = len(quality_df)

passed = int(
    (quality_df["Status"] == "PASS").sum()
)

score = (
    passed / total_checks * 100
    if total_checks else 0
)


col1, col2, col3 = st.columns(3)

col1.metric("Total Checks", total_checks)

col2.metric("Passed Checks", passed)

col3.metric("Quality Score", f"{score:.2f}%")


st.subheader("Data Quality Results")

st.dataframe(
    quality_df,
    use_container_width=True
)


st.download_button(
    "Download Data Quality Report",
    quality_df.to_csv(index=False).encode("utf-8"),
    "data_quality_report.csv",
    "text/csv"
)