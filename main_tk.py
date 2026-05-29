import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, font

class MemberApp:
    def __init__(self, root):
        self.root = root
        self.root.title("የአባላት አስተዳደር ሥርዓት - Member Management System")
        self.root.geometry("1300x700")
        
        # Configure font for Amharic
        self.amharic_font = font.Font(family="Segoe UI", size=11)
        
        self.setup_database()
        self.setup_ui()
        self.load_data()
    
    def setup_database(self):
        """Create database with sample data"""
        conn = sqlite3.connect('members.db')
        conn.text_factory = str
        cursor = conn.cursor()
        
        # Create table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_number TEXT,
                full_name TEXT,
                gender TEXT,
                age INTEGER,
                phone TEXT,
                city TEXT
            )
        ''')
        
        # Check if we have data
        cursor.execute("SELECT COUNT(*) FROM members")
        if cursor.fetchone()[0] < 10:
            # Insert sample data
            sample_data = [
                ('BU-001', 'አሱባለው ይርጋ', 'Male', 40, '0911917570', 'አቃቂ ቃሊቲ'),
                ('BU-002', 'አየለ ካህሳይ', 'Male', 46, '0912146909', 'ቂርቆስ'),
                ('BU-003', 'ሃፍተሚካአል አልያስ', 'Male', 57, '0927470309', 'ለሚ ኩራ'),
                ('BU-004', 'ሉሉ ይልማ', 'Female', 25, '0911111111', 'ቂርቆስ'),
                ('BU-005', 'ማርታ ለገሠ', 'Female', 27, '0913147514', 'ቂርቆስ'),
                ('BU-006', 'ቤቴልሔም ታደሰ', 'Female', 29, '0911537287', 'ቂርቆስ'),
                ('BU-007', 'ሄኖክ መኮንን', 'Male', 37, '0929097809', 'አቃቂ ቃሊቲ'),
                ('BU-008', 'ፋየሠል መህዲ ዲኖ', 'Male', 33, '0923932121', 'ቦሌ'),
                ('BU-009', 'ወንደሰን ሰለሞን', 'Male', 52, '0910217391', 'ቂርቆስ'),
                ('BU-010', 'ተመስገን ስዩም', 'Male', 50, '0911690739', 'ቂርቆስ'),
            ]
            
            for data in sample_data:
                cursor.execute("INSERT INTO members (member_number, full_name, gender, age, phone, city) VALUES (?,?,?,?,?,?)", data)
            
            conn.commit()
            print("✅ Database created with Amharic sample data!")
        
        conn.close()
    
    def setup_ui(self):
        """Setup the user interface"""
        
        # Title
        title = tk.Label(self.root, text="📋 የአባላት አስተዳደር ሥርዓት", 
                         font=("Segoe UI", 20, "bold"), bg="#2c3e50", fg="white")
        title.pack(fill=tk.X, pady=0)
        
        # Search Frame
        search_frame = tk.Frame(self.root, bg="#ecf0f1", padx=10, pady=10)
        search_frame.pack(fill=tk.X)
        
        tk.Label(search_frame, text="🔍 ፈልግ:", bg="#ecf0f1", font=self.amharic_font).pack(side=tk.LEFT, padx=5)
        
        self.search_entry = tk.Entry(search_frame, width=40, font=self.amharic_font)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind('<KeyRelease>', lambda e: self.load_data())
        
        tk.Label(search_frame, text="ፆታ:", bg="#ecf0f1", font=self.amharic_font).pack(side=tk.LEFT, padx=5)
        
        self.gender_var = tk.StringVar(value="ሁሉም")
        gender_combo = ttk.Combobox(search_frame, textvariable=self.gender_var, 
                                    values=["ሁሉም", "ወንድ", "ሴት"], width=10)
        gender_combo.pack(side=tk.LEFT, padx=5)
        gender_combo.bind('<<ComboboxSelected>>', lambda e: self.load_data())
        
        refresh_btn = tk.Button(search_frame, text="🔄 አድስ", bg="#3498db", fg="white",
                                font=self.amharic_font, command=self.load_data)
        refresh_btn.pack(side=tk.LEFT, padx=10)
        
        # Statistics Label
        self.stats_label = tk.Label(self.root, text="በመጫን ላይ...", bg="#ecf0f1", 
                                     font=self.amharic_font, pady=8)
        self.stats_label.pack(fill=tk.X)
        
        # Treeview (Table)
        self.tree_frame = tk.Frame(self.root)
        self.tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Scrollbars
        scroll_y = tk.Scrollbar(self.tree_frame, orient=tk.VERTICAL)
        scroll_x = tk.Scrollbar(self.tree_frame, orient=tk.HORIZONTAL)
        
        # Treeview columns - Amharic headers
        columns = ("ቁጥር", "የአባል ቁጥር", "ሙሉ ስም", "ፆታ", "ዕድሜ", "ስልክ", "ከተማ")
        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show='headings',
                                  yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        
        scroll_y.config(command=self.tree.yview)
        scroll_x.config(command=self.tree.xview)
        
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Configure column headings
        for col in columns:
            self.tree.heading(col, text=col)
            if col == "ሙሉ ስም":
                self.tree.column(col, width=250, anchor='w')
            elif col == "ከተማ":
                self.tree.column(col, width=180, anchor='w')
            else:
                self.tree.column(col, width=100, anchor='center')
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # Double-click binding
        self.tree.bind('<Double-1>', self.show_details)
        
        # Right-click menu
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.context_menu.add_command(label="👁 ዝርዝር ለማየት", command=self.show_details)
        self.tree.bind('<Button-3>', self.show_context_menu)
        
        # Status bar
        self.status_bar = tk.Label(self.root, text="ዝግጁ", bd=1, relief=tk.SUNKEN, anchor=tk.W,
                                    font=self.amharic_font)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def load_data(self):
        """Load and display members"""
        try:
            conn = sqlite3.connect('members.db')
            conn.text_factory = str
            cursor = conn.cursor()
            
            search = self.search_entry.get().strip()
            gender = self.gender_var.get()
            
            # Build query
            query = "SELECT id, member_number, full_name, gender, age, phone, city FROM members WHERE 1=1"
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
            
            # Clear existing items
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # Insert data
            for member in members:
                gender_display = "ወንድ" if member[3] == "Male" else "ሴት" if member[3] == "Female" else ""
                
                values = (
                    member[0],
                    member[1],
                    member[2],
                    gender_display,
                    member[4] if member[4] else '',
                    member[5] if member[5] else '',
                    member[6] if member[6] else ''
                )
                self.tree.insert('', 'end', values=values, iid=str(member[0]))
            
            # Update statistics
            total = len(members)
            male_count = sum(1 for m in members if m[3] == 'Male')
            female_count = sum(1 for m in members if m[3] == 'Female')
            
            self.stats_label.config(text=f"📊 ጠቅላላ: {total}  |  👨 ወንድ: {male_count}  |  👩 ሴት: {female_count}")
            self.status_bar.config(text=f"በድምሩ {total} አባላት ተገኝተዋል")
            
        except Exception as e:
            self.status_bar.config(text=f"ስህተት: {str(e)}")
    
    def show_context_menu(self, event):
        """Show right-click context menu"""
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu.post(event.x_root, event.y_root)
    
    def show_details(self, event=None):
        """Show member details dialog"""
        selected = self.tree.selection()
        if not selected:
            return
        
        item = selected[0]
        member_number = self.tree.item(item, 'values')[1]
        
        try:
            conn = sqlite3.connect('members.db')
            conn.text_factory = str
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM members WHERE member_number = ?", (member_number,))
            member = cursor.fetchone()
            conn.close()
            
            if member:
                gender_text = "ወንድ" if member[3] == "Male" else "ሴት" if member[3] == "Female" else ""
                
                # Create detail window
                detail_win = tk.Toplevel(self.root)
                detail_win.title(f"የአባል ዝርዝር - {member_number}")
                detail_win.geometry("500x400")
                detail_win.resizable(False, False)
                
                # Make it modal
                detail_win.transient(self.root)
                detail_win.grab_set()
                
                # Details frame
                frame = tk.Frame(detail_win, padx=20, pady=20)
                frame.pack(fill=tk.BOTH, expand=True)
                
                details = [
                    ("የአባል ቁጥር:", member[1]),
                    ("ሙሉ ስም:", member[2]),
                    ("ፆታ:", gender_text),
                    ("ዕድሜ:", member[4] if member[4] else 'N/A'),
                    ("ስልክ:", member[5] if member[5] else 'N/A'),
                    ("ከተማ:", member[6] if member[6] else 'N/A'),
                ]
                
                for i, (label, value) in enumerate(details):
                    tk.Label(frame, text=label, font=("Segoe UI", 11, "bold")).grid(row=i, column=0, sticky='w', pady=8, padx=5)
                    tk.Label(frame, text=str(value), font=("Segoe UI", 11)).grid(row=i, column=1, sticky='w', pady=8, padx=5)
                
                # Close button
                close_btn = tk.Button(frame, text="ዝጋ", command=detail_win.destroy,
                                      bg="#e74c3c", fg="white", font=("Segoe UI", 10), padx=20, pady=5)
                close_btn.grid(row=len(details), column=0, columnspan=2, pady=20)
                
        except Exception as e:
            messagebox.showerror("ስህተት", f"ዝርዝር ማሳየት አልቻለም: {str(e)}")

def main():
    root = tk.Tk()
    app = MemberApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()