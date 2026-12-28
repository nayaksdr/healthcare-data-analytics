import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import date
from sqlalchemy import text

from db_connection import get_engine


# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Healthcare Analytics",
    page_icon="🏥",
    layout="wide"
)

st.title("🏥 Advanced Healthcare Analytics Dashboard")
st.caption(
    "Hospital Operations | Patient Analytics | "
    "Appointment Analytics | Financial Analytics"
)


# --------------------------------------------------
# 2. DATABASE CONNECTION
# --------------------------------------------------

@st.cache_resource
def create_database_engine():
    return get_engine()


engine = create_database_engine()


# --------------------------------------------------
# 3. DATABASE QUERY FUNCTION
# --------------------------------------------------

@st.cache_data(ttl=60)
def get_data(query, params=None):

    with engine.connect() as connection:

        df = pd.read_sql_query(
            text(query),
            connection,
            params=params or {}
        )

    return df


# --------------------------------------------------
# 4. GET AVAILABLE DATE RANGE
# --------------------------------------------------

try:

    date_range_data = get_data("""
        SELECT
            MIN(record_date)::date AS min_date,
            MAX(record_date)::date AS max_date
        FROM (
            SELECT appointment_date::date AS record_date
            FROM appointments

            UNION ALL

            SELECT bill_date::date AS record_date
            FROM billing

            UNION ALL

            SELECT admission_date::date AS record_date
            FROM admissions
        ) AS all_dates
    """)

    min_date = date_range_data.iloc[0]["min_date"]
    max_date = date_range_data.iloc[0]["max_date"]

    if pd.isna(min_date) or pd.isna(max_date):
        min_date = date.today()
        max_date = date.today()
    else:
        min_date = pd.to_datetime(min_date).date()
        max_date = pd.to_datetime(max_date).date()

except Exception as error:

    st.error(f"Database connection error: {error}")
    st.stop()


# --------------------------------------------------
# 5. SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.header("Dashboard Filters")

selected_dates = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:

    start_date, end_date = selected_dates

else:

    start_date = min_date
    end_date = max_date


department_data = get_data("""
    SELECT department_name
    FROM departments
    ORDER BY department_name
""")

department_list = ["All Departments"]

if not department_data.empty:
    department_list.extend(
        department_data["department_name"].dropna().tolist()
    )

selected_department = st.sidebar.selectbox(
    "Select Department",
    department_list
)

st.sidebar.info(
    "Dashboard refresh interval: 60 seconds"
)


# --------------------------------------------------
# 6. COMMON SQL PARAMETERS
# --------------------------------------------------

params = {
    "start_date": start_date,
    "end_date": end_date
}


# --------------------------------------------------
# 7. PATIENT KPI
# --------------------------------------------------

patient_data = get_data("""
    SELECT COUNT(*) AS total_patients
    FROM patients
""")


# --------------------------------------------------
# 8. APPOINTMENT KPI
# --------------------------------------------------

appointment_data = get_data("""
    SELECT
        COUNT(*) AS total_appointments,

        COUNT(*) FILTER (
            WHERE LOWER(TRIM(status)) = 'completed'
        ) AS completed_appointments,

        COUNT(*) FILTER (
            WHERE LOWER(TRIM(status)) = 'cancelled'
        ) AS cancelled_appointments,

        ROUND(
            AVG(waiting_time_minutes)::numeric,
            2
        ) AS average_waiting_time

    FROM appointments

    WHERE appointment_date >= :start_date
      AND appointment_date < (:end_date + INTERVAL '1 day')
""", params)


# --------------------------------------------------
# 9. ADMISSION KPI
# --------------------------------------------------

admission_sql = """
    SELECT
        COUNT(*) AS total_admissions,

        ROUND(
            AVG(length_of_stay_days)::numeric,
            2
        ) AS average_stay_days

    FROM admissions a

    LEFT JOIN departments d
        ON a.department_id = d.department_id

    WHERE a.admission_date >= :start_date
      AND a.admission_date < (:end_date + INTERVAL '1 day')
"""

admission_params = params.copy()

if selected_department != "All Departments":

    admission_sql += """
        AND d.department_name = :department
    """

    admission_params["department"] = selected_department


admission_data = get_data(
    admission_sql,
    admission_params
)


# --------------------------------------------------
# 10. FINANCIAL KPI
# --------------------------------------------------

revenue_data = get_data("""
    SELECT
        COALESCE(SUM(amount_inr), 0) AS total_revenue,

        COALESCE(AVG(amount_inr), 0) AS average_bill

    FROM billing

    WHERE bill_date >= :start_date
      AND bill_date < (:end_date + INTERVAL '1 day')
""", params)


# --------------------------------------------------
# 11. DASHBOARD KPI DISPLAY
# --------------------------------------------------

st.subheader("Hospital Overview")

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total Patients",
    f"{int(patient_data.iloc[0]['total_patients']):,}"
)

col2.metric(
    "Appointments",
    f"{int(appointment_data.iloc[0]['total_appointments']):,}"
)

col3.metric(
    "Admissions",
    f"{int(admission_data.iloc[0]['total_admissions']):,}"
)

col4.metric(
    "Total Revenue",
    f"₹{float(revenue_data.iloc[0]['total_revenue']):,.2f}"
)

st.divider()


