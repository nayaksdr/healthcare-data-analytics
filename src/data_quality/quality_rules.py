
QUALITY_RULES = [
    {
        "table": "patients",
        "name": "Missing Patient ID",
        "description": "Patient ID must not be NULL"
    },
    {
        "table": "patients",
        "name": "Duplicate Patient ID",
        "description": "Patient ID must be unique"
    },
    {
        "table": "appointments",
        "name": "Invalid Patient Reference",
        "description": "Appointment patient must exist"
    },
    {
        "table": "admissions",
        "name": "Invalid Admission Dates",
        "description": "Discharge date cannot be before admission date"
    },
    {
        "table": "admissions",
        "name": "Invalid Patient Reference",
        "description": "Admission patient must exist"
    },
    {
        "table": "billing",
        "name": "Negative Billing Amount",
        "description": "Billing amount cannot be negative"
    },
    {
        "table": "billing",
        "name": "Invalid Patient Reference",
        "description": "Billing patient must exist"
    },
    {
        "table": "lab_reports",
        "name": "Negative Turnaround",
        "description": "Lab turnaround cannot be negative"
    },
    {
        "table": "lab_reports",
        "name": "Invalid Patient Reference",
        "description": "Lab patient must exist"
    }
]