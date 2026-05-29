import sqlite3
import csv
import os

def import_csv_to_db(csv_file="Members_20250522.csv", db_file="members.db"):
    """Import CSV data to SQLite database"""
    
    # Check if CSV exists
    if not os.path.exists(csv_file):
        print(f"❌ CSV file not found: {csv_file}")
        print(f"📁 Current directory: {os.getcwd()}")
        print("📂 Files in directory:")
        for f in os.listdir('.'):
            print(f"   - {f}")
        return
    
    # Connect to database
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    
    # Create table if not exists
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_number TEXT UNIQUE,
            full_name TEXT,
            gender TEXT,
            age INTEGER,
            registration_date TEXT,
            phone TEXT,
            current_city TEXT,
            current_district TEXT,
            current_address TEXT,
            email TEXT,
            status TEXT DEFAULT 'Active',
            imported_at TEXT
        )
    ''')
    
    # Read CSV
    print(f"📖 Reading CSV file: {csv_file}")
    imported = 0
    skipped = 0
    
    with open(csv_file, 'r', encoding='utf-8-sig') as file:
        reader = csv.DictReader(file)
        
        for row in reader:
            # Clean column names (remove quotes and spaces)
            clean_row = {k.strip().strip('"'): v for k, v in row.items()}
            
            # Get member number
            member_number = clean_row.get('የአባል ቁጥር', '').strip()
            if not member_number:
                skipped += 1
                continue
            
            # Get full name
            full_name = clean_row.get('ሙሉ ስም', '').strip()
            
            # Convert gender
            gender_amharic = clean_row.get('ጾታ', '').strip()
            if gender_amharic == 'ወንድ':
                gender = 'Male'
            elif gender_amharic == 'ሴት':
                gender = 'Female'
            else:
                gender = ''
            
            # Get age
            age_str = clean_row.get('እድሜ', '').strip()
            try:
                age = int(float(age_str)) if age_str else None
            except:
                age = None
            
            # Get registration date
            reg_date = clean_row.get('የተመዘገበበት ቀን', '').strip()
            
            # Get phone
            phone = clean_row.get('ስልክ ቁጥር', '').strip()
            if len(phone) > 20:
                phone = phone[:20]
            
            # Get location
            current_city = clean_row.get('አሁን ያሉበት ክፍለ ከተማ', '').strip()
            current_district = clean_row.get('አሁን ያለበት ወረዳ', '').strip()
            current_address = clean_row.get('አሁን ያለበት አድራሻ', '').strip()
            
            # Get email
            email = clean_row.get('ኢሜይል', '').strip()
            
            # Check status
            death_status = clean_row.get('የሞት ይዝባአ', '').strip()
            if 'በሕወት ያሉ' in death_status or not death_status:
                status = 'Active'
            else:
                status = 'Deceased'
            
            # Insert into database
            try:
                cursor.execute('''
                    INSERT OR REPLACE INTO members 
                    (member_number, full_name, gender, age, registration_date, 
                     phone, current_city, current_district, current_address, email, status)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?)
                ''', (member_number, full_name, gender, age, reg_date, 
                      phone, current_city, current_district, current_address, email, status))
                imported += 1
                
                if imported % 50 == 0:
                    print(f"   Imported {imported} records...")
                    
            except Exception as e:
                print(f"⚠️ Error importing {member_number}: {e}")
                skipped += 1
    
    # Commit and close
    conn.commit()
    conn.close()
    
    print(f"\n✅ Import complete!")
    print(f"   📥 Imported: {imported} records")
    print(f"   ⏭️ Skipped: {skipped} records")
    print(f"   📊 Total in database: {imported}")

def show_sample_data():
    """Show first few records from database"""
    conn = sqlite3.connect("members.db")
    cursor = conn.cursor()
    
    cursor.execute("SELECT member_number, full_name, gender, age, phone, current_city FROM members LIMIT 10")
    rows = cursor.fetchall()
    
    print("\n📋 Sample data from database:")
    print("-" * 80)
    print(f"{'Member No':<12} {'Name':<25} {'Gender':<8} {'Age':<5} {'Phone':<13} {'City'}")
    print("-" * 80)
    
    for row in rows:
        print(f"{row[0]:<12} {row[1]:<25} {row[2] or 'N/A':<8} {str(row[3]) if row[3] else 'N/A':<5} {row[4] or 'N/A':<13} {row[5] or 'N/A'}")
    
    conn.close()

if __name__ == "__main__":
    print("=" * 60)
    print("📂 MEMBER MANAGEMENT SYSTEM - CSV IMPORTER")
    print("=" * 60)
    
    # Show current directory
    print(f"\n📁 Current directory: {os.getcwd()}")
    
    # List CSV files
    print("\n📄 CSV files found:")
    csv_files = [f for f in os.listdir('.') if f.endswith('.csv')]
    if csv_files:
        for f in csv_files:
            size = os.path.getsize(f)
            print(f"   - {f} ({size:,} bytes)")
    else:
        print("   ⚠️ No CSV files found!")
    
    # Import data
    print("\n" + "=" * 60)
    import_csv_to_db()
    
    # Show sample
    show_sample_data()
    
    print("\n" + "=" * 60)
    print("✅ Import completed! You can now run: python main.py")
