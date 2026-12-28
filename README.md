
# Healthcare Data Analytics Project

## Project Overview

Healthcare Data Analytics System is an
industry-style data analysis project.

The project analyzes hospital operational
data using Python, SQL, PostgreSQL and Power BI.

## Business Domain

Healthcare / Hospital Management

## Technology Stack

- Python
- Pandas
- NumPy
- PostgreSQL
- SQL
- Matplotlib
- Seaborn
- Power BI
- AWS

## Project Modules

1. Department Management
2. Doctor Management
3. Patient Management
4. Appointment Analysis
5. Hospital Admissions
6. Billing Analysis
7. Laboratory Analysis

## Project Structure

- data/raw: Raw hospital datasets
- data/processed: Processed datasets
- src: Python scripts
- sql: SQL scripts
- notebooks: Jupyter notebooks
- reports: Analytics reports
- logs: Execution logs
- tests: Testing scripts
- dashboard: Power BI reports

## Installation

Create virtual environment:

python -m venv venv

Activate:

venv\Scripts\activate

Install libraries:

pip install -r requirements.txt

## Generate Datasets

python src/generate_data.py

## Validate Datasets

python src/validate_data.py

## Database

PostgreSQL database:

hospital_analytics

## Important KPIs

- Total Patient Visits
- Appointment Completion Rate
- Patient No-show Rate
- Average Waiting Time
- Bed Occupancy Rate
- Hospital Revenue
- Laboratory Turnaround Time

## Project Objective

To analyze hospital operational data
and provide meaningful business insights
for hospital management.

## Data Privacy

All datasets are synthetic and created
for educational purposes only.

# Healthcare Data Analytics Project

**Hospital Operations | Patient Analytics | Appointment Analytics | Financial Analytics | Laboratory Analytics**

An end-to-end Healthcare Data Analytics project built using Python, PostgreSQL, SQL, Pandas, Streamlit and Plotly. The project simulates hospital operational data, processes it through an ETL pipeline, stores it in a relational database, and presents business insights through an interactive analytics dashboard.

## 1. Project Overview

The objective of this project is to build a healthcare analytics solution that helps hospital management understand operational performance, patient activity, appointment efficiency, admissions, laboratory operations and financial performance.

The project uses synthetic hospital data to simulate real-world healthcare analytics scenarios.

## 2. Business Problems

The analytics solution focuses on the following business questions:

- How many patients are registered in the hospital?
- How many appointments are scheduled and completed?
- What is the appointment completion rate?
- Which departments have the highest admissions?
- What is the average hospital length of stay?
- What is the hospital's total billed amount?
- How does monthly billing performance change?
- How many laboratory reports are completed or pending?
- Are there missing, duplicate or invalid records in the database?

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data generation and processing |
| Pandas | Data cleaning and transformation |
| PostgreSQL | Relational database |
| SQLAlchemy | Database connectivity and ETL |
| SQL | Data analysis and validation |
| Streamlit | Interactive dashboard |
| Plotly | Data visualization |
| Pytest | Automated testing – upcoming phase |
| Git | Version control |
| GitHub | Source code management |

## 4. Project Architecture

```text
Synthetic Healthcare Data
          |
          v
   Python Data Generation
          |
          v
     Raw CSV Datasets
          |
          v
       ETL Pipeline
          |
          v
  Data Cleaning and Validation
          |
          v
      PostgreSQL
          |
          v
      SQL Analytics
          |
          v
    Streamlit Dashboard
          |
          v
      Business Insights
```

## 5. Database Design

The PostgreSQL database is named:

`hospital_analytics`

It contains seven main tables:

| Table | Description |
|---|---|
| departments | Hospital department information |
| doctors | Doctor information |
| patients | Patient registration records |
| appointments | Appointment records |
| admissions | Patient admission records |
| billing | Hospital billing records |
| lab_reports | Laboratory test and report records |

## 6. Dataset Summary

The synthetic dataset currently contains:

| Dataset | Records |
|---|---:|
| Departments | 8 |
| Doctors | 12 |
| Patients | 1,000 |
| Appointments | 5,000 |
| Admissions | 800 |
| Billing | 4,000 |
| Lab Reports | 3,000 |
| **Total** | **13,820** |

These are simulated records, not real patient records.

## 7. Interactive Dashboard

The Streamlit dashboard contains six analytics pages.

