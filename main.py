import sys
import sqlite3
from PyQt6.QtWidgets import *
from PyQt6.QtCore import *
from PyQt6.QtGui import *

# Create database and sample data
def setup_database():
    conn = sqlite3.connect('members.db')
    conn.text_factory = str
    cursor = conn.cursor()
    
    # Create table with correct column names
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            member_number TEXT,
            full_name TEXT,
            gender TEXT,
            age INTEGER,
            phone TEXT,
            current_city TEXT
        )
    ''')
    
    # Check if we have data
    cursor.execute("SELECT COUNT(*) FROM members")
    if cursor.fetchone()[0] == 0:
        # Insert sample data with Amharic names
        sample_data = [
            ('BU-001', 'አሱባለው ይርጋ', 'Male', 40, '0911917570', 'አቃቂ ቃሊቲ'),
            ('BU-002', 'አየለ ካህሳይ', 'Male', 46, '0912146909', 'ቂርቆስ'),
            ('BU-003', 'ሃፍተሚካአል አልያስ', 'Male', 57, '0927470309', 'ለሚ ኩራ'),
            ('BU-004', 'ሉሉ ይልማ', 'Female', 25, '0911111111', 'ቂርቆስ'),
            ('BU-005', 'ማርታ ለገሠ', 'Female', 27, '0913147514', 'ቂርቆስ'),
            ('BU-006', 'ቤቴልሔም ታደሰ', 'Female', 29, '0911537287', 'ቂርቆስ'),
            ('BU-007', 'ሄኖክ መኮንን', 'Male', 37, '0929097809', 'አቃቂ ቃሊቲ'),
        ]
        
        for data in sample_data:
            cursor.execute("INSERT INTO members (member_number, full_name, gender, age, phone, current_city) VALUES (?,?,?,?,?,?)", data)
        
        conn.commit()
        print("✅ Database created with sample data!")
    
    conn.close()

# Run setup
setup_database()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("የአባላት አስተዳደር ሥርዓት - Member Management System")
        self.setGeometry(200, 200, 1300, 700)
        
        # Setup UI
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(10)
        
        # Title
        title = QLabel("📋 የአባላት አስተዳደር ሥርዓት")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 22px; font-weight: bold; padding: 20px; background-color: #2c3e50; color: white; border-radius: 10px;")
        layout.addWidget(title)
        
        # Search Panel
        panel = QWidget()
        panel_layout = QHBoxLayout(panel)
        panel_layout.setSpacing(15)
        
        panel_layout.addWidget(QLabel("🔍 ፈልግ:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("በስም፣ በቁጥር ወይም በስልክ ፈልግ...")
        self.search_input.setMinimumWidth(350)
        self.search_input.textChanged.connect(self.load_data)
        panel_layout.addWidget(self.search_input)
        
        # Gender filter
        panel_layout.addWidget(QLabel("ፆታ:"))
        self.gender_filter = QComboBox()
        self.gender_filter.addItems(["ሁሉም", "ወንድ", "ሴት"])
        self.gender_filter.currentTextChanged.connect(self.load_data)
        panel_layout.addWidget(self.gender_filter)
        
        refresh_btn = QPushButton("🔄 አድስ")
        refresh_btn.clicked.connect(self.load_data)
        panel_layout.addWidget(refresh_btn)
        
        panel_layout.addStretch()
        layout.addWidget(panel)
        
        # Statistics
        self.stats_label = QLabel("በመጫን ላይ...")
        self.stats_label.setStyleSheet("padding: 10px; background-color: #ecf0f1; border-radius: 5px;")
        layout.addWidget(self.stats_label)
        
        # Table with Amharic headers
        self.table = QTableWidget()
        amharic_headers = ["ቁጥር", "የአባል ቁጥር", "ሙሉ ስም", "ፆታ", "ዕድሜ", "ስልክ", "ከተማ"]
        self.table.setColumnCount(len(amharic_headers))
        self.table.setHorizontalHeaderLabels(amharic_headers)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSortingEnabled(True)
        self.table.doubleClicked.connect(self.show_details)
        
        # Set column widths
        self.table.setColumnWidth(0, 60)
        self.table.setColumnWidth(1, 130)
        self.table.setColumnWidth(2, 250)
        self.table.setColumnWidth(3, 80)
        self.table.setColumnWidth(4, 60)
        self.table.setColumnWidth(5, 140)
        self.table.setColumnWidth(6, 200)
        
        layout.addWidget(self.table)
        
        # Status bar
        self.statusBar().showMessage("ዝግጁ")
        
        # Style header
        self.table.horizontalHeader().setStyleSheet("""
            QHeaderView::section {
                background-color: #34495e;
                color: white;
                font-weight: bold;
                font-size: 12px;
                padding: 8px;
            }
        """)
        
        # Main window style
        self.setStyleSheet("""
            QMainWindow { background-color: #f0f0f0; }
            QTableWidget {
                background-color: white;
                alternate-background-color: #f9f9f9;
                font-size: 12px;
            }
            QTableWidget::item:selected { 
                background-color: #3498db; 
                color: white;
            }
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #2980b9; }
            QLineEdit, QComboBox {
                padding: 8px;
                border: 1px solid #ddd;
                border-radius: 5px;
            }
        """)
        
        # Load initial data
        self.load_data()
    
    def load_data(self):
        try:
            conn = sqlite3.connect('members.db')
            conn.text_factory = str
            cursor = conn.cursor()
            
            search = self.search_input.text().strip()
            gender = self.gender_filter.currentText()
            
            # Build query
            query = "SELECT id, member_number, full_name, gender, age, phone, current_city FROM members WHERE 1=1"
            params = []
            
            if search:
                query += " AND (full_name LIKE ? OR member_number LIKE ? OR phone LIKE ?)"
                search_term = f"%{search}%"
                params.extend([search_term, search_term, search_term])
            
            if gender == "ወንድ":
                query += " AND gender = 'Male'"
            elif gender == "ሴት":
                query += " AND gender = 'Female'"
            
            query += " ORDER BY id DESC"
            
            cursor.execute(query, params)
            members = cursor.fetchall()
            conn.close()
            
            # Update statistics
            total = len(members)
            male_count = sum(1 for m in members if m[3] == 'Male')
            female_count = sum(1 for m in members if m[3] == 'Female')
            
            self.stats_label.setText(f"📊 ጠቅላላ: {total}  |  👨 ወንድ: {male_count}  |  👩 ሴት: {female_count}")
            
            # Update table
            self.table.setRowCount(len(members))
            for row, member in enumerate(members):
                self.table.setItem(row, 0, QTableWidgetItem(str(member[0])))
                self.table.setItem(row, 1, QTableWidgetItem(str(member[1])))
                
                # Name
                name_item = QTableWidgetItem(member[2] if member[2] else '')
                name_item.setFont(QFont("Segoe UI", 11))
                self.table.setItem(row, 2, name_item)
                
                # Gender (convert to Amharic)
                if member[3] == 'Male':
                    gender_text = 'ወንድ'
                    gender_item = QTableWidgetItem(gender_text)
                    gender_item.setBackground(QColor(200, 230, 200))
                elif member[3] == 'Female':
                    gender_text = 'ሴት'
                    gender_item = QTableWidgetItem(gender_text)
                    gender_item.setBackground(QColor(255, 220, 220))
                else:
                    gender_item = QTableWidgetItem('')
                self.table.setItem(row, 3, gender_item)
                
                self.table.setItem(row, 4, QTableWidgetItem(str(member[4]) if member[4] else ''))
                self.table.setItem(row, 5, QTableWidgetItem(member[5] if member[5] else ''))
                
                # City
                city_item = QTableWidgetItem(member[6] if member[6] else '')
                city_item.setFont(QFont("Segoe UI", 11))
                self.table.setItem(row, 6, city_item)
            
            self.table.resizeColumnsToContents()
            self.statusBar().showMessage(f"በድምሩ {len(members)} አባላት ተገኝተዋል")
            
        except Exception as e:
            self.statusBar().showMessage(f"ስህተት: {str(e)}")
    
    def show_details(self):
        row = self.table.currentRow()
        if row < 0:
            return
        
        member_number = self.table.item(row, 1).text()
        
        try:
            conn = sqlite3.connect('members.db')
            conn.text_factory = str
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM members WHERE member_number = ?", (member_number,))
            member = cursor.fetchone()
            conn.close()
            
            if member:
                gender_text = "ወንድ" if member[3] == "Male" else "ሴት" if member[3] == "Female" else ""
                
                msg = QMessageBox()
                msg.setWindowTitle("የአባል ዝርዝር መረጃ")
                msg.setText(f"""
<b>የአባል ቁጥር:</b> {member[1]}<br>
<b>ሙሉ ስም:</b> {member[2]}<br>
<b>ፆታ:</b> {gender_text}<br>
<b>ዕድሜ:</b> {member[4] if member[4] else 'N/A'}<br>
<b>ስልክ:</b> {member[5] if member[5] else 'N/A'}<br>
<b>ከተማ:</b> {member[6] if member[6] else 'N/A'}
                """)
                msg.exec()
                
        except Exception as e:
            QMessageBox.warning(self, "ስህተት", f"ዝርዝር ማሳየት አልቻለም: {str(e)}")

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    # Suppress font warnings
    import warnings
    warnings.filterwarnings("ignore")
    
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()