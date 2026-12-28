
import streamlit as st
import pandas as pd
from sqlalchemy import text
from db_connection import get_engine


@st.cache_resource
def get_db_engine():
    return get_engine()


@st.cache_data(ttl=60, show_spinner=False)
def run_query(query, params=None):

    engine = get_db_engine()

    try:
        with engine.connect() as connection:

            # Test database connection
            connection.execute(text("SELECT 1"))

            # Prevent queries from running indefinitely
            connection.execute(
                text("SET statement_timeout = 15000")
            )

            # Execute SQL query
            df = pd.read_sql_query(
                text(query),
                connection,
                params=params or {}
            )

            return df

    except Exception as e:
        st.error(f"SQL QUERY FAILED: {str(e)}")
        return pd.DataFrame()