### 1. Patient Analytics
- Total registered patients
- Patient records
- Patient report download

### 2. Appointment Analytics
- Total appointments
- Appointment status distribution
- Completion rate

### 3. Admission Analytics
- Department-wise admissions
- Average hospital stay
- Admission report

### 4. Financial Analytics
- Total billed amount
- Average bill amount
- Monthly billing trends

### 5. Laboratory Analytics
- Total lab reports
- Report status distribution
- Average turnaround time

### 6. Data Quality
- Missing patient IDs
- Duplicate patient IDs
- Invalid admission dates
- Negative billing amounts
- Negative laboratory turnaround times

## 8. Automated Data Quality Framework

The next development phase adds automated database validation.

Planned checks include:

- Missing values
- Duplicate records
- Invalid date ranges
- Foreign-key validation
- Negative billing values
- Invalid laboratory turnaround times
- Data quality scoring
- CSV quality reports

Current Phase 4 implementation is being developed and tested.

## 9. Project Folder Structure

```text
healthcare-data-analytics/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── src/
│   ├── __init__.py
│   ├── generate_data.py
│   ├── validate_data.py
│   ├── load_to_postgres.py
│   └── data_quality/
│       ├── __init__.py
│       ├── quality_rules.py
│       └── quality_checks.py
│
├── sql/
│   └── schema.sql
│
├── notebooks/
│
├── reports/
│
├── logs/
│
├── tests/
│
├── dashboard/
│   ├── app.py
│   ├── db_connection.py
│   ├── common.py
│   └── pages/
│       ├── 1_Patient_Analytics.py
│       ├── 2_Appointment_Analytics.py
│       ├── 3_Admission_Analytics.py
│       ├── 4_Financial_Analytics.py
│       ├── 5_Lab_Analytics.py
│       └── 6_Data_Quality.py
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 10. Local Installation and Setup

### Prerequisites

- Python 3.12 or compatible version
- PostgreSQL
- Visual Studio Code
- Git

### Step 1: Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd healthcare-data-analytics
```

### Step 2: Create virtual environment

```bash
python -m venv venv
```

Activate on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a `.env` file in the project root.

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=hospital_analytics
DB_USER=postgres
DB_PASSWORD=your_postgres_password
```

Use your own local PostgreSQL credentials. Never commit `.env`.

### Step 5: Generate synthetic data

```bash
python src/generate_data.py
```

### Step 6: Create the PostgreSQL database

Create a database named:

```sql
CREATE DATABASE hospital_analytics;
```

Run the project's database schema setup if tables have not already been created.

### Step 7: Load data into PostgreSQL

```bash
python src/load_to_postgres.py
```

### Step 8: Run the Streamlit dashboard

```bash
streamlit run dashboard/app.py
```

Open the local URL displayed in your terminal.

### Step 9: Run data quality checks

After implementing the Phase 4 files:

```bash
python -m src.data_quality.quality_checks
```

## 11. Development Roadmap

| Phase | Description | Status |
|---|---|---|
| Phase 1 | Data generation | Completed |
| Phase 2 | PostgreSQL and ETL | Completed |
| Phase 3 | Six-page analytics dashboard | Completed |
| Phase 4 | Automated data quality framework | In progress |
| Phase 5 | Pytest testing framework | Planned |
| Phase 6 | Automated PDF and CSV reporting | Planned |
| Phase 7 | Apache Airflow orchestration | Planned |
| Phase 8 | Data Lake and Bronze/Silver/Gold layers | Planned |
| Phase 9 | GitHub Actions CI/CD and deployment | Planned |

## 12. Business Value

This project demonstrates how a hospital can use data analytics to:

- Monitor hospital operations.
- Measure appointment efficiency.
- Understand patient admission trends.
- Track billing performance.
- Monitor laboratory turnaround time.
- Identify data quality issues.
- Support management decisions using analytical reports.

## 13. Future Enhancements

- Automated ETL scheduling.
- Advanced SQL analytical queries.
- Data quality monitoring.
- Automated testing.
- Data Lake architecture.
- CI/CD pipeline.
- Cloud deployment when infrastructure is available.

## 14. Author

**Healthcare Data Analytics – End-to-End Data Engineering and Analytics Project**

**Purpose:** Practical industry-oriented learning and portfolio development.

**Note:** All healthcare records used in this project are synthetic and intended for educational and demonstration purposes only.