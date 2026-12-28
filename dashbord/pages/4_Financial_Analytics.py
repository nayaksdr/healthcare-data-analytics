import streamlit as st
import plotly.express as px

from common import run_query

st.set_page_config(
    page_title="Financial Analytics",
    page_icon="💰",
    layout="wide"
)

st.title("💰 Financial Analytics")

summary = run_query("""
    SELECT
        COALESCE(SUM(amount_inr), 0) AS total_revenue,
        COALESCE(AVG(amount_inr), 0) AS average_bill
    FROM billing
""")

col1, col2 = st.columns(2)

col1.metric(
    "Total Revenue",
    f"₹{float(summary.iloc[0]['total_revenue']):,.2f}"
)

col2.metric(
    "Average Bill Amount",
    f"₹{float(summary.iloc[0]['average_bill']):,.2f}"
)

monthly = run_query("""
    SELECT
        DATE_TRUNC('month', bill_date)::date AS month,
        SUM(amount_inr) AS total_revenue

    FROM billing

    GROUP BY 1
    ORDER BY 1
""")

if not monthly.empty:

    fig = px.line(
        monthly,
        x="month",
        y="total_revenue",
        markers=True,
        title="Monthly Revenue Trend"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(monthly, use_container_width=True)

    st.download_button(
        "Download Financial Report",
        monthly.to_csv(index=False).encode("utf-8"),
        "financial_report.csv",
        "text/csv"
    )