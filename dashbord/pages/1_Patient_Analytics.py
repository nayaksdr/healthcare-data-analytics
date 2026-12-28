import streamlit as st
import plotly.express as px

from common import run_query

st.set_page_config(
    page_title="Patient Analytics",
    page_icon="👨‍⚕️",
    layout="wide"
)

st.title("👨‍⚕️ Patient Analytics")
st.caption("Hospital Patient Registration and Demographics")

# Total patients
patients = run_query("""
    SELECT COUNT(*) AS total_patients
    FROM patients
""")

total = int(patients.iloc[0]["total_patients"])

st.metric("Total Registered Patients", f"{total:,}")

# Patient data
patient_data = run_query("""
    SELECT *
    FROM patients
    ORDER BY patient_id
""")

st.subheader("Patient Records")
st.dataframe(patient_data, use_container_width=True)

# CSV download
st.download_button(
    "Download Patient Report",
    patient_data.to_csv(index=False).encode("utf-8"),
    "patient_analytics.csv",
    "text/csv"
)