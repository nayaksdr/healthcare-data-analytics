import streamlit as st
import plotly.express as px

from common import run_query

st.set_page_config(
    page_title="Appointment Analytics",
    page_icon="📅",
    layout="wide"
)

st.title("📅 Appointment Analytics")

data = run_query("""
    SELECT
        status,
        COUNT(*) AS total_appointments
    FROM appointments
    GROUP BY status
    ORDER BY total_appointments DESC
""")

total = int(data["total_appointments"].sum()) if not data.empty else 0

completed = 0

if not data.empty:
    completed = int(
        data.loc[
            data["status"].str.strip().str.lower() == "completed",
            "total_appointments"
        ].sum()
    )

completion_rate = completed / total * 100 if total else 0

col1, col2 = st.columns(2)

col1.metric("Total Appointments", f"{total:,}")
col2.metric("Completion Rate", f"{completion_rate:.2f}%")

if not data.empty:

    fig = px.pie(
        data,
        names="status",
        values="total_appointments",
        hole=0.45,
        title="Appointment Status Distribution"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(data, use_container_width=True)

    st.download_button(
        "Download Appointment Report",
        data.to_csv(index=False).encode("utf-8"),
        "appointment_report.csv",
        "text/csv"
    )
else:
    st.info("No appointment data available.")