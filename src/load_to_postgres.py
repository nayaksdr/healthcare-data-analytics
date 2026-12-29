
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

import csv
import logging
import time

from datetime import datetime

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
# ETL LOGGING AND MONITORING CONFIGURATION
# --------------------------------------------------

LOG_DIR = BASE_DIR / "logs"
REPORT_DIR = BASE_DIR / "reports"

LOG_FILE = LOG_DIR / "etl_pipeline.log"
REPORT_FILE = REPORT_DIR / "etl_execution_report.csv"

LOG_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def get_etl_logger():

    logger = logging.getLogger("healthcare_etl")
    logger.setLevel(logging.INFO)

    if not logger.handlers:

        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s"
        )

        file_handler = logging.FileHandler(
            LOG_FILE,
            encoding="utf-8"
        )

        console_handler = logging.StreamHandler()

        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    return logger


logger = get_etl_logger()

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

    # Step 1: Validate empty dataset FIRST
    if df is None or df.empty:
        raise ValueError(
            f"{table_name} dataset is empty"
        )

    df = df.copy()

    # Step 2: Clean column names
    df.columns = df.columns.str.strip()

    # Step 3: Remove duplicate records
    duplicate_count = df.duplicated().sum()

    if duplicate_count > 0:
        print(
            f"Removing {duplicate_count} duplicate records"
        )

        df = df.drop_duplicates().copy()

    # Step 4: Convert date-only columns
    date_columns = {
        "patients": ["registration_date"],
        "appointments": ["appointment_date"],
        "admissions": [
            "admission_date",
            "discharge_date"
        ],
        "billing": ["bill_date"]
    }

    for column in date_columns.get(table_name, []):

        if column in df.columns:

            df[column] = pd.to_datetime(
                df[column],
                errors="raise"
            ).dt.date

    # Step 5: Convert timestamp columns
    timestamp_columns = {
        "lab_reports": [
            "sample_collected_at",
            "report_completed_at"
        ]
    }

    for column in timestamp_columns.get(table_name, []):

        if column in df.columns:

            df[column] = pd.to_datetime(
                df[column],
                errors="raise"
            )

    # Step 6: Count missing values
    missing_count = int(
        df.isnull().sum().sum()
    )

    print(
        f"Missing values found: {missing_count}"
    )

    print(
        f"Records after transformation: {len(df)}"
    )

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
    
    logger.info(
        "Successfully loaded %s records into %s",
        total_loaded,
        table_name
    )
    
    return total_loaded


# --------------------------------------------------
# 8. RUN ETL PIPELINE
# --------------------------------------------------


# --------------------------------------------------
# RUN ETL PIPELINE WITH MONITORING
# --------------------------------------------------

def run_pipeline(refresh=False):

    start_time = time.perf_counter()
    run_timestamp = datetime.now().astimezone().isoformat()

    records_extracted = 0
    records_transformed = 0
    attempted_loaded = 0
    current_records = 0

    status = "FAILED"
    error_message = ""

    engine = None

    logger.info("=" * 60)
    logger.info("HEALTHCARE ETL PIPELINE STARTED")
    logger.info("Refresh mode: %s", refresh)

    try:

        # Step 1: Database connection
        engine = get_database_engine()

        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        logger.info("PostgreSQL connection successful.")

        # Step 2: Verify all target tables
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

        logger.info("All PostgreSQL tables verified.")

        # Step 3: Execute one atomic transaction
        with engine.begin() as connection:

            if refresh:

                logger.warning(
                    "Refresh mode enabled. Existing records will be cleared."
                )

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

            else:

                # Protect existing database records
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
                            "Use refresh only when replacement is intended."
                        )

            # Step 4: Process all datasets
            for dataset in DATASETS:

                file_name = dataset["file"]
                table_name = dataset["table"]

                current_records = 0

                logger.info(
                    "Processing dataset: %s",
                    file_name
                )

                # EXTRACT
                df = extract_data(file_name)

                extracted_count = len(df)
                records_extracted += extracted_count

                current_records = extracted_count

                logger.info(
                    "Extracted %s records from %s",
                    extracted_count,
                    file_name
                )

                # TRANSFORM
                df = transform_data(
                    df,
                    table_name
                )

                transformed_count = len(df)
                records_transformed += transformed_count

                current_records = transformed_count

                logger.info(
                    "Transformed %s records for %s",
                    transformed_count,
                    table_name
                )

                # VALIDATE
                df = validate_table_structure(
                    connection,
                    table_name,
                    df
                )

                # LOAD
                loaded_count = load_data(
                    connection,
                    df,
                    table_name
                )

                attempted_loaded += loaded_count

                logger.info(
                    "Loaded %s records into %s",
                    loaded_count,
                    table_name
                )

                current_records = 0

        # Transaction committed successfully
        status = "SUCCESS"

        logger.info(
            "HEALTHCARE ETL PIPELINE COMPLETED SUCCESSFULLY"
        )

    except Exception as error:

        error_message = str(error)

        logger.exception(
            "ETL PIPELINE FAILED: %s",
            error_message
        )

    finally:

        if engine is not None:
            engine.dispose()

        duration = round(
            time.perf_counter() - start_time,
            2
        )

        # If the transaction fails, none of its inserts are committed.
        if status == "SUCCESS":
            records_loaded = attempted_loaded
            failed_records = 0
        else:
            records_loaded = 0
            failed_records = (
                attempted_loaded + current_records
            )

        report = {
            "run_timestamp": run_timestamp,
            "status": status,
            "duration_seconds": duration,
            "records_extracted": records_extracted,
            "records_transformed": records_transformed,
            "records_loaded": records_loaded,
            "failed_records": failed_records,
            "refresh_mode": refresh,
            "error_message": error_message
        }

        write_execution_report(report)

        logger.info("ETL EXECUTION SUMMARY")
        logger.info("Status: %s", status)
        logger.info("Records extracted: %s", records_extracted)
        logger.info("Records transformed: %s", records_transformed)
        logger.info("Records committed: %s", records_loaded)
        logger.info("Failed/rolled-back records: %s", failed_records)
        logger.info("Execution duration: %s seconds", duration)

        logger.info("=" * 60)

    if status == "FAILED":
        raise RuntimeError(
            f"ETL pipeline failed: {error_message}"
        )

    return report

# --------------------------------------------------
# WRITE ETL EXECUTION REPORT
# --------------------------------------------------

def write_execution_report(report):

    fieldnames = [
        "run_timestamp",
        "status",
        "duration_seconds",
        "records_extracted",
        "records_transformed",
        "records_loaded",
        "failed_records",
        "refresh_mode",
        "error_message"
    ]

    file_exists = REPORT_FILE.exists()

    with open(
        REPORT_FILE,
        mode="a",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        if not file_exists or REPORT_FILE.stat().st_size == 0:
            writer.writeheader()

        writer.writerow(report)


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
