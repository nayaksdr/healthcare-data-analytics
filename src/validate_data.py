"""
Healthcare Data Analytics
File: validate_data.py

Purpose:
Check data quality of hospital datasets.
"""

import pandas as pd 
from pathlib import Path


# project path
BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "data" / "raw"

PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True,exist_ok=True)

def validate_file(file_name):
    
    file_path = RAW_DIR / file_name
    
    print("\nChecking:", file_name)
    print("-" * 40)
    
    
    
    # Check file existence
    if not file_path.exists():
        
        print("File not Found!")
        
        return 
    
    # Read CSV    
    df = pd.read_csv(file_path)
    
    # Total records 
    print("Total records:",len(df))
    
    # Total columns 
    print("Total columns:",len(df.columns))
    
    # Missing values 
    print("\nMissing values:")
    
    print(df.isnull().sum())
    
    # Duplicate records
    duplicates =df.duplicated().sum()
    
    print("\nDuplicate records :", duplicates)
    
    # Dataset information 
    
    print("\nDataset information:")
    
    print(df.info())
    
    # Save validation report 
    
    report = {
        
        "file_name":file_name,
        
        "total_records":len(df),
        
        "total_columns":len(df.columns),
        
        "duplicate_records":int(duplicates),
        
        "missing_values":int(df.isnull().sum().sum())
    }
    
    return report

def main():

    files = [
        "departments.csv",
        "doctors.csv",
        "patients.csv",
        "appointments.csv",
        "admissions.csv",
        "billing.csv",
        "lab_reports.csv"
    ]

    reports = []

    print("\nHEALTHCARE DATA VALIDATION")
    print("=" * 40)

    for file in files:

        result = validate_file(file)

        if result is not None:
            reports.append(result)

    report_df = pd.DataFrame(reports)

    report_path = PROCESSED_DIR / "data_quality_report.csv"

    report_df.to_csv(
        report_path,
        index=False
    )

    print("\nVALIDATION COMPLETED!")
    print("Report saved at:", report_path)

    print("\nFinal Summary:")
    print(report_df)


if __name__ == "__main__":
    main() 

