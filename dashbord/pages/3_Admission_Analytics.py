import streamlit as st
import plotly.express as px

from common import run_query

st.set_page_config(
    page_title="Admission Analytics",
    page_icon="🏥",
    layout="wide"
)

st.title("🏥 Admission Analytics")

data = run_query("""
    SELECT
        d.department_name,

        COUNT(a.admission_id) AS total_admissions,

        ROUND(
            AVG(a.length_of_stay_days)::numeric,
            2
        ) AS average_stay

    FROM admissions a

    JOIN departments d
        ON a.department_id = d.department_id

    GROUP BY d.department_name

    ORDER BY total_admissions DESC
""")

if not data.empty:

    total = int(data["total_admissions"].sum())

    avg_stay = run_query("""
        SELECT
            ROUND(
                AVG(length_of_stay_days)::numeric,
                2
            ) AS average_stay
        FROM admissions
    """)

    col1, col2 = st.columns(2)

    col1.metric("Total Admissions", f"{total:,}")

    col2.metric(
        "Average Hospital Stay",
        f"{float(avg_stay.iloc[0]['average_stay'] or 0):.2f} days"
    )

    fig = px.bar(
        data,
        x="department_name",
        y="total_admissions",
        title="Department-wise Admissions"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(data, use_container_width=True)

    st.download_button(
        "Download Admission Report",
        data.to_csv(index=False).encode("utf-8"),
        "admission_report.csv",
        "text/csv"
    )
else:
    st.info("No admission data available.")