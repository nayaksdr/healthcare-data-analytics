
"""
Healthcare Data Analytics
CSV to PostgreSQL ETL Pipeline

Extract: Read CSV files
Transform: Clean and validate data
Load: Insert records into PostgreSQL using SQLAlchemy Core
"""

import os
import sys
import argparse
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from sqlalchemy import (
    create_engine,
    text,
    inspect,
    MetaData,
    Table,
    insert
)
from sqlalchemy.engine.url import URL


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
ENV_FILE = BASE_DIR / ".env"

load_dotenv(ENV_FILE)


# --------------------------------------------------
# 2. DATABASE CONNECTION
# --------------------------------------------------

def get_database_engine():

    required_variables = [
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD"
    ]

    missing = [
        key for key in required_variables
        if not os.getenv(key)
    ]

    if missing:
        raise ValueError(
            f"Missing database environment variables: {missing}"
        )

    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        database=os.getenv("DB_NAME")
    )

    engine = create_engine(
        database_url,
        pool_pre_ping=True
    )

    return engine


# --------------------------------------------------
# 3. DATASET CONFIGURATION
# --------------------------------------------------

DATASETS = [
    {"file": "departments.csv", "table": "departments"},
    {"file": "doctors.csv", "table": "doctors"},
    {"file": "patients.csv", "table": "patients"},
    {"file": "appointments.csv", "table": "appointments"},
    {"file": "admissions.csv", "table": "admissions"},
    {"file": "billing.csv", "table": "billing"},
    {"file": "lab_reports.csv", "table": "lab_reports"}
]


# --------------------------------------------------
# 4. EXTRACT CSV DATA
# --------------------------------------------------

def extract_data(file_name):

    file_path = RAW_DIR / file_name

    if not file_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {file_path}"
        )

    df = pd.read_csv(file_path)

    print(f"\nReading: {file_name}")
    print(f"Records found: {len(df)}")
    print(f"Columns: {list(df.columns)}")

    return df


# --------------------------------------------------
# 5. TRANSFORM AND CLEAN DATA
# --------------------------------------------------

def transform_data(df, table_name):

    df = df.copy()

    # Clean column names
    df.columns = df.columns.str.strip()

    # Remove duplicate records
    duplicate_count = df.duplicated().sum()

    if duplicate_count > 0:
        print(f"Removing {duplicate_count} duplicate records")
        df = df.drop_duplicates().copy()

    # Date-only columns in PostgreSQL
    date_columns = {
        "patients": ["registration_date"],
        "appointments": ["appointment_date"],
        "admissions": [
            "admission_date",
            "discharge_date"
        ],
        "billing": ["bill_date"]
    }

    # Convert date-only fields
    for column in date_columns.get(table_name, []):

        if column in df.columns:
            df[column] = pd.to_datetime(
                df[column],
                errors="raise"
            ).dt.date

    # Timestamp columns in PostgreSQL
    timestamp_columns = {
        "lab_reports": [
            "sample_collected_at",
            "report_completed_at"
        ]
    }

    # Preserve both date and time
    for column in timestamp_columns.get(table_name, []):

        if column in df.columns:
            df[column] = pd.to_datetime(
                df[column],
                errors="raise"
            )

    # Validate empty dataset
    if df.empty:
        raise ValueError(
            f"{table_name} dataset is empty"
        )

    missing_count = int(df.isnull().sum().sum())

    print(f"Missing values found: {missing_count}")
    print(f"Records after transformation: {len(df)}")

    return df


# --------------------------------------------------
# 6. VALIDATE POSTGRESQL TABLE STRUCTURE
# --------------------------------------------------

def validate_table_structure(connection, table_name, df):

    inspector = inspect(connection)

    if not inspector.has_table(
        table_name,
        schema="public"
    ):
        raise ValueError(
            f"PostgreSQL table does not exist: {table_name}"
        )

    columns = inspector.get_columns(
        table_name,
        schema="public"
    )

    database_columns = {
        column["name"]: column
        for column in columns
    }

    csv_columns = set(df.columns)

    # Check unexpected CSV columns
    unknown_columns = (
        csv_columns - set(database_columns.keys())
    )

    if unknown_columns:
        raise ValueError(
            f"{table_name}: CSV columns not found in database: "
            f"{sorted(unknown_columns)}"
        )

    # Identify primary-key columns
    primary_key_info = inspector.get_pk_constraint(
        table_name,
        schema="public"
    )

    primary_key_columns = set(
        primary_key_info.get("constrained_columns") or []
    )

    # Check required columns
    missing_required = []

    for column_name, column_info in database_columns.items():

        if column_name in csv_columns:
            continue

        is_required = (
            not column_info["nullable"]
            and column_info.get("default") is None
            and column_name not in primary_key_columns
        )

        if is_required:
            missing_required.append(column_name)

    if missing_required:
        raise ValueError(
            f"{table_name}: Required columns missing from CSV: "
            f"{missing_required}"
        )

    # Keep columns in database order
    ordered_columns = [
        column["name"]
        for column in columns
        if column["name"] in csv_columns
    ]

    return df[ordered_columns]


