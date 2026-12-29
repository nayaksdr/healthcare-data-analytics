import streamlit as st
import pandas as pd
import plotly.express as px

from pathlib import Path
from common import run_query

st.set_page_config(
    page_title="Data Quality Analytics",
    page_icon="🔍",
    layout="wide"
)

st.title("🔍 Healthcare Data Quality Dashboard")
st.caption("Automated Healthcare Database Validation Monitoring")

# Project report path
BASE_DIR = Path(__file__).resolve().parents[2]
REPORT_PATH = BASE_DIR / "reports" / "data_quality_report.csv"

#  Refrace button 

if st.button("🔄 Refresh Data Quality"):
    st.cache_data.clear()
    st.rerun
    
# Load latest report
if not REPORT_PATH.exists:
    st.warning("Data quality report not found. Run the quality checks first.")
    st.stop
    
quality_df = pd.read_csv(REPORT_PATH)

if quality_df.empty:
    st.warning("Data quality report is empty.")
    st.stop()
    
# Summary calculations
total_checks = len(quality_df)

passed_checks = int(
    (quality_df["Status"] == "PASS").sum()
)

failed_checks = int(
    (quality_df["Status"] == "FAIL").sum()
)

quality_score = (
    passed_checks / total_checks * 100
    if total_checks else 0
)


# KPI section
st.subheader("Quality Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Checks", total_checks)
col2.metric("Passed Checks", passed_checks)
col3.metric("Failed Checks", failed_checks)
col4.metric("Quality Score", f"{quality_score:.2f}%")


# Quality progress
st.subheader("Overall Data Quality Score")

st.progress(quality_score / 100)


# Status chart
st.subheader("Validation Status Distribution")

status_data = (
    quality_df.groupby("Status")
    .size()
    .reset_index(name="Total Checks")
)

fig = px.pie(
    status_data,
    names="Status",
    values="Total Checks",
    hole=0.5,
    title="Passed vs Failed Quality Checks"
)

st.plotly_chart(fig, use_container_width=True)


# Table-wise analysis
st.subheader("Table-wise Quality Analysis")

table_data = (
    quality_df.groupby("Table")
    .agg(
        Total_Checks=("Check", "count"),
        Passed=("Status", lambda x: (x == "PASS").sum()),
        Failed=("Status", lambda x: (x == "FAIL").sum())
    )
    .reset_index()
)

fig = px.bar(
    table_data,
    x="Table",
    y=["Passed", "Failed"],
    barmode="group",
    title="Quality Checks by Database Table"
)

st.plotly_chart(fig, use_container_width=True)


# Failed checks
st.subheader("Failed Quality Checks")

failed_data = quality_df[
    quality_df["Status"] == "FAIL"
]

if failed_data.empty:
    st.success("All quality checks passed successfully!")
else:
    st.error(f"{len(failed_data)} quality checks failed.")
    st.dataframe(failed_data, use_container_width=True)


# Full report
st.subheader("Complete Quality Report")

st.dataframe(
    quality_df,
    use_container_width=True
)


# Download report
st.download_button(
    label="📥 Download Quality Report",
    data=quality_df.to_csv(index=False).encode("utf-8-sig"),
    file_name="healthcare_data_quality_report.csv",
    mime="text/csv"
)
