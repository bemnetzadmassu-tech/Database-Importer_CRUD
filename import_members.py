import sqlite3
import csv
import os

print("=" * 60)
print("📂 IMPORTING MEMBERS FROM CSV")
print("=" * 60)

csv_file = "Members_20250522.csv"

if not os.path.exists(csv_file):
    print(f"❌ CSV file not found: {csv_file}")
    print(f"📁 Current directory: {os.getcwd()}")
    print("\n📄 Available CSV files:")
    for f in os.listdir('.'):
        if f.endswith('.csv'):
            print(f"   - {f}")
    exit()

print(f"✅ Found CSV: {csv_file}")

# Connect to database
conn = sqlite3.connect("members.db")
cursor = conn.cursor()

# Drop and recreate table
cursor.execute("DROP TABLE IF EXISTS members")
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
        
        # Convert gender
        gender_raw = row.get('ጾታ', '').strip()
        if gender_raw == 'ወንድ':
            gender = 'Male'
        elif gender_raw == 'ሴት':
            gender = 'Female'
        else:
            gender = ''
        
        # Get age
        try:
            age = int(float(row.get('እድሜ', '0'))) if row.get('እድሜ', '').strip() else None
        except:
            age = None
        
        try:
            cursor.execute('''
                INSERT INTO members 
                (member_number, full_name, gender, age, registration_date, phone, current_city, email)
                VALUES (?,?,?,?,?,?,?,?)
            ''', (
                member_num,
                row.get('ሙሉ ስም', '')[:100],
                gender,
                age,
                row.get('የተመዘገበበት ቀን', ''),
                row.get('ስልክ ቁጥር', '')[:20],
                row.get('አሁን ያሉበት ክፍለ ከተማ', '')[:50],
                row.get('ኢሜይል', '')[:100]
            ))
            imported += 1
        except Exception as e:
            print(f"⚠️ Error: {e}")

conn.commit()
conn.close()

print(f"\n✅ Imported {imported} members!")
print("\n📊 Sample records:")
print("-" * 80)

# Show sample
conn = sqlite3.connect("members.db")
cursor = conn.cursor()
cursor.execute("SELECT member_number, full_name, gender, age, phone, current_city FROM members LIMIT 10")
for row in cursor.fetchall():
    print(f"{row[0]:<12} {row[1]:<25} {row[2] or 'N/A':<8} {str(row[3]) if row[3] else 'N/A':<5} {row[4] or 'N/A':<15} {row[5] or 'N/A'}")
conn.close()

print("\n" + "=" * 60)
print("✅ Import complete! Run: python main.py")
