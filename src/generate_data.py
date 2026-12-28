import pandas as pd
import numpy as np
from pathlib import Path

# --------------------------------
# 1. Project directory
# --------------------------------


BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "data" / "raw"

RAW_DIR.mkdir(parents=True, exist_ok=True)

# Fixed random seed for reproducibility
np.random.seed(42)

# --------------------------------
# 2. Generate Departments
# --------------------------------

def generate_departments():
    departments = {
        "department_id": range(1,9),
        "department_name":[
            "Cardiology",
            "Orthopedics",
            "Neurology",
            "Pediatrics",
            "General Medicine",
            "Gynecology",
            "Emergency",
            "Dermatology"
        ]
    }
    
    df = pd.DataFrame(departments)
    
    df.to_csv(RAW_DIR/"departments.csv", index=False)
    
    print("Departments dataset generated.")
    
    return df

# --------------------------------
# 3. Generate Doctors
# --------------------------------

def generate_doctors():
    
    doctors = {
        "doctor_id": range(101,113),
        "doctor_name":[
            "Dr. Amit",
            "Dr. Rahul",
            "Dr. Priya",
            "Dr. Sneha",
            "Dr. Neha",
            "Dr. Kiran",
            "Dr. Manish",
            "Dr. Vijay",
            "Dr. Tushar",
            "Dr. Deepak",
            "Dr. Anjali",
            "Dr. Suresh"
        ],
        "department_id":[
             1, 1, 2, 2, 3, 3,
            4, 5, 6, 7, 8, 5
        ]
    }
    
    df = pd.DataFrame(doctors)
    df.to_csv(RAW_DIR/ "doctors.csv",index=False)
    
    print("Doctors dataset generated.")
    
    return df

# --------------------------------
# 4. Generate Patients
# --------------------------------

def generate_patients(total=1000):
    
    patients = {
        "patient_id": range(1,total + 1),
        "age": np.random.randint(
            1,91,total
        ),
        "gender":np.random.choice(
            ["Male","Female","Other"],
            total,
            p=[0.48, 0.48, 0.04]
        ),
        "city": np.random.choice([
            "Pune",
            "Mumbai",
            "Nashik",
            "Nagpur",
            "Satara",
            "PCMC"
        ],
        total
        ),
        
        "registration_date": pd.date_range(
            start="2025-01-01",
            periods=total,
            freq="h"
        )
                                
    }
    
    df=pd.DataFrame(patients)
    
    df.to_csv(RAW_DIR/"patients.csv",index=False)
    
    print("Patients dataset generated.")
    
    return df

# --------------------------------
# 5. Generate Appointments
# --------------------------------

def generate_appointments(total=5000):
    
    statuses = [
        "Completed",
        "Cancelled",
        "No-show"
    ]
    
    appointments = {
        "appointment_id": range(1,total+1),
        "patient_id": np.random.randint(
            1,1001,total
        ),        
        "doctor_id":np.random.randint(
            101,113,total
        ),
        "department_id":np.random.randint(1,9,total
        ),
        "appointment_date":pd.to_datetime(np.random.choice(
            pd.date_range( "2025-01-01",
                    "2025-12-31"),
            total
        )),
        "waiting_time_minutes":np.random.randint(5,91,total),
        "status":np.random.choice(
            statuses,
            total,
            p=[0.80, 0.10, 0.10]
        ),
        "consultation_fee":np.random.choice(
            [500, 700, 900, 1200],
            total
        )
    }

        
    df= pd.DataFrame(appointments)  
    # No-show and cancelled appointments
    # do not have a completed consultation fee.
     
    df.loc[
        df["status"]!= "Completed",
        "consultation_fee"
    ] = 0
    
    df.to_csv(
        RAW_DIR/ "appointments.csv",index=False
    )
    
    print("Appointments dataset generated.")
    
    return df

# --------------------------------
# 6. Generate Admissions
# --------------------------------