# --------------------------------------------------
# 7. LOAD DATA USING SQLALCHEMY CORE
# --------------------------------------------------

def load_data(connection, df, table_name):

    metadata = MetaData()

    table = Table(
        table_name,
        metadata,
        schema="public",
        autoload_with=connection
    )

    # Convert Pandas missing values (NaN/NaT) to Python None.
    # Convert Pandas Timestamp values to Python datetime.
    clean_df = df.astype(object).where(pd.notna(df), None)

    records = clean_df.to_dict(orient="records")

    if not records:
        raise ValueError(
            f"No records available to load into {table_name}"
        )

    # Bulk insert in batches
    batch_size = 500
    total_loaded = 0

    insert_statement = insert(table)

    for start in range(0, len(records), batch_size):

        batch = records[start:start + batch_size]

        connection.execute(
            insert_statement,
            batch
        )

        total_loaded += len(batch)

    print(
        f"Successfully loaded {total_loaded} records "
        f"into {table_name}"
    )


# --------------------------------------------------
# 8. RUN ETL PIPELINE
# --------------------------------------------------

def run_pipeline(refresh=False):

    print("\nHEALTHCARE ETL PIPELINE STARTED")
    print("=" * 50)

    engine = get_database_engine()

    try:

        # Step 1: Test connection
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        print("PostgreSQL connection successful.")

        # Step 2: Verify all tables
        inspector = inspect(engine)

        for dataset in DATASETS:

            table_name = dataset["table"]

            if not inspector.has_table(
                table_name,
                schema="public"
            ):
                raise ValueError(
                    f"Table missing: {table_name}"
                )

        print("All PostgreSQL tables verified.")

        # Step 3: One transaction for complete ETL
        with engine.begin() as connection:

            if refresh:

                print("\nWARNING: Refresh mode enabled.")

                table_names = ", ".join(
                    f'public."{item["table"]}"'
                    for item in DATASETS
                )

                connection.execute(
                    text(
                        f"TRUNCATE TABLE {table_names} "
                        "RESTART IDENTITY CASCADE"
                    )
                )

                print("Existing target records cleared.")

            else:

                # Prevent accidental duplicate loading
                for dataset in DATASETS:

                    table_name = dataset["table"]

                    count = connection.execute(
                        text(
                            f'SELECT COUNT(*) '
                            f'FROM public."{table_name}"'
                        )
                    ).scalar_one()

                    if count > 0:
                        raise ValueError(
                            f"Table {table_name} already contains "
                            f"{count} records. Loading stopped. "
                            f"Use --refresh only when you intend "
                            f"to replace existing data."
                        )

            # Step 4: Extract, transform, validate and load
            for dataset in DATASETS:

                file_name = dataset["file"]
                table_name = dataset["table"]

                print("\n" + "-" * 50)
                print(f"Loading {file_name}...")

                # Extract
                df = extract_data(file_name)

                # Transform
                df = transform_data(
                    df,
                    table_name
                )

                # Validate
                df = validate_table_structure(
                    connection,
                    table_name,
                    df
                )

                # Load
                load_data(
                    connection,
                    df,
                    table_name
                )

        # Transaction commits automatically here
        print("\n" + "=" * 50)
        print("HEALTHCARE ETL PIPELINE COMPLETED SUCCESSFULLY!")
        print("=" * 50)

    except Exception as error:

        print("\nETL PIPELINE FAILED!")
        print(f"Error: {error}")

        raise

    finally:
        engine.dispose()


# --------------------------------------------------
# 9. MAIN PROGRAM
# --------------------------------------------------

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Healthcare CSV to PostgreSQL ETL"
    )

    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Clear existing target tables before loading"
    )

    args = parser.parse_args()

    try:

        run_pipeline(
            refresh=args.refresh
        )

    except Exception as error:

        print("\nETL PIPELINE FAILED!")
        print(f"Error: {error}")

        sys.exit(1)
