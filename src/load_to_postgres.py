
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
    Table
)
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine.url import URL


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
INCOMING_DIR = BASE_DIR / "data" / "incoming"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REJECTED_DIR = BASE_DIR / "data" / "rejected"

for directory in [
    RAW_DIR,
    INCOMING_DIR,
    PROCESSED_DIR,
    REJECTED_DIR
]:
    directory.mkdir(parents=True, exist_ok=True)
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

def extract_data(file_path):

    file_path = Path(file_path)

    # Preserve backward compatibility with existing tests
    if not file_path.is_absolute():
        file_path = RAW_DIR / file_path

    if not file_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {file_path}"
        )

    if file_path.suffix.lower() != ".csv":
        raise ValueError("Only CSV files are supported.")

    df = pd.read_csv(file_path)

    print(f"\nReading: {file_path.name}")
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

    # Discover the table's primary key
    inspector = inspect(connection)

    pk_info = inspector.get_pk_constraint(
        table_name,
        schema="public"
    )

    pk_columns = pk_info.get("constrained_columns") or []

    if len(pk_columns) != 1:
        raise ValueError(
            f"{table_name}: Expected one primary-key column, "
            f"found {pk_columns}"
        )

    primary_key = pk_columns[0]

    if primary_key not in df.columns:
        raise ValueError(
            f"{table_name}: Primary-key column "
            f"'{primary_key}' is missing from CSV"
        )

    # Remove duplicate primary keys within this input batch.
    # Keep the last occurrence.
    original_count = len(df)

    df = df.drop_duplicates(
        subset=[primary_key],
        keep="last"
    ).copy()

    duplicate_pk_count = original_count - len(df)

    if duplicate_pk_count:
        logger.warning(
            "%s: Removed %s duplicate primary-key rows from CSV",
            table_name,
            duplicate_pk_count
        )

    # Convert NaN/NaT values to None
    clean_df = df.astype(object).where(
        pd.notna(df),
        None
    )

    records = clean_df.to_dict(orient="records")

    if not records:
        raise ValueError(
            f"No records available to load into {table_name}"
        )

    batch_size = 500
    inserted_count = 0

    for start in range(0, len(records), batch_size):

        batch = records[start:start + batch_size]

        statement = pg_insert(table).values(batch)

        statement = statement.on_conflict_do_nothing(
            index_elements=[table.c[primary_key]]
        )

        result = connection.execute(statement)

        inserted_count += max(result.rowcount or 0, 0)

    skipped_count = original_count - inserted_count

    logger.info(
        "%s | Inserted: %s | Skipped: %s",
        table_name,
        inserted_count,
        skipped_count
    )

    print(
        f"{table_name}: Inserted={inserted_count}, "
        f"Skipped={skipped_count}"
    )

    return {
        "inserted": inserted_count,
        "skipped": skipped_count
    }

# --------------------------------------------------
# 8. RUN ETL PIPELINE
# --------------------------------------------------

def run_pipeline(refresh=False, input_files=None):

    start_time = time.perf_counter()
    run_timestamp = datetime.now().astimezone().isoformat()

    records_extracted = 0
    records_transformed = 0
    records_inserted = 0
    records_skipped = 0

    status = "FAILED"
    error_message = ""
    engine = None

    logger.info("=" * 60)
    logger.info("HEALTHCARE ETL PIPELINE STARTED")
    logger.info("Refresh mode: %s", refresh)

    try:

        # Never allow destructive refresh for uploaded files
        if refresh and input_files:
            raise ValueError(
                "Refresh mode is not allowed for uploaded files."
            )

        # Select datasets
        if input_files is None:

            selected_datasets = DATASETS.copy()

        else:

            valid_tables = {
                item["table"] for item in DATASETS
            }

            unknown_tables = (
                set(input_files.keys()) - valid_tables
            )

            if unknown_tables:
                raise ValueError(
                    f"Unknown target tables: {unknown_tables}"
                )

            selected_datasets = [
                {
                    "file": Path(input_files[item["table"]]).name,
                    "table": item["table"],
                    "source": Path(input_files[item["table"]])
                }
                for item in DATASETS
                if item["table"] in input_files
            ]

            if not selected_datasets:
                raise ValueError(
                    "No valid datasets supplied."
                )

        engine = get_database_engine()

        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        logger.info("PostgreSQL connection successful.")

        inspector = inspect(engine)

        for dataset in selected_datasets:

            table_name = dataset["table"]

            if not inspector.has_table(
                table_name,
                schema="public"
            ):
                raise ValueError(
                    f"Table missing: {table_name}"
                )

        logger.info("Target PostgreSQL tables verified.")

        # All selected datasets load in one transaction
        with engine.begin() as connection:

            if refresh:

                logger.warning(
                    "REFRESH ENABLED: Existing records will be deleted."
                )

                table_names = ", ".join(
                    f'public."{item["table"]}"'
                    for item in selected_datasets
                )

                connection.execute(
                    text(
                        f"TRUNCATE TABLE {table_names} "
                        "RESTART IDENTITY CASCADE"
                    )
                )

            for dataset in selected_datasets:

                file_name = dataset["file"]
                table_name = dataset["table"]

                logger.info(
                    "Processing %s for table %s",
                    file_name,
                    table_name
                )

                # EXTRACT
                source_path = dataset.get(
                    "source",
                    RAW_DIR / file_name
                )

                df = extract_data(source_path)

                records_extracted += len(df)

                # TRANSFORM
                df = transform_data(
                    df,
                    table_name
                )

                records_transformed += len(df)

                # VALIDATE
                df = validate_table_structure(
                    connection,
                    table_name,
                    df
                )

                # INCREMENTAL LOAD
                result = load_data(
                    connection,
                    df,
                    table_name
                )

                records_inserted += result["inserted"]
                records_skipped += result["skipped"]

                logger.info(
                    "%s | Inserted: %s | Skipped: %s",
                    table_name,
                    result["inserted"],
                    result["skipped"]
                )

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

        if status == "SUCCESS":
            records_loaded = records_inserted
            failed_records = 0
        else:
            records_loaded = 0
            failed_records = records_transformed

        report = {
            "run_timestamp": run_timestamp,
            "status": status,
            "duration_seconds": duration,
            "records_extracted": records_extracted,
            "records_transformed": records_transformed,
            "records_loaded": records_loaded,
            "skipped_records": records_skipped,
            "failed_records": failed_records,
            "refresh_mode": refresh,
            "error_message": error_message
        }

        write_execution_report(report)

        logger.info("ETL EXECUTION SUMMARY")
        logger.info("Status: %s", status)
        logger.info("Records extracted: %s", records_extracted)
        logger.info("Records transformed: %s", records_transformed)
        logger.info("Records inserted: %s", records_loaded)
        logger.info("Records skipped: %s", records_skipped)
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
    "skipped_records",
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
