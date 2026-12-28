
-- =====================================
-- HEALTHCARE DATA ANALYTICS PROJECT
-- PostgreSQL Database Schema
-- =====================================

-- 1. Departments Table

CREATE TABLE IF NOT EXISTS departments (

    department_id INTEGER PRIMARY KEY,

    department_name VARCHAR(100) NOT NULL UNIQUE

);

-- 2. Doctors Table

CREATE TABLE IF NOT EXISTS doctors (

    doctor_id INTEGER PRIMARY KEY,

    doctor_name VARCHAR(100) NOT NULL,

    department_id INTEGER NOT NULL,

    FOREIGN KEY (department_id)
    REFERENCES departments(department_id)

);

-- 3. Patients Table

CREATE TABLE IF NOT EXISTS patients (

    patient_id INTEGER PRIMARY KEY,

    age INTEGER CHECK (age BETWEEN 0 AND 120),

    gender VARCHAR(20),

    city VARCHAR(100),

    registration_date TIMESTAMP

);

-- 4. Appointments Table

CREATE TABLE IF NOT EXISTS appointments (

    appointment_id INTEGER PRIMARY KEY,

    patient_id INTEGER NOT NULL,

    doctor_id INTEGER NOT NULL,

    department_id INTEGER NOT NULL,

    appointment_date TIMESTAMP,

    waiting_time_minutes INTEGER
        CHECK (waiting_time_minutes >= 0),

    status VARCHAR(30) NOT NULL,

    consultation_fee NUMERIC(10,2),

    FOREIGN KEY (patient_id)
    REFERENCES patients(patient_id),

    FOREIGN KEY (doctor_id)
    REFERENCES doctors(doctor_id),

    FOREIGN KEY (department_id)
    REFERENCES departments(department_id),

    CHECK (
        status IN ('Completed', 'Cancelled', 'No-show')
    )

);

-- 5. Admissions Table

CREATE TABLE IF NOT EXISTS admissions (

    admission_id INTEGER PRIMARY KEY,

    patient_id INTEGER NOT NULL,

    department_id INTEGER NOT NULL,

    admission_date DATE,

    discharge_date DATE,

    length_of_stay_days INTEGER,

    admission_type VARCHAR(30),

    FOREIGN KEY (patient_id)
    REFERENCES patients(patient_id),

    FOREIGN KEY (department_id)
    REFERENCES departments(department_id)

);

-- 6. Billing Table

CREATE TABLE IF NOT EXISTS billing (

    bill_id INTEGER PRIMARY KEY,

    patient_id INTEGER NOT NULL,

    bill_date TIMESTAMP,

    amount_inr NUMERIC(12,2),

    payment_status VARCHAR(30),

    payment_mode VARCHAR(30),

    FOREIGN KEY (patient_id)
    REFERENCES patients(patient_id)

);

-- 7. Laboratory Reports Table

CREATE TABLE IF NOT EXISTS lab_reports (

    lab_report_id INTEGER PRIMARY KEY,

    patient_id INTEGER NOT NULL,

    test_type VARCHAR(100),

    sample_collected_at TIMESTAMP,

    report_completed_at TIMESTAMP,

    turnaround_minutes INTEGER,

    report_status VARCHAR(30),

    FOREIGN KEY (patient_id)
    REFERENCES patients(patient_id)

);

-- =====================================
-- INDEXES FOR BETTER QUERY PERFORMANCE
-- =====================================

CREATE INDEX IF NOT EXISTS idx_appointment_date
ON appointments(appointment_date);

CREATE INDEX IF NOT EXISTS idx_appointment_department
ON appointments(department_id);

CREATE INDEX IF NOT EXISTS idx_billing_date
ON billing(bill_date);

CREATE INDEX IF NOT EXISTS idx_admission_date
ON admissions(admission_date);

CREATE INDEX IF NOT EXISTS idx_lab_patient
ON lab_reports(patient_id);

-- =====================================
-- DATABASE CREATION COMPLETED
-- =====================================

SELECT 'Healthcare Database Created Successfully'
AS message;