def generate_admissions(total=800):

    # Generate admission dates
    available_dates = pd.date_range(
        start="2025-01-01",
        end="2025-12-20",
        freq="D"
    )

    admission_dates = pd.to_datetime(
        np.random.choice(
            available_dates,
            size=total,
            replace=True
        )
    )

    # Generate length of stay
    length_of_stay = np.random.randint(
        1,
        15,
        size=total
    )

    # Calculate discharge dates
    discharge_dates = (
        admission_dates
        + pd.to_timedelta(
            length_of_stay,
            unit="D"
        )
    )

    # Generate admission dataset
    admissions = {

        "admission_id": np.arange(
            1,
            total + 1
        ),

        "patient_id": np.random.randint(
            1,
            1001,
            size=total
        ),

        "department_id": np.random.randint(
            1,
            9,
            size=total
        ),

        "admission_date": admission_dates,

        "discharge_date": discharge_dates,

        "length_of_stay_days": length_of_stay,

        "admission_type": np.random.choice(
            ["Planned", "Emergency"],
            size=total
        )
    }

    # Create DataFrame
    df = pd.DataFrame(admissions)

    # Validate row count
    print("Admissions records:", len(df))

    # Save CSV file
    df.to_csv(
        RAW_DIR / "admissions.csv",
        index=False
    )

    print("Admissions dataset generated.")
    
    return df


# --------------------------------
# 7. Generate Billing
# --------------------------------

def generate_billing(total=4000):

    billing = {

        "bill_id": range(
            1,
            total + 1
        ),

        "patient_id": np.random.randint(
            1,
            1001,
            size=total
        ),

        "bill_date": pd.date_range(
            start="2025-01-01",
            periods=total,
            freq="2h"
        ),

        "amount_inr": np.random.choice(
            [500, 800, 1200, 1800, 2500, 5000, 7500],
            size=total
        ),

        "payment_status": np.random.choice(
            ["Paid", "Pending", "Partially paid"],
            size=total,
            p=[0.78, 0.15, 0.07]
        ),

        "payment_mode": np.random.choice(
            ["Cash", "Card", "UPI", "Insurance"],
            size=total
        )
    }

    # Create DataFrame
    df = pd.DataFrame(billing)

    # Save CSV
    df.to_csv(
        RAW_DIR / "billing.csv",
        index=False
    )

    print("Billing dataset generated.")

    # Return DataFrame
    return df
    
# --------------------------------
# 8. Generate Laboratory Reports
# --------------------------------

def generate_lab_reports(total=3000):
    
    test_types=[
        "CBC",
        "Blood Glucose",
        "Lipid Profile",
        "Liver Function",
        "X-Ray",
        "Urine Routine"
    ]
    
def generate_lab_reports(total=3000):       
    test_types = [
            "CBC",
            "Blood Glucose",
            "Lipid Profile",
            "Liver Function",
            "X-Ray",
            "Urine Routine"
            ]
    sample_time = pd.to_datetime(
        np.random.choice(
            pd.date_range(
                
                    "2025-01-01",
                    "2025-12-31"
                    ),
                total
                )
            )
    turnaround = np.random.randint(
            25, 241, total
            )
    labs = {
            "lab_report_id": range(
                1, total + 1
                ),
            
            "patient_id": np.random.randint(
                1, 1001, total
                ),      
            
            "test_type": np.random.choice(
                test_types,
                total
                ),
            
            "sample_collected_at": sample_time,
            "report_completed_at": (
                sample_time
                + pd.to_timedelta(
                    turnaround,
                    unit="m"
                    )
                ),

        "turnaround_minutes": turnaround,

        "report_status": np.random.choice(
            ["Completed", "Pending"],
            total,
            p=[0.94, 0.06]
        )
    }
    df = pd.DataFrame(labs)
    df.to_csv(
            RAW_DIR / "lab_reports.csv",
            index=False
            )
    print("Laboratory reports generated.")
    return df


# --------------------------------
# 9. Main execution function
# --------------------------------

def main():

    print("\nHEALTHCARE DATA GENERATION STARTED")
    print("----------------------------------")

    # Generate all datasets
    datasets = [
        generate_departments(),
        generate_doctors(),
        generate_patients(),
        generate_appointments(),
        generate_admissions(),
        generate_billing(),
        generate_lab_reports()
    ]

    # Check that every function returned a DataFrame
    dataset_names = [
        "Departments",
        "Doctors",
        "Patients",
        "Appointments",
        "Admissions",
        "Billing",
        "Lab Reports"
    ]

    print("\nDATASET SUMMARY")
    print("----------------------------------")

    for name, df in zip(dataset_names, datasets):

        if df is None:
            raise ValueError(
                f"{name} generator returned None. "
                "Check whether return df is present."
            )

        print(f"{name}: {len(df)} records")

    print("\nALL DATASETS GENERATED SUCCESSFULLY!")

    print(f"\nDataset location: {RAW_DIR}")


# --------------------------------
# 10. Program entry point
# --------------------------------

if __name__ == "__main__":
    main()
