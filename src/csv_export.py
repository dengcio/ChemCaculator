import csv
import os
import datetime

# CSV Header columns matching the user's sample ins_.csv
# Num,Date,Compound,Component,目标称量质量,实际称量质量,修正质量,最终称量质量,称量误差,合成总质量,Note,相对摩尔质量
CSV_HEADERS = [
    "Num", "Date", "Compound", "Component", 
    "目标称量质量", "实际称量质量", "修正质量", "最终称量质量", 
    "称量误差", "合成总质量", "Note", "相对摩尔质量"
]

def ensure_csv_with_header(path):
    """
    Ensures the CSV file exists with the correct header.
    If file doesn't exist, creates it and writes header.
    If file exists, does nothing (assumes header is correct or user manages it).
    """
    if not os.path.exists(path):
        try:
            with open(path, mode='w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(CSV_HEADERS)
        except IOError as e:
            print(f"Error creating CSV file: {e}")
            return False
    return True

def append_records(path, records):
    """
    Appends a list of records to the CSV file.
    
    Args:
        path (str): Path to the CSV file.
        records (list): List of dictionaries or lists matching the header structure.
                        If dict, keys must match CSV_HEADERS.
                        If list, order must match CSV_HEADERS.
    
    Returns:
        bool: True if successful, False otherwise.
    """
    if not ensure_csv_with_header(path):
        return False
        
    try:
        with open(path, mode='a', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
            for record in records:
                # Filter record to only include known headers to avoid errors
                filtered_record = {k: v for k, v in record.items() if k in CSV_HEADERS}
                writer.writerow(filtered_record)
        return True
    except Exception as e:
        print(f"Error appending to CSV: {e}")
        return False

