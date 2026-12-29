
import sys
import time
import shutil
import logging
from pathlib import Path
from threading import Lock

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# --------------------------------------------------
# 1. Project configuration
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(BASE_DIR))

from src.load_to_postgres import run_pipeline

AUTO_INCOMING_DIR = BASE_DIR / "data" / "auto_incoming"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REJECTED_DIR = BASE_DIR / "data" / "rejected"
LOG_DIR = BASE_DIR / "logs"

for folder in [
    AUTO_INCOMING_DIR,
    PROCESSED_DIR,
    REJECTED_DIR,
    LOG_DIR
]:
    folder.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# 2. Logging
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(
            LOG_DIR / "folder_watcher.log",
            encoding="utf-8"
        ),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("folder_watcher")


# --------------------------------------------------
# 3. Table mapping
# --------------------------------------------------

TABLE_PREFIXES = {
    "departments": "departments",
    "doctors": "doctors",
    "patients": "patients",
    "appointments": "appointments",
    "admissions": "admissions",
    "billing": "billing",
    "lab_reports": "lab_reports"
}


# --------------------------------------------------
# 4. Track files being processed
# --------------------------------------------------

processing_files = set()
processing_lock = Lock()


# --------------------------------------------------
# 5. Identify destination table
# --------------------------------------------------

def identify_table(file_name):

    name = Path(file_name).name.lower()

    for prefix, table_name in TABLE_PREFIXES.items():

        if name == f"{prefix}.csv":
            return table_name

        if name.startswith(f"{prefix}_"):
            return table_name

    raise ValueError(
        f"Cannot identify destination table from filename: {name}"
    )


# --------------------------------------------------
# 6. Wait until file copying is complete
# --------------------------------------------------

def wait_until_file_is_ready(file_path, attempts=15):

    previous_size = -1
    stable_count = 0

    for _ in range(attempts):

        if not file_path.exists():
            time.sleep(1)
            continue

        current_size = file_path.stat().st_size

        if current_size > 0 and current_size == previous_size:
            stable_count += 1
        else:
            stable_count = 0

        if stable_count >= 2:
            return True

        previous_size = current_size
        time.sleep(1)

    return False


# --------------------------------------------------
# 7. Process one CSV file
# --------------------------------------------------

def process_csv(file_path):

    file_path = Path(file_path)

    with processing_lock:
        if file_path in processing_files:
            return

        processing_files.add(file_path)

    try:

        logger.info(f"New CSV detected: {file_path.name}")

        if not wait_until_file_is_ready(file_path):
            raise TimeoutError("CSV file was not completely copied.")

        table_name = identify_table(file_path.name)

        logger.info(f"Target table: {table_name}")

        # Execute existing ETL pipeline
        result = run_pipeline(
            input_files={
                table_name: file_path
            }
        )

        # Move successful file
        destination = PROCESSED_DIR / file_path.name

        if destination.exists():
            destination = (
                PROCESSED_DIR /
                f"{file_path.stem}_{int(time.time())}{file_path.suffix}"
            )

        shutil.move(str(file_path), str(destination))

        logger.info(
            f"ETL SUCCESS: {file_path.name} | Result: {result}"
        )

    except Exception as error:

        logger.exception(
            f"ETL FAILED: {file_path.name} | {error}"
        )

        if file_path.exists():

            destination = REJECTED_DIR / file_path.name

            if destination.exists():
                destination = (
                    REJECTED_DIR /
                    f"{file_path.stem}_{int(time.time())}{file_path.suffix}"
                )

            shutil.move(str(file_path), str(destination))

    finally:

        with processing_lock:
            processing_files.discard(file_path)


# --------------------------------------------------
# 8. Watchdog event handler
# --------------------------------------------------

class CSVHandler(FileSystemEventHandler):

    def on_created(self, event):

        if event.is_directory:
            return

        file_path = Path(event.src_path)

        if file_path.suffix.lower() == ".csv":
            process_csv(file_path)

    def on_moved(self, event):

        if event.is_directory:
            return

        file_path = Path(event.dest_path)

        if file_path.suffix.lower() == ".csv":
            process_csv(file_path)


# --------------------------------------------------
# 9. Start watcher
# --------------------------------------------------

def start_watcher():

    logger.info("=" * 60)
    logger.info("HEALTHCARE AUTOMATIC CSV WATCHER STARTED")
    logger.info(f"Monitoring: {AUTO_INCOMING_DIR}")
    logger.info("=" * 60)

    # Process CSV files already present at startup
    for file_path in AUTO_INCOMING_DIR.glob("*.csv"):
        process_csv(file_path)

    event_handler = CSVHandler()

    observer = Observer()

    observer.schedule(
        event_handler,
        str(AUTO_INCOMING_DIR),
        recursive=False
    )

    observer.start()

    try:

        while True:
            time.sleep(1)

    except KeyboardInterrupt:

        logger.info("Stopping folder watcher...")

        observer.stop()

    observer.join()

    logger.info("Folder watcher stopped.")


if __name__ == "__main__":
    start_watcher()