# --------------------------------------------------
# 12. APPOINTMENT ANALYTICS
# --------------------------------------------------

st.subheader("Appointment Analytics")

col1, col2, col3 = st.columns(3)

total_appointments = int(
    appointment_data.iloc[0]["total_appointments"]
)

completed_appointments = int(
    appointment_data.iloc[0]["completed_appointments"]
)

cancelled_appointments = int(
    appointment_data.iloc[0]["cancelled_appointments"]
)

average_waiting_time = (
    appointment_data.iloc[0]["average_waiting_time"]
)

completion_rate = (
    completed_appointments / total_appointments * 100
    if total_appointments > 0 else 0
)

col1.metric(
    "Completed Appointments",
    f"{completed_appointments:,}"
)

col2.metric(
    "Completion Rate",
    f"{completion_rate:.2f}%"
)

col3.metric(
    "Average Waiting Time",
    f"{float(average_waiting_time or 0):.2f} minutes"
)


appointment_status = get_data("""
    SELECT
        status,
        COUNT(*) AS total_appointments

    FROM appointments

    WHERE appointment_date >= :start_date
      AND appointment_date < (:end_date + INTERVAL '1 day')

    GROUP BY status
    ORDER BY total_appointments DESC
""", params)

if not appointment_status.empty:

    fig = px.pie(
        appointment_status,
        names="status",
        values="total_appointments",
        hole=0.45,
        title="Appointment Status Distribution"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

st.divider()


# --------------------------------------------------
# 13. DEPARTMENT-WISE ADMISSIONS
# --------------------------------------------------

st.subheader("Department-wise Admissions")

department_admissions_sql = """
    SELECT
        d.department_name,
        COUNT(a.admission_id) AS total_admissions

    FROM admissions a

    INNER JOIN departments d
        ON a.department_id = d.department_id

    WHERE a.admission_date >= :start_date
      AND a.admission_date < (:end_date + INTERVAL '1 day')
"""

department_params = params.copy()

if selected_department != "All Departments":

    department_admissions_sql += """
        AND d.department_name = :department
    """

    department_params["department"] = selected_department

department_admissions_sql += """
    GROUP BY d.department_name
    ORDER BY total_admissions DESC
"""

department_admissions = get_data(
    department_admissions_sql,
    department_params
)

if not department_admissions.empty:

    fig = px.bar(
        department_admissions,
        x="department_name",
        y="total_admissions",
        title="Admissions by Department",
        labels={
            "department_name": "Department",
            "total_admissions": "Total Admissions"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


st.metric(
    "Average Hospital Stay",
    f"{float(admission_data.iloc[0]['average_stay_days'] or 0):.2f} days"
)

st.divider()


# --------------------------------------------------
# 14. FINANCIAL ANALYTICS
# --------------------------------------------------

st.subheader("Financial Analytics")

col1, col2 = st.columns(2)

col1.metric(
    "Total Revenue",
    f"₹{float(revenue_data.iloc[0]['total_revenue']):,.2f}"
)

col2.metric(
    "Average Bill Amount",
    f"₹{float(revenue_data.iloc[0]['average_bill']):,.2f}"
)


monthly_revenue = get_data("""
    SELECT
        DATE_TRUNC('month', bill_date)::date AS month,

        SUM(amount_inr) AS total_revenue

    FROM billing

    WHERE bill_date >= :start_date
      AND bill_date < (:end_date + INTERVAL '1 day')

    GROUP BY 1
    ORDER BY 1
""", params)

if not monthly_revenue.empty:

    fig = px.line(
        monthly_revenue,
        x="month",
        y="total_revenue",
        markers=True,
        title="Monthly Revenue Trend",
        labels={
            "month": "Month",
            "total_revenue": "Revenue (INR)"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

st.divider()


# --------------------------------------------------
# 15. LABORATORY ANALYTICS
# --------------------------------------------------

st.subheader("Laboratory Report Analytics")

lab_data = get_data("""
    SELECT
        report_status,
        COUNT(*) AS total_reports,

        ROUND(
            AVG(turnaround_minutes)::numeric,
            2
        ) AS average_turnaround_minutes

    FROM lab_reports

    WHERE sample_collected_at >= :start_date
      AND sample_collected_at < (:end_date + INTERVAL '1 day')

    GROUP BY report_status
    ORDER BY total_reports DESC
""", params)

if not lab_data.empty:

    fig = px.bar(
        lab_data,
        x="report_status",
        y="total_reports",
        title="Laboratory Report Status",
        labels={
            "report_status": "Report Status",
            "total_reports": "Total Reports"
        }
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        lab_data,
        use_container_width=True
    )

else:

    st.info("No laboratory reports found for the selected date range.")

st.divider()


# --------------------------------------------------
# 16. DOWNLOADABLE REPORTS
# --------------------------------------------------

st.subheader("Download Analytics Reports")

download_col1, download_col2 = st.columns(2)

with download_col1:

    st.download_button(
        label="Download Appointment Report",
        data=appointment_status.to_csv(index=False).encode("utf-8"),
        file_name="appointment_report.csv",
        mime="text/csv"
    )

with download_col2:

    st.download_button(
        label="Download Department Report",
        data=department_admissions.to_csv(index=False).encode("utf-8"),
        file_name="department_admission_report.csv",
        mime="text/csv"
    )


st.success("Healthcare Analytics Dashboard loaded successfully!")