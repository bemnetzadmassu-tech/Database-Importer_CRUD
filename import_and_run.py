import sqlite3
import csv
import os
import subprocess
import sys

def import_and_run():
    """Import CSV and launch app"""
    
    csv_file = "Members_20250522.csv"
    
    if not os.path.exists(csv_file):
        print(f"❌ CSV file not found: {csv_file}")
        print("\n📋 Please make sure your CSV file is in this folder:")
        print(f"   {os.getcwd()}")
        print("\n📂 Files found:")
        for f in os.listdir('.'):
            print(f"   - {f}")
        return
    
    print(f"📖 Found CSV: {csv_file}")
    print(f"📊 File size: {os.path.getsize(csv_file):,} bytes")
    
    # Connect to database
    conn = sqlite3.connect("members.db")
    cursor = conn.cursor()
    
    # Create table
    cursor.execute('DROP TABLE IF EXISTS members')
    cursor.execute('''
        CREATE TABLE members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_number TEXT UNIQUE,
            full_name TEXT,
            gender TEXT,
            age INTEGER,
            registration_date TEXT,
            phone TEXT,
            current_city TEXT,
            email TEXT,
            status TEXT DEFAULT 'Active'
        )
    ''')
    
    # Import CSV
    imported = 0
    with open(csv_file, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            member_num = row.get('የአባል ቁጥር', '').strip()
            if not member_num:
                continue
                
            gender = 'Male' if row.get('ጾታ') == 'ወንድ' else 'Female' if row.get('ጾታ') == 'ሴት' else ''
            
            try:
                age = int(float(row.get('እድሜ', '0'))) if row.get('እድሜ') else None
            except:
                age = None
            
            cursor.execute('''
                INSERT OR REPLACE INTO members 
                (member_number, full_name, gender, age, registration_date, phone, current_city, email)
                VALUES (?,?,?,?,?,?,?,?)
            ''', (
                member_num,
                row.get('ሙሉ ስም', ''),
                gender,
                age,
                row.get('የተመዘገበበት ቀን', ''),
                row.get('ስልክ ቁጥር', ''),
                row.get('አሁን ያሉበት ክፍለ ከተማ', ''),
                row.get('ኢሜይል', '')
            ))
            imported += 1
    
    conn.commit()
    conn.close()
    
    print(f"✅ Imported {imported} members!")
    
    # Launch main app
    print("\n🚀 Launching application...")
    subprocess.run([sys.executable, "main.py"])

if __name__ == "__main__":
    import_and_run()
