import streamlit as st
import plotly.express as px

from common import run_query

st.set_page_config(
    page_title="Lab Analytics",
    page_icon="🧪",
    layout="wide"
)

st.title("🧪 Laboratory Analytics")

data = run_query("""
    SELECT
        report_status,

        COUNT(*) AS total_reports,

        ROUND(
            AVG(turnaround_minutes)::numeric,
            2
        ) AS average_turnaround

    FROM lab_reports

    GROUP BY report_status

    ORDER BY total_reports DESC
""")

if not data.empty:

    total = int(data["total_reports"].sum())

    st.metric("Total Lab Reports", f"{total:,}")

    fig = px.bar(
        data,
        x="report_status",
        y="total_reports",
        title="Laboratory Report Status"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(data, use_container_width=True)

    st.download_button(
        "Download Lab Report",
        data.to_csv(index=False).encode("utf-8"),
        "lab_report.csv",
        "text/csv"
    )
else:
    st.info("No lab report data available.")