import pandas as pd 
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data" / "raw"

def test_patient_file_exists():
    
    file = RAW_DIR / "patients.csv"
    
    assert file.exists()
    
def test_patient_id_is_unique():
    
    df = pd.read_csv( RAW_DIR / "patients.csv")
    
    assert df["patient_id"].is_unique
    
def test_patient_age_valid():
    
    df = pd.read_csv(RAW_DIR / "patients.csv")
    
    assert df["age"].between(0, 120).all()
    
def test_appointment_status_valid():
    
    df = pd.read_csv( RAW_DIR / "appointments.csv")  
    
    valid_status = [
        "Completed",
        "Cancelled",
        "No-show"
    ]
    
    assert df["status"].isin(valid_status).all()
    
