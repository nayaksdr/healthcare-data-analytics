-- count a number of patients

SELECT COUNT(*) AS total_patients
FROM patients;

-- Check total appointment patient as acending or decending statue wise in all patient data 
SELECT
    status,
    COUNT(*) AS total_appointments
FROM appointments
GROUP BY status
ORDER BY total_appointments DESC;

-- Check month wise appointment patient 
SELECT
    DATE_TRUNC('month', appointment_date)::date AS month,
    COUNT(*) AS total_appointments
FROM appointments
GROUP BY 1
ORDER BY 1;

-- Check all patient here admission as per deparment wise using join table as department_name
SELECT
    d.department_name,
    COUNT(a.admission_id) AS total_admissions
FROM admissions a
JOIN departments d
    ON a.department_id = d.department_id
GROUP BY d.department_name
ORDER BY total_admissions DESC;

-- Month wise revenue check 
SELECT
    DATE_TRUNC('month', bill_date)::date AS month,
    SUM(amount_inr) AS total_revenue
FROM billing
GROUP BY 1
ORDER BY 1;

-- lab report status 
SELECT
    report_status,
    COUNT(*) AS total_reports
FROM lab_reports
GROUP BY report_status
ORDER BY total_reports DESC;

-- check duplicate patient 
SELECT
    patient_id,
    COUNT(*) AS duplicate_count
FROM patients
GROUP BY patient_id
HAVING COUNT(*) > 1;

-- Check mssing patient id 
SELECT COUNT(*) AS missing_patient_ids
FROM patients
WHERE patient_id IS NULL;

-- Check invlid addmission date 
SELECT *
FROM admissions
WHERE discharge_date < admission_date;

-- Check negetive billing amount 
SELECT *
FROM billing
WHERE amount_inr < 0;

-- Invalid lab turnaround time 
SELECT *
FROM lab_reports
WHERE turnaround_minutes < 0;

-- Missing appointment date
SELECT COUNT(*) AS missing_appointment_dates
FROM appointments
WHERE appointment_date IS NULL;

-- Invalid patient ref 
SELECT a.*
FROM appointments a
LEFT JOIN patients p
    ON a.patient_id = p.patient_id
WHERE p.patient_id IS NULL;

