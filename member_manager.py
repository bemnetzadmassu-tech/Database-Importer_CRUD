import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from tkinter import font as tkfont
import csv
import os
from datetime import datetime

class DatabaseManager:
    """Handles all database operations - Dynamic with Relational Support"""
    
    # Current active table and its columns
    current_table = None
    current_columns = []
    current_db_path = 'members.db'
    relationships = {}
    
    @staticmethod
    def set_current_table(table_name, columns):
        DatabaseManager.current_table = table_name
        DatabaseManager.current_columns = columns
    
    @staticmethod
    def set_database_path(db_path):
        DatabaseManager.current_db_path = db_path
        DatabaseManager.detect_relationships()
    
    @staticmethod
    def get_current_db_path():
        return DatabaseManager.current_db_path
    
    @staticmethod
    def detect_relationships():
        if not DatabaseManager.current_db_path or not os.path.exists(DatabaseManager.current_db_path):
            return {}
        
        try:
            conn = sqlite3.connect(DatabaseManager.current_db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
            tables = cursor.fetchall()
            
            relationships = {}
            for table in tables:
                table_name = table[0]
                cursor.execute(f'PRAGMA foreign_key_list("{table_name}")')
                fks = cursor.fetchall()
                
                if fks:
                    relationships[table_name] = []
                    for fk in fks:
                        relationships[table_name].append({
                            'column': fk[3],
                            'references_table': fk[2],
                            'references_column': fk[4]
                        })
            
            conn.close()
            DatabaseManager.relationships = relationships
            return relationships
        except:
            return {}
    
    @staticmethod
    def import_csv(csv_path, db_path='members.db'):
        DatabaseManager.current_db_path = db_path
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        
        with open(csv_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            # Keep ALL columns exactly as they appear in CSV
            columns = [col.strip() for col in reader.fieldnames]
            
            # Create table name from CSV filename
            table_name = f"data_{os.path.basename(csv_path).replace('.csv', '').replace('.', '_')}"
            cursor.execute(f'DROP TABLE IF EXISTS "{table_name}"')
            
            # Create table with EXACT same columns as CSV (no extra id column)
            create_sql = f"""
                CREATE TABLE "{table_name}" (
                    {', '.join([f'"{col}" TEXT' for col in columns])}
                )
            """
            cursor.execute(create_sql)
            
            # Insert all CSV data exactly as is
            rows_inserted = 0
            for row in reader:
                values = [row.get(col, '') for col in columns]
                placeholders = ','.join(['?' for _ in columns])
                col_names = ','.join([f'"{col}"' for col in columns])
                cursor.execute(f'INSERT INTO "{table_name}" ({col_names}) VALUES ({placeholders})', values)
                rows_inserted += 1
            
            conn.commit()
        
        conn.close()
        DatabaseManager.set_current_table(table_name, columns)
        DatabaseManager.detect_relationships()
        return table_name, columns, rows_inserted
    
    @staticmethod
    def get_all_tables(db_file_path):
        conn = sqlite3.connect(db_file_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE 'data_%'")
        tables = [row[0] for row in cursor.fetchall()]
        conn.close()
        return tables
    
    @staticmethod
    def get_table_info(db_file_path, table_name):
        conn = sqlite3.connect(db_file_path)
        conn.text_factory = str
        cursor = conn.cursor()
        cursor.execute(f'PRAGMA table_info("{table_name}")')
        columns_info = cursor.fetchall()
        columns = [col[1] for col in columns_info if col[1] != 'id']
        cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
        row_count = cursor.fetchone()[0]
        cursor.execute(f'SELECT * FROM "{table_name}" LIMIT 5')
        sample_rows = cursor.fetchall()
        conn.close()
        return columns, row_count, sample_rows
    
    @staticmethod
    def import_table_from_db(source_db_path, table_name, target_db_path='members.db'):
        DatabaseManager.current_db_path = target_db_path
        
        # Connect to source database
        source_conn = sqlite3.connect(source_db_path)
        source_conn.text_factory = str
        source_cursor = source_conn.cursor()
        
        # Get ALL column names from source table (including id)
        source_cursor.execute(f'PRAGMA table_info("{table_name}")')
        columns_info = source_cursor.fetchall()
        column_names = [col[1] for col in columns_info]  # Keep ALL columns including id
        
        # Get ALL data from source table
        source_cursor.execute(f'SELECT * FROM "{table_name}"')
        rows = source_cursor.fetchall()
        source_conn.close()
        
        # Create destination table with EXACT same structure (no extra id column)
        conn = sqlite3.connect(target_db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        
        dest_table = table_name
        cursor.execute(f'DROP TABLE IF EXISTS "{dest_table}"')
        
        # Create table with EXACT same columns as source
        if column_names:
            # Build column definitions with original types
            col_definitions = []
            for col_info in columns_info:
                col_name = col_info[1]
                col_type = col_info[2]
                col_definitions.append(f'"{col_name}" {col_type}')
            
            create_sql = f'CREATE TABLE "{dest_table}" ({", ".join(col_definitions)})'
            cursor.execute(create_sql)
            
            # Insert all data exactly as is
            inserted = 0
            col_names = ','.join([f'"{col}"' for col in column_names])
            placeholders = ','.join(['?' for _ in column_names])
            
            for row in rows:
                values = list(row)
                cursor.execute(f'INSERT INTO "{dest_table}" ({col_names}) VALUES ({placeholders})', values)
                inserted += 1
            
            conn.commit()
        
        conn.close()
        DatabaseManager.set_current_table(dest_table, column_names)
        DatabaseManager.detect_relationships()
        return dest_table, column_names, inserted
    
    @staticmethod
    def get_current_data(search=""):
        if not DatabaseManager.current_table:
            return [], []
        
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        conn.text_factory = str
        cursor = conn.cursor()
        
        # Get ALL columns (don't skip anything)
        cursor.execute(f'PRAGMA table_info("{DatabaseManager.current_table}")')
        columns_info = cursor.fetchall()
        columns = [col[1] for col in columns_info]  # Keep ALL columns
        
        # Build query with search on ALL columns
        query = f'SELECT * FROM "{DatabaseManager.current_table}"'
        params = []
        
        if search and columns:
            search_conditions = ' OR '.join([f'"{col}" LIKE ?' for col in columns[:5]])
            query += f' WHERE {search_conditions}'
            search_term = f'%{search}%'
            params = [search_term] * min(5, len(columns))
        
        # Use rowid for ordering (always exists)
        query += ' ORDER BY rowid'
        
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        
        return rows, columns
    
    @staticmethod
    def add_record(record_data):
        if not DatabaseManager.current_table:
            return False, "No table loaded"
        
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        
        try:
            columns = DatabaseManager.current_columns
            col_names = ','.join([f'"{col}"' for col in columns])
            placeholders = ','.join(['?' for _ in columns])
            values = [record_data.get(col, '') for col in columns]
            cursor.execute(f'INSERT INTO "{DatabaseManager.current_table}" ({col_names}) VALUES ({placeholders})', values)
            conn.commit()
            new_id = cursor.lastrowid
            return True, f"Record added with ID: {new_id}"
        except Exception as e:
            return False, str(e)
        finally:
            conn.close()
    
    @staticmethod
    def update_record(record_id, record_data):
        if not DatabaseManager.current_table:
            return False, "No table loaded"
        
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        
        try:
            columns = DatabaseManager.current_columns
            set_clause = ','.join([f'"{col}"=?' for col in columns])
            values = [record_data.get(col, '') for col in columns]
            values.append(record_id)
            cursor.execute(f'UPDATE "{DatabaseManager.current_table}" SET {set_clause} WHERE id=?', values)
            conn.commit()
            return True, "Record updated"
        except Exception as e:
            return False, str(e)
        finally:
            conn.close()
    
    @staticmethod
    def delete_record(record_id):
        if not DatabaseManager.current_table:
            return False, "No table loaded"
        
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        
        try:
            cursor.execute(f'DELETE FROM "{DatabaseManager.current_table}" WHERE id=?', (record_id,))
            conn.commit()
            return True, "Record deleted"
        except Exception as e:
            return False, str(e)
        finally:
            conn.close()
    
    @staticmethod
    def get_record_by_id(record_id):
        if not DatabaseManager.current_table:
            return None
        
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        conn.text_factory = str
        cursor = conn.cursor()
        cursor.execute(f'SELECT * FROM "{DatabaseManager.current_table}" WHERE id=?', (record_id,))
        row = cursor.fetchone()
        conn.close()
        return row
    
    @staticmethod
    def clear_database():
        """Clear database - properly close connections first"""
        DatabaseManager.current_table = None
        DatabaseManager.current_columns = []
        DatabaseManager.relationships = {}
        
        # Try to delete with retry
        if os.path.exists('members.db'):
            for attempt in range(3):
                try:
                    os.remove('members.db')
                    break
                except (PermissionError, OSError):
                    import time
                    time.sleep(0.3)
                    continue
        
        DatabaseManager.current_db_path = 'members.db'
    
    @staticmethod
    def get_table_schema(table_name):
        """Get complete table schema including primary keys"""
        if not DatabaseManager.current_db_path or not os.path.exists(DatabaseManager.current_db_path):
            return None
        
        try:
            conn = sqlite3.connect(DatabaseManager.current_db_path)
            cursor = conn.cursor()
            
            cursor.execute(f'PRAGMA table_info("{table_name}")')
            columns = cursor.fetchall()
            
            if not columns:
                conn.close()
                return None
            
            pk_columns = [col[1] for col in columns if col[5] == 1]
            
            cursor.execute(f'PRAGMA foreign_key_list("{table_name}")')
            foreign_keys = cursor.fetchall()
            
            cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
            row_count = cursor.fetchone()[0]
            
            schema = {
                'table_name': table_name,
                'columns': [],
                'primary_keys': pk_columns,
                'foreign_keys': [],
                'row_count': row_count,
            }
            
            for col in columns:
                schema['columns'].append({
                    'name': col[1],
                    'type': col[2],
                    'not_null': col[3] == 1,
                    'default_value': col[4],
                    'is_primary_key': col[5] == 1,
                })
            
            for fk in foreign_keys:
                schema['foreign_keys'].append({
                    'column': fk[3],
                    'references_table': fk[2],
                    'references_column': fk[4],
                    'on_delete': fk[5],
                    'on_update': fk[6]
                })
            
            conn.close()
            return schema
        except Exception as e:
            return None
    
    @staticmethod
    def analyze_table_structure(table_name):
        """Analyze table structure and provide insights"""
        schema = DatabaseManager.get_table_schema(table_name)
        if not schema:
            return None
        
        analysis = {
            'table_name': table_name,
            'has_primary_key': len(schema['primary_keys']) > 0,
            'primary_keys': schema['primary_keys'],
            'has_foreign_keys': len(schema['foreign_keys']) > 0,
            'foreign_keys': schema['foreign_keys'],
            'total_columns': len(schema['columns']),
            'row_count': schema['row_count'],
            'column_analysis': [],
            'suggestions': []
        }
        
        for col in schema['columns']:
            col_analysis = {
                'name': col['name'],
                'type': col['type'],
                'is_primary': col['is_primary_key'],
                'is_foreign': any(fk['column'] == col['name'] for fk in schema['foreign_keys']),
                'nullable': not col['not_null'],
                'has_default': col['default_value'] is not None
            }
            
            if col['name'].lower() == 'id' and not col['is_primary_key']:
                analysis['suggestions'].append(f"💡 Column '{col['name']}' looks like a primary key but is not defined as one")
            
            if col['name'].lower().endswith('_id') and not col_analysis['is_foreign']:
                analysis['suggestions'].append(f"🔗 Column '{col['name']}' might be a foreign key")
            
            analysis['column_analysis'].append(col_analysis)
        
        if not analysis['has_primary_key']:
            analysis['suggestions'].insert(0, "⚠️ No primary key defined. Consider adding an 'id' INTEGER PRIMARY KEY column")
        
        return analysis
    # ========== RELATIONAL METHODS ==========
    
    @staticmethod
    def create_related_table(parent_table, child_table, child_columns, foreign_key_column):
        if not os.path.exists(DatabaseManager.current_db_path):
            return False, "Database not found"
        
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        
        try:
            cursor.execute(f'PRAGMA table_info("{parent_table}")')
            parent_columns = cursor.fetchall()
            has_id = any(col[1] == 'id' for col in parent_columns)
            
            if not has_id:
                return False, f"Parent table '{parent_table}' must have an 'id' column"
            
            col_definitions = ['id INTEGER PRIMARY KEY AUTOINCREMENT']
            for col in child_columns:
                col_definitions.append(f'"{col}" TEXT')
            
            col_definitions.append(
                f'FOREIGN KEY("{foreign_key_column}") REFERENCES "{parent_table}"(id) ON DELETE CASCADE ON UPDATE CASCADE'
            )
            
            create_sql = f'CREATE TABLE IF NOT EXISTS "{child_table}" (\n  {",\n  ".join(col_definitions)}\n)'
            cursor.execute(create_sql)
            conn.commit()
            
            DatabaseManager.detect_relationships()
            return True, f"Related table '{child_table}' created successfully"
        except Exception as e:
            return False, str(e)
        finally:
            conn.close()
    
    @staticmethod
    def get_related_records(parent_table, parent_id, child_table):
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        conn.text_factory = str
        cursor = conn.cursor()
        
        try:
            cursor.execute(f'PRAGMA foreign_key_list("{child_table}")')
            fks = cursor.fetchall()
            
            foreign_key_col = None
            for fk in fks:
                if fk[2] == parent_table:
                    foreign_key_col = fk[3]
                    break
            
            if not foreign_key_col:
                return [], []
            
            cursor.execute(f'SELECT * FROM "{child_table}" WHERE "{foreign_key_col}" = ?', (parent_id,))
            records = cursor.fetchall()
            
            cursor.execute(f'PRAGMA table_info("{child_table}")')
            columns = [col[1] for col in cursor.fetchall()]
            
            return records, columns
        except Exception as e:
            return [], []
        finally:
            conn.close()
    
    @staticmethod
    def add_related_record(child_table, record_data, foreign_key_col, foreign_key_value):
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        
        try:
            cursor.execute(f'PRAGMA table_info("{child_table}")')
            columns_info = cursor.fetchall()
            columns = [col[1] for col in columns_info if col[1] not in ['id', foreign_key_col]]
            
            col_names = ','.join([f'"{col}"' for col in columns + [foreign_key_col]])
            placeholders = ','.join(['?' for _ in range(len(columns) + 1)])
            values = [record_data.get(col, '') for col in columns] + [foreign_key_value]
            
            cursor.execute(f'INSERT INTO "{child_table}" ({col_names}) VALUES ({placeholders})', values)
            conn.commit()
            
            return True, f"Related record added with ID: {cursor.lastrowid}"
        except Exception as e:
            return False, str(e)
        finally:
            conn.close()
    
    @staticmethod
    def update_related_record(child_table, record_id, record_data):
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        
        try:
            cursor.execute(f'PRAGMA table_info("{child_table}")')
            columns_info = cursor.fetchall()
            columns = [col[1] for col in columns_info if col[1] != 'id']
            
            set_clause = ','.join([f'"{col}"=?' for col in columns])
            values = [record_data.get(col, '') for col in columns]
            values.append(record_id)
            
            cursor.execute(f'UPDATE "{child_table}" SET {set_clause} WHERE id=?', values)
            conn.commit()
            
            return True, "Related record updated"
        except Exception as e:
            return False, str(e)
        finally:
            conn.close()
    
    @staticmethod
    def delete_related_record(child_table, record_id):
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        
        try:
            cursor.execute(f'DELETE FROM "{child_table}" WHERE id=?', (record_id,))
            conn.commit()
            return True, "Related record deleted"
        except Exception as e:
            return False, str(e)
        finally:
            conn.close()
    
    @staticmethod
    def get_parent_options(parent_table):
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute(f'PRAGMA table_info("{parent_table}")')
            columns = cursor.fetchall()
            
            name_column = 'id'
            for col in columns:
                if col[1].lower() in ['name', 'full_name', 'title', 'family_name', 'member_name']:
                    name_column = col[1]
                    break
            if len(columns) > 1 and name_column == 'id':
                name_column = columns[1][1]
            
            cursor.execute(f'SELECT id, "{name_column}" FROM "{parent_table}" ORDER BY id')
            options = cursor.fetchall()
            return options, name_column
        except Exception as e:
            return [], 'id'
        finally:
            conn.close()


class TableStructureDialog(tk.Toplevel):
    """Dialog to show detailed table structure - PASS DATABASE PATH DIRECTLY"""
    
    def __init__(self, parent, db_path, table_name):
        super().__init__(parent)
        self.parent = parent
        self.db_path = db_path  # Store the database path
        self.table_name = table_name
        self.analysis = None
        
        self.title(f"Table Structure: {table_name}")
        self.geometry("900x700")
        self.transient(parent)
        self.grab_set()
        
        self.load_and_display()
    
    def get_table_schema_direct(self):
        """Get schema directly using the stored db_path - NO reliance on DatabaseManager"""
        if not self.db_path or not os.path.exists(self.db_path):
            return None
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute(f'PRAGMA table_info("{self.table_name}")')
            columns = cursor.fetchall()
            
            if not columns:
                conn.close()
                return None
            
            pk_columns = [col[1] for col in columns if col[5] == 1]
            
            cursor.execute(f'PRAGMA foreign_key_list("{self.table_name}")')
            foreign_keys = cursor.fetchall()
            
            cursor.execute(f'SELECT COUNT(*) FROM "{self.table_name}"')
            row_count = cursor.fetchone()[0]
            
            schema = {
                'table_name': self.table_name,
                'columns': [],
                'primary_keys': pk_columns,
                'foreign_keys': [],
                'row_count': row_count,
            }
            
            for col in columns:
                schema['columns'].append({
                    'name': col[1],
                    'type': col[2],
                    'not_null': col[3] == 1,
                    'default_value': col[4],
                    'is_primary_key': col[5] == 1,
                })
            
            for fk in foreign_keys:
                schema['foreign_keys'].append({
                    'column': fk[3],
                    'references_table': fk[2],
                    'references_column': fk[4],
                    'on_delete': fk[5],
                    'on_update': fk[6]
                })
            
            conn.close()
            return schema
        except Exception as e:
            print(f"Error: {e}")
            return None
    
    def analyze_table_direct(self):
        """Analyze table directly using the stored db_path"""
        schema = self.get_table_schema_direct()
        if not schema:
            return None
        
        analysis = {
            'table_name': self.table_name,
            'has_primary_key': len(schema['primary_keys']) > 0,
            'primary_keys': schema['primary_keys'],
            'has_foreign_keys': len(schema['foreign_keys']) > 0,
            'foreign_keys': schema['foreign_keys'],
            'total_columns': len(schema['columns']),
            'row_count': schema['row_count'],
            'column_analysis': [],
            'suggestions': []
        }
        
        for col in schema['columns']:
            col_analysis = {
                'name': col['name'],
                'type': col['type'],
                'is_primary': col['is_primary_key'],
                'is_foreign': any(fk['column'] == col['name'] for fk in schema['foreign_keys']),
                'nullable': not col['not_null'],
                'has_default': col['default_value'] is not None
            }
            
            if col['name'].lower() == 'id' and not col['is_primary_key']:
                analysis['suggestions'].append(f"💡 Column '{col['name']}' looks like a primary key but is not defined as one")
            
            if col['name'].lower().endswith('_id') and not col_analysis['is_foreign']:
                analysis['suggestions'].append(f"🔗 Column '{col['name']}' might be a foreign key")
            
            analysis['column_analysis'].append(col_analysis)
        
        if not analysis['has_primary_key']:
            analysis['suggestions'].insert(0, "⚠️ No primary key defined. Consider adding an 'id' INTEGER PRIMARY KEY column")
        
        return analysis
    
    def load_and_display(self):
        loading = tk.Label(self, text="Analyzing table structure...", font=("Segoe UI", 12))
        loading.pack(expand=True, pady=50)
        self.update()
        
        self.analysis = self.analyze_table_direct()
        
        loading.destroy()
        
        if not self.analysis:
            error_frame = tk.Frame(self)
            error_frame.pack(expand=True, fill=tk.BOTH, padx=20, pady=20)
            tk.Label(error_frame, text="❌ Failed to analyze table", 
                    font=("Segoe UI", 14), fg="red").pack()
            tk.Label(error_frame, text=f"Table '{self.table_name}' may not exist or database not connected", 
                    font=("Segoe UI", 10), fg="#7f8c8d").pack(pady=10)
            tk.Label(error_frame, text=f"Database: {self.db_path}", 
                    font=("Segoe UI", 9), fg="#e74c3c").pack(pady=5)
            tk.Button(error_frame, text="Close", command=self.destroy, padx=20).pack(pady=20)
            return
        
        self.setup_ui()
    
    def setup_ui(self):
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        overview_frame = ttk.Frame(notebook)
        notebook.add(overview_frame, text="📊 Overview")
        self.setup_overview_tab(overview_frame)
        
        columns_frame = ttk.Frame(notebook)
        notebook.add(columns_frame, text="📋 Columns")
        self.setup_columns_tab(columns_frame)
        
        relations_frame = ttk.Frame(notebook)
        notebook.add(relations_frame, text="🔗 Relationships")
        self.setup_relations_tab(relations_frame)
        
        suggestions_frame = ttk.Frame(notebook)
        notebook.add(suggestions_frame, text="💡 Suggestions")
        self.setup_suggestions_tab(suggestions_frame)
        
        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Close", command=self.destroy, padx=20).pack()
    
    def setup_overview_tab(self, parent):
        info_frame = tk.Frame(parent)
        info_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        title_frame = tk.Frame(info_frame, bg="#2c3e50", padx=10, pady=10)
        title_frame.pack(fill=tk.X, pady=(0, 20))
        tk.Label(title_frame, text=f"📊 {self.table_name}", 
                font=("Segoe UI", 18, "bold"), fg="white", bg="#2c3e50").pack()
        
        stats_frame = tk.LabelFrame(info_frame, text="Statistics", font=("Segoe UI", 12, "bold"))
        stats_frame.pack(fill=tk.X, pady=10)
        
        stats = [
            ("Total Columns:", str(self.analysis['total_columns'])),
            ("Total Records:", f"{self.analysis['row_count']:,}"),
            ("Has Primary Key:", "✅ Yes" if self.analysis['has_primary_key'] else "❌ No"),
            ("Primary Key Column(s):", ", ".join(self.analysis['primary_keys']) if self.analysis['primary_keys'] else "None"),
            ("Has Foreign Keys:", "✅ Yes" if self.analysis['has_foreign_keys'] else "❌ No"),
        ]
        
        for label, value in stats:
            frame = tk.Frame(stats_frame)
            frame.pack(fill=tk.X, pady=5, padx=10)
            tk.Label(frame, text=label, font=("Segoe UI", 10, "bold"), width=20, anchor="w").pack(side=tk.LEFT)
            tk.Label(frame, text=value, font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=10)
        
        if self.analysis['primary_keys']:
            pk_frame = tk.LabelFrame(info_frame, text="🔑 Primary Key Information", font=("Segoe UI", 12, "bold"), fg="#27ae60")
            pk_frame.pack(fill=tk.X, pady=10)
            for pk in self.analysis['primary_keys']:
                tk.Label(pk_frame, text=f"📍 {pk}", font=("Segoe UI", 11), fg="#27ae60").pack(anchor="w", padx=20, pady=5)
    
    def setup_columns_tab(self, parent):
        tree_frame = tk.Frame(parent)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scroll_y = tk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        scroll_x = tk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        
        columns = ('name', 'type', 'primary_key', 'foreign_key', 'nullable', 'has_default')
        tree = ttk.Treeview(tree_frame, columns=columns, show='headings',
                           yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        
        tree.heading('name', text='Column Name')
        tree.heading('type', text='Data Type')
        tree.heading('primary_key', text='Primary Key')
        tree.heading('foreign_key', text='Foreign Key')
        tree.heading('nullable', text='Nullable')
        tree.heading('has_default', text='Has Default')
        
        tree.column('name', width=150)
        tree.column('type', width=100)
        tree.column('primary_key', width=100)
        tree.column('foreign_key', width=100)
        tree.column('nullable', width=80)
        tree.column('has_default', width=100)
        
        scroll_y.config(command=tree.yview)
        scroll_x.config(command=tree.xview)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        tree.pack(fill=tk.BOTH, expand=True)
        
        for col_analysis in self.analysis['column_analysis']:
            tree.insert('', 'end', values=(
                col_analysis['name'],
                col_analysis['type'],
                '✅' if col_analysis['is_primary'] else '❌',
                '✅' if col_analysis['is_foreign'] else '❌',
                '✅' if col_analysis['nullable'] else '❌',
                '✅' if col_analysis['has_default'] else '❌'
            ))
    
    def setup_relations_tab(self, parent):
        text_widget = tk.Text(parent, wrap=tk.WORD, font=("Segoe UI", 11))
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        if self.analysis['foreign_keys']:
            text_widget.insert(tk.END, "🔗 FOREIGN KEY RELATIONSHIPS\n", "header")
            text_widget.insert(tk.END, "=" * 50 + "\n\n", "separator")
            for fk in self.analysis['foreign_keys']:
                text_widget.insert(tk.END, f"📌 {self.table_name}.{fk['column']}\n", "relation")
                text_widget.insert(tk.END, f"   ↓  REFERENCES  ↓\n", "arrow")
                text_widget.insert(tk.END, f"   {fk['references_table']}.{fk['references_column']}\n\n", "relation")
        else:
            text_widget.insert(tk.END, "⚠️ No foreign key relationships found\n\n", "warning")
        
        text_widget.tag_config("header", font=("Segoe UI", 12, "bold"), foreground="#2c3e50")
        text_widget.tag_config("relation", font=("Segoe UI", 10, "bold"), foreground="#2980b9")
        text_widget.tag_config("arrow", foreground="#e74c3c")
        text_widget.tag_config("warning", font=("Segoe UI", 11), foreground="#e74c3c")
        text_widget.tag_config("separator", foreground="#bdc3c7")
        text_widget.config(state=tk.DISABLED)
    
    def setup_suggestions_tab(self, parent):
        text_widget = tk.Text(parent, wrap=tk.WORD, font=("Segoe UI", 11))
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        if self.analysis['suggestions']:
            text_widget.insert(tk.END, "💡 SMART SUGGESTIONS\n", "header")
            text_widget.insert(tk.END, "=" * 50 + "\n\n", "separator")
            for i, suggestion in enumerate(self.analysis['suggestions'], 1):
                text_widget.insert(tk.END, f"{i}. {suggestion}\n\n", "suggestion")
        else:
            text_widget.insert(tk.END, "✅ No suggestions! Your table structure looks good.\n", "good")
        
        text_widget.tag_config("header", font=("Segoe UI", 14, "bold"), foreground="#2c3e50")
        text_widget.tag_config("suggestion", font=("Segoe UI", 11), foreground="#2980b9")
        text_widget.tag_config("good", font=("Segoe UI", 11), foreground="#27ae60")
        text_widget.tag_config("separator", foreground="#bdc3c7")
        text_widget.config(state=tk.DISABLED)


class DatabaseStructureAnalyzer:
    @staticmethod
    def analyze_database(db_path):
        if not os.path.exists(db_path):
            return None
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        tables = cursor.fetchall()
        
        analysis = {
            'db_name': os.path.basename(db_path),
            'db_size': f"{os.path.getsize(db_path) / 1024:.2f} KB",
            'tables': [],
            'relationships': [],
            'suggestions': []
        }
        
        for table in tables:
            table_name = table[0]
            cursor.execute(f'PRAGMA table_info("{table_name}")')
            columns = cursor.fetchall()
            cursor.execute(f'PRAGMA foreign_key_list("{table_name}")')
            foreign_keys = cursor.fetchall()
            cursor.execute(f'SELECT COUNT(*) FROM "{table_name}"')
            row_count = cursor.fetchone()[0]
            
            has_primary_key = any(col[5] == 1 for col in columns)
            
            analysis['tables'].append({
                'name': table_name,
                'column_count': len(columns),
                'row_count': row_count,
                'has_relations': len(foreign_keys) > 0,
                'has_primary_key': has_primary_key
            })
            
            for fk in foreign_keys:
                analysis['relationships'].append({
                    'child_table': table_name,
                    'child_column': fk[3],
                    'parent_table': fk[2],
                    'parent_column': fk[4]
                })
        
        conn.close()
        return analysis


class SmartTableSelectionDialog:
    """Enhanced dialog that shows database structure intelligently"""
    
    def __init__(self, parent, db_path):
        self.parent = parent
        self.db_path = db_path
        self.analysis = None
        self.selected_tables = []
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Database Structure Analysis")
        self.dialog.geometry("1000x750")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self.analyze_and_setup()
    
    def analyze_and_setup(self):
        loading_label = tk.Label(self.dialog, text="Analyzing database structure...", 
                                  font=("Segoe UI", 14), pady=50)
        loading_label.pack(expand=True)
        self.dialog.update()
        
        self.analysis = DatabaseStructureAnalyzer.analyze_database(self.db_path)
        loading_label.destroy()
        
        if not self.analysis:
            tk.Label(self.dialog, text="Failed to analyze database", 
                    font=("Segoe UI", 14), fg="red").pack(expand=True)
            return
        
        self.setup_ui()
    
    def setup_ui(self):
        notebook = ttk.Notebook(self.dialog)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        tables_frame = ttk.Frame(notebook)
        notebook.add(tables_frame, text="📋 Tables Overview")
        self.setup_tables_tab(tables_frame)
        
        relations_frame = ttk.Frame(notebook)
        notebook.add(relations_frame, text="🔗 Relationships")
        self.setup_relations_tab(relations_frame)
        
        suggestions_frame = ttk.Frame(notebook)
        notebook.add(suggestions_frame, text="💡 Smart Suggestions")
        self.setup_suggestions_tab(suggestions_frame)
        
        info_frame = ttk.Frame(notebook)
        notebook.add(info_frame, text="ℹ️ Database Info")
        self.setup_info_tab(info_frame)
        
        # Bottom buttons with Import All option
        btn_frame = tk.Frame(self.dialog)
        btn_frame.pack(pady=10)
        
        # Import All button
        tk.Button(btn_frame, text="📦 Import ALL Tables", 
                 bg="#27ae60", fg="white", font=("Segoe UI", 11, "bold"),
                 padx=20, pady=8, command=self.import_all).pack(side=tk.LEFT, padx=10)
        
        # Import Selected button
        tk.Button(btn_frame, text="✅ Import Selected Tables", 
                 bg="#2980b9", fg="white", font=("Segoe UI", 11, "bold"),
                 padx=20, pady=8, command=self.confirm).pack(side=tk.LEFT, padx=10)
        
        # Cancel button
        tk.Button(btn_frame, text="❌ Cancel", 
                 bg="#e74c3c", fg="white", font=("Segoe UI", 11),
                 padx=20, pady=8, command=self.cancel).pack(side=tk.LEFT, padx=10)
    
    def setup_tables_tab(self, parent):
        # Create canvas for scrolling
        canvas = tk.Canvas(parent)
        scrollbar = tk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.table_vars = {}
        self.table_info = {}  # Store table info for import
        
        # Header frame with Select All/Deselect All
        header_frame = tk.Frame(scrollable_frame)
        header_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Select All button
        select_all_btn = tk.Button(header_frame, text="✓ Select All", 
                                   bg="#27ae60", fg="white", font=("Segoe UI", 10, "bold"),
                                   padx=10, command=self.select_all)
        select_all_btn.pack(side=tk.LEFT, padx=5)
        
        # Deselect All button
        deselect_all_btn = tk.Button(header_frame, text="✗ Deselect All", 
                                     bg="#e74c3c", fg="white", font=("Segoe UI", 10, "bold"),
                                     padx=10, command=self.deselect_all)
        deselect_all_btn.pack(side=tk.LEFT, padx=5)
        
        # Selection counter
        self.selection_label = tk.Label(header_frame, text="Selected: 0 tables", 
                                        font=("Segoe UI", 10, "bold"), fg="#2980b9")
        self.selection_label.pack(side=tk.RIGHT, padx=10)
        
        # Separator
        separator = ttk.Separator(scrollable_frame, orient='horizontal')
        separator.pack(fill=tk.X, padx=10, pady=5)
        
        for table in self.analysis['tables']:
            table_name = table['name']
            self.table_info[table_name] = table
            
            # Table container
            table_container = tk.LabelFrame(scrollable_frame, text=f"📊 {table_name}", 
                                            font=("Segoe UI", 12, "bold"), padx=10, pady=10)
            table_container.pack(fill=tk.X, padx=10, pady=5)
            
            # Selection checkbox
            var = tk.BooleanVar()
            chk = tk.Checkbutton(table_container, text="Import this table", 
                                variable=var, font=("Segoe UI", 10),
                                command=lambda t=table_name, v=var: self.update_selection_count())
            chk.pack(anchor="w")
            self.table_vars[table_name] = var
            
            # Table stats frame
            stats_frame = tk.Frame(table_container)
            stats_frame.pack(fill=tk.X, pady=5)
            
            # Record count
            record_label = tk.Label(stats_frame, text=f"📊 Records: {table['row_count']:,}", 
                                    font=("Segoe UI", 10))
            record_label.pack(side=tk.LEFT, padx=10)
            
            # Column count
            column_label = tk.Label(stats_frame, text=f"📋 Columns: {table['column_count']}", 
                                    font=("Segoe UI", 10))
            column_label.pack(side=tk.LEFT, padx=10)
            
            # Primary Key indicator
            if table['has_primary_key']:
                pk_label = tk.Label(stats_frame, text="🔑 Has Primary Key", 
                                   font=("Segoe UI", 10, "bold"), fg="#27ae60")
                pk_label.pack(side=tk.LEFT, padx=10)
            else:
                pk_label = tk.Label(stats_frame, text="⚠️ No Primary Key", 
                                   font=("Segoe UI", 10, "bold"), fg="#e74c3c")
                pk_label.pack(side=tk.LEFT, padx=10)
            
            # Relations indicator
            if table['has_relations']:
                rel_label = tk.Label(stats_frame, text="🔗 Has Relations", 
                                    font=("Segoe UI", 10), fg="#2980b9")
                rel_label.pack(side=tk.LEFT, padx=10)
            
            # Button frame
            btn_frame2 = tk.Frame(table_container)
            btn_frame2.pack(pady=5)
            
            # View Structure button
            view_btn = tk.Button(btn_frame2, text="🔍 View Structure", 
                                bg="#9b59b6", fg="white", font=("Segoe UI", 9),
                                command=lambda t=table_name: self.view_table_structure(t))
            view_btn.pack(side=tk.LEFT, padx=5)
            
            # Preview Data button
            preview_btn = tk.Button(btn_frame2, text="👁 Preview Data", 
                                   bg="#3498db", fg="white", font=("Segoe UI", 9),
                                   command=lambda t=table_name: self.preview_table_data(t))
            preview_btn.pack(side=tk.LEFT, padx=5)
    
    def update_selection_count(self):
        """Update the selection counter"""
        selected = sum(1 for var in self.table_vars.values() if var.get())
        self.selection_label.config(text=f"Selected: {selected} tables")
    
    def select_all(self):
        """Select all tables"""
        for var in self.table_vars.values():
            var.set(True)
        self.update_selection_count()
    
    def deselect_all(self):
        """Deselect all tables"""
        for var in self.table_vars.values():
            var.set(False)
        self.update_selection_count()
    
    def import_all(self):
        """Import ALL tables from the database"""
        self.selected_tables = list(self.table_vars.keys())
        
        if not self.selected_tables:
            messagebox.showwarning("Warning", "No tables found to import!")
            return
        
        # Confirm import
        result = messagebox.askyesno("Confirm Import", 
                                    f"Are you sure you want to import ALL {len(self.selected_tables)} tables?\n\n"
                                    f"This will clear the current database and import all tables.")
        
        if result:
            self.dialog.destroy()
    
    def confirm(self):
        """Import selected tables only"""
        self.selected_tables = [name for name, var in self.table_vars.items() if var.get()]
        
        if not self.selected_tables:
            messagebox.showwarning("Warning", "Please select at least one table to import")
            return
        
        # Confirm import
        result = messagebox.askyesno("Confirm Import", 
                                    f"Are you sure you want to import {len(self.selected_tables)} selected table(s)?\n\n"
                                    f"This will clear the current database and import the selected tables.")
        
        if result:
            self.dialog.destroy()
    
    def cancel(self):
        self.selected_tables = []
        self.dialog.destroy()
    
    def view_table_structure(self, table_name):
        """View detailed table structure"""
        TableStructureDialog(self.dialog, self.db_path, table_name)
    
    def preview_table_data(self, table_name):
        """Preview table data"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(f'SELECT * FROM "{table_name}" LIMIT 10')
        rows = cursor.fetchall()
        
        cursor.execute(f'PRAGMA table_info("{table_name}")')
        columns = [col[1] for col in cursor.fetchall()]
        
        conn.close()
        
        preview = tk.Toplevel(self.dialog)
        preview.title(f"Preview: {table_name}")
        preview.geometry("800x400")
        
        tree_frame = tk.Frame(preview)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scroll_y = tk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        scroll_x = tk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        
        tree = ttk.Treeview(tree_frame, columns=columns, show='headings',
                           yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        
        scroll_y.config(command=tree.yview)
        scroll_x.config(command=tree.xview)
        
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=100)
        
        for row in rows:
            tree.insert('', 'end', values=row)
        
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        tree.pack(fill=tk.BOTH, expand=True)
        
        # Get total record count
        total_records = 0
        for table in self.analysis['tables']:
            if table['name'] == table_name:
                total_records = table['row_count']
                break
        
        tk.Label(preview, text=f"Showing {len(rows)} of {total_records} records", 
                font=("Segoe UI", 9)).pack(pady=5)
        tk.Button(preview, text="Close", command=preview.destroy).pack(pady=10)
    def view_table_structure(self, table_name):
        """View detailed table structure"""
        TableStructureDialog(self.dialog, self.db_path, table_name)
    def setup_relations_tab(self, parent):
        """Setup relationships tab"""
        text_widget = tk.Text(parent, wrap=tk.WORD, font=("Segoe UI", 10))
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        if self.analysis['relationships']:
            text_widget.insert(tk.END, "🔗 EXISTING RELATIONSHIPS\n", "header")
            text_widget.insert(tk.END, "=" * 50 + "\n\n", "separator")
            
            # Group relationships by parent table
            relations_by_parent = {}
            for rel in self.analysis['relationships']:
                parent = rel['parent_table']
                if parent not in relations_by_parent:
                    relations_by_parent[parent] = []
                relations_by_parent[parent].append(rel)
            
            for parent, rels in relations_by_parent.items():
                text_widget.insert(tk.END, f"📁 {parent}\n", "parent")
                for rel in rels:
                    text_widget.insert(tk.END, f"   └── {rel['child_table']}.{rel['child_column']}\n", "relation")
                text_widget.insert(tk.END, "\n", "separator")
        else:
            text_widget.insert(tk.END, "⚠️ No relationships found in this database.\n\n", "warning")
            text_widget.insert(tk.END, "💡 To create relationships:\n", "suggestion")
            text_widget.insert(tk.END, "   1. Import the parent table first\n", "instruction")
            text_widget.insert(tk.END, "   2. Click 'Create Relationship' button\n", "instruction")
            text_widget.insert(tk.END, "   3. Enter child table name and columns\n", "instruction")
        
        # Configure tags
        text_widget.tag_config("header", font=("Segoe UI", 12, "bold"), foreground="#2c3e50")
        text_widget.tag_config("parent", font=("Segoe UI", 11, "bold"), foreground="#2980b9")
        text_widget.tag_config("relation", font=("Segoe UI", 10), foreground="#27ae60")
        text_widget.tag_config("warning", font=("Segoe UI", 11), foreground="#e74c3c")
        text_widget.tag_config("suggestion", font=("Segoe UI", 11, "bold"), foreground="#9b59b6")
        text_widget.tag_config("instruction", foreground="#34495e")
        text_widget.tag_config("separator", foreground="#bdc3c7")
        
        text_widget.config(state=tk.DISABLED)
    
    def setup_suggestions_tab(self, parent):
        """Setup smart suggestions tab"""
        text_widget = tk.Text(parent, wrap=tk.WORD, font=("Segoe UI", 11))
        text_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Check for suggestions
        suggestions = []
        
        # Check for tables without primary keys
        tables_no_pk = [t for t in self.analysis['tables'] if not t['has_primary_key']]
        if tables_no_pk:
            suggestions.append("⚠️ Tables without Primary Keys:")
            for t in tables_no_pk:
                suggestions.append(f"   • {t['name']} - Add 'id INTEGER PRIMARY KEY' for better performance")
        
        # Check for empty tables
        empty_tables = [t for t in self.analysis['tables'] if t['row_count'] == 0]
        if empty_tables:
            suggestions.append("\n📌 Empty Tables:")
            for t in empty_tables:
                suggestions.append(f"   • {t['name']} - No records found")
        
        # Check for tables without relationships
        if len(self.analysis['tables']) > 1 and not self.analysis['relationships']:
            suggestions.append("\n🔗 No Relationships Found:")
            suggestions.append("   • Multiple tables detected but no foreign key relationships")
            suggestions.append("   • Use 'Create Relationship' button to link related tables")
        
        # General suggestions
        if len(self.analysis['tables']) == 1:
            suggestions.append("\n📊 Single Table Database:")
            suggestions.append("   • You can create related tables using the 'Create Relationship' button")
        
        text_widget.insert(tk.END, "💡 SMART SUGGESTIONS\n", "header")
        text_widget.insert(tk.END, "=" * 50 + "\n\n", "separator")
        
        if suggestions:
            for suggestion in suggestions:
                if suggestion.startswith("⚠️") or suggestion.startswith("\n📌") or suggestion.startswith("\n🔗") or suggestion.startswith("\n📊"):
                    text_widget.insert(tk.END, f"{suggestion}\n", "section")
                elif suggestion.startswith("   •"):
                    text_widget.insert(tk.END, f"{suggestion}\n", "bullet")
                else:
                    text_widget.insert(tk.END, f"{suggestion}\n", "suggestion")
        else:
            text_widget.insert(tk.END, "✅ No suggestions! Database structure looks good.\n", "good")
            text_widget.insert(tk.END, "\n📊 Best practices followed:\n", "header")
            text_widget.insert(tk.END, "   • All tables have primary keys\n", "check")
            text_widget.insert(tk.END, "   • Tables contain data\n", "check")
            if self.analysis['relationships']:
                text_widget.insert(tk.END, "   • Foreign key relationships established\n", "check")
        
        # Configure tags
        text_widget.tag_config("header", font=("Segoe UI", 14, "bold"), foreground="#2c3e50")
        text_widget.tag_config("section", font=("Segoe UI", 12, "bold"), foreground="#e74c3c")
        text_widget.tag_config("suggestion", font=("Segoe UI", 11), foreground="#2980b9")
        text_widget.tag_config("bullet", font=("Segoe UI", 11), foreground="#8e44ad")
        text_widget.tag_config("good", font=("Segoe UI", 11), foreground="#27ae60")
        text_widget.tag_config("check", font=("Segoe UI", 10), foreground="#27ae60")
        text_widget.tag_config("separator", foreground="#bdc3c7")
        
        text_widget.config(state=tk.DISABLED)
    
    def setup_info_tab(self, parent):
        """Setup database information tab"""
        info_frame = tk.Frame(parent)
        info_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Database header
        db_header = tk.Frame(info_frame, bg="#2c3e50", padx=10, pady=10)
        db_header.pack(fill=tk.X, pady=(0, 20))
        tk.Label(db_header, text="DATABASE INFORMATION", 
                font=("Segoe UI", 14, "bold"), fg="white", bg="#2c3e50").pack()
        
        # Database info grid
        info_grid = tk.Frame(info_frame)
        info_grid.pack(fill=tk.X, pady=10)
        
        info_items = [
            ("📁 Database Name:", self.analysis['db_name']),
            ("📏 Database Size:", self.analysis['db_size']),
            ("📊 Total Tables:", str(len(self.analysis['tables']))),
            ("🔗 Total Relationships:", str(len(self.analysis['relationships']))),
            ("📈 Total Records:", str(sum(t['row_count'] for t in self.analysis['tables']))),
            ("✅ Tables with PK:", str(sum(1 for t in self.analysis['tables'] if t['has_primary_key']))),
            ("❌ Tables without PK:", str(sum(1 for t in self.analysis['tables'] if not t['has_primary_key'])))
        ]
        
        for i, (label, value) in enumerate(info_items):
            frame = tk.Frame(info_grid)
            frame.pack(fill=tk.X, pady=5)
            tk.Label(frame, text=label, font=("Segoe UI", 11, "bold"), 
                    width=22, anchor="w").pack(side=tk.LEFT)
            tk.Label(frame, text=value, font=("Segoe UI", 11)).pack(side=tk.LEFT, padx=10)
        
        # Tables list
        tk.Label(info_frame, text="\n📋 TABLES LIST", font=("Segoe UI", 12, "bold"), 
                fg="#2c3e50").pack(anchor="w", pady=(20, 10))
        
        # Create treeview for tables
        tree_frame = tk.Frame(info_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        scroll_y = tk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        scroll_x = tk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        
        columns = ('name', 'records', 'columns', 'primary_key', 'relations')
        tree = ttk.Treeview(tree_frame, columns=columns, show='headings',
                           yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        
        tree.heading('name', text='Table Name')
        tree.heading('records', text='Records')
        tree.heading('columns', text='Columns')
        tree.heading('primary_key', text='Primary Key')
        tree.heading('relations', text='Relations')
        
        tree.column('name', width=200)
        tree.column('records', width=100)
        tree.column('columns', width=80)
        tree.column('primary_key', width=100)
        tree.column('relations', width=100)
        
        scroll_y.config(command=tree.yview)
        scroll_x.config(command=tree.xview)
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        tree.pack(fill=tk.BOTH, expand=True)
        
        for table in self.analysis['tables']:
            pk_status = "✅ Yes" if table['has_primary_key'] else "❌ No"
            rel_status = f"{len([r for r in self.analysis['relationships'] if r['child_table'] == table['name']])} relations"
            tree.insert('', 'end', values=(
                table['name'],
                f"{table['row_count']:,}",
                table['column_count'],
                pk_status,
                rel_status
            ))


# Keep all your existing classes: TableSelectionDialog, AddRecordDialog, 
# RelatedRecordsDialog, RelatedRecordDialog, MemberApp, main()
# They remain exactly the same as in your original code


class TableSelectionDialog:
    """Original dialog for selecting which table to import with checkboxes"""
    
    def __init__(self, parent, tables_info):
        self.parent = parent
        self.tables_info = tables_info
        self.selected_tables = []
        self.import_all = False
        self.checkboxes = {}
        
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("ሰንጠረዥ ምረጥ - Select Table")
        self.dialog.geometry("900x750")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self.setup_ui()
    
    def setup_ui(self):
        top_frame = tk.Frame(self.dialog, bg="#2c3e50", padx=15, pady=15)
        top_frame.pack(fill=tk.X)
        
        title = tk.Label(top_frame, text="የትኞቹን ሰንጠረዦች ማምጣት ይፈልጋሉ?", 
                         font=("Segoe UI", 14, "bold"), bg="#2c3e50", fg="white")
        title.pack(pady=5)
        
        inst_top = tk.Label(top_frame, text="ለማምጣት የሚፈልጉትን ሰንጠረዦች ምልክት ያድርጉ", 
                           font=("Segoe UI", 11), bg="#2c3e50", fg="#ecf0f1")
        inst_top.pack(pady=5)
        
        button_frame = tk.Frame(top_frame, bg="#2c3e50")
        button_frame.pack(pady=10)
        
        select_all_btn = tk.Button(button_frame, text="✓ ሁሉንም ምረጥ", 
                                   bg="#27ae60", fg="white",
                                   font=("Segoe UI", 11, "bold"), 
                                   padx=20, pady=8,
                                   command=self.select_all)
        select_all_btn.pack(side=tk.LEFT, padx=10)
        
        deselect_all_btn = tk.Button(button_frame, text="✗ ሁሉንም አቁም", 
                                     bg="#e74c3c", fg="white",
                                     font=("Segoe UI", 11, "bold"), 
                                     padx=20, pady=8,
                                     command=self.deselect_all)
        deselect_all_btn.pack(side=tk.LEFT, padx=10)
        
        self.import_btn = tk.Button(button_frame, text="📥 የተመረጡትን ሰንጠረዦች አምጣ", 
                                    bg="#2980b9", fg="white",
                                    font=("Segoe UI", 12, "bold"), 
                                    padx=30, pady=8,
                                    command=self.confirm)
        self.import_btn.pack(side=tk.LEFT, padx=10)
        
        cancel_btn = tk.Button(button_frame, text="ተወው", 
                               bg="#95a5a6", fg="white",
                               font=("Segoe UI", 11, "bold"), 
                               padx=20, pady=8,
                               command=self.cancel)
        cancel_btn.pack(side=tk.LEFT, padx=10)
        
        all_frame = tk.Frame(top_frame, bg="#34495e", padx=10, pady=8)
        all_frame.pack(fill=tk.X, pady=5)
        
        self.all_var = tk.BooleanVar()
        all_check = tk.Checkbutton(all_frame, text="✅ ሁሉንም ሰንጠረዦች አምጣ (Import ALL Tables)", 
                                   variable=self.all_var, font=("Segoe UI", 11, "bold"),
                                   bg="#34495e", fg="white", selectcolor="#34495e",
                                   command=self.on_all_toggle)
        all_check.pack(side=tk.LEFT, padx=10)
        
        self.selected_count_label = tk.Label(top_frame, text="", font=("Segoe UI", 11, "bold"), 
                                              bg="#2c3e50", fg="#f1c40f")
        self.selected_count_label.pack(pady=5)
        
        list_frame = tk.LabelFrame(self.dialog, text="የሰንጠረዦች ዝርዝር - Table List", 
                                    font=("Segoe UI", 12, "bold"), padx=10, pady=10)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        canvas = tk.Canvas(list_frame)
        scrollbar = tk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.table_vars = {}
        for table_name, info in self.tables_info.items():
            table_frame = tk.Frame(scrollable_frame, padx=10, pady=8, relief=tk.RIDGE, bd=1, bg="white")
            table_frame.pack(fill=tk.X, padx=5, pady=3)
            
            var = tk.BooleanVar()
            chk = tk.Checkbutton(table_frame, variable=var, bg="white",
                                 command=lambda t=table_name: self.on_checkbox_click(t))
            chk.pack(side=tk.LEFT, padx=5)
            self.table_vars[table_name] = var
            
            info_text = f"📊 {table_name}  ({info['rows']:,} ረድፎች, {info['columns']} አምዶች)"
            label = tk.Label(table_frame, text=info_text, font=("Segoe UI", 10, "bold"), 
                            bg="white", anchor="w", width=50)
            label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
            
            preview_btn = tk.Button(table_frame, text="👁 ቅድመ እይታ", 
                                    bg="#3498db", fg="white", font=("Segoe UI", 9),
                                    command=lambda t=table_name: self.show_preview(t))
            preview_btn.pack(side=tk.RIGHT, padx=5)
            
            self.checkboxes[table_name] = {'frame': table_frame, 'var': var, 'info': info}
        
        preview_frame = tk.LabelFrame(self.dialog, text="ቅድመ እይታ - Preview (ለማየት በ'ቅድመ እይታ' ቁልፍ ይጫኑ)", 
                                       font=("Segoe UI", 11, "bold"))
        preview_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        self.preview_text = tk.Text(preview_frame, height=8, font=("Segoe UI", 10), wrap=tk.NONE)
        self.preview_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        preview_scroll_y = tk.Scrollbar(preview_frame, orient=tk.VERTICAL, command=self.preview_text.yview)
        preview_scroll_x = tk.Scrollbar(preview_frame, orient=tk.HORIZONTAL, command=self.preview_text.xview)
        self.preview_text.config(yscrollcommand=preview_scroll_y.set, xscrollcommand=preview_scroll_x.set)
        preview_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        preview_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.preview_text.insert(tk.END, "👈 ለማየት በሚፈልጉት ሰንጠረዥ ላይ 'ቅድመ እይታ' ቁልፍን ይጫኑ")
    
    def on_checkbox_click(self, table_name):
        self.update_selected_count()
        if not self.table_vars[table_name].get():
            self.all_var.set(False)
    
    def on_all_toggle(self):
        if self.all_var.get():
            self.select_all()
        else:
            self.deselect_all()
    
    def select_all(self):
        for var in self.table_vars.values():
            var.set(True)
        self.all_var.set(True)
        self.update_selected_count()
        if self.table_vars:
            first_table = list(self.table_vars.keys())[0]
            self.show_preview(first_table)
    
    def deselect_all(self):
        for var in self.table_vars.values():
            var.set(False)
        self.all_var.set(False)
        self.update_selected_count()
        self.preview_text.delete(1.0, tk.END)
        self.preview_text.insert(tk.END, "👈 ለማየት በሚፈልጉት ሰንጠረዥ ላይ 'ቅድመ እይታ' ቁልፍን ይጫኑ")
    
    def update_selected_count(self):
        selected = [name for name, var in self.table_vars.items() if var.get()]
        count = len(selected)
        if count > 0:
            self.selected_count_label.config(text=f"✅ {count} ሰንጠረዦች ተመርጠዋል")
        else:
            self.selected_count_label.config(text="")
    
    def show_preview(self, table_name):
        info = self.tables_info[table_name]
        
        self.preview_text.delete(1.0, tk.END)
        self.preview_text.insert(tk.END, f"ሰንጠረዥ: {table_name}\n")
        self.preview_text.insert(tk.END, f"አምዶች: {info['columns']}\n")
        self.preview_text.insert(tk.END, f"ረድፎች: {info['rows']:,}\n")
        self.preview_text.insert(tk.END, "=" * 60 + "\n\n")
        self.preview_text.insert(tk.END, "ቅድመ እይታ (የመጀመሪያ 5 ረድፎች):\n\n")
        
        if info['samples']:
            headers = info['column_names'][:8]
            header_line = " | ".join(headers)
            self.preview_text.insert(tk.END, header_line + "\n")
            self.preview_text.insert(tk.END, "-" * min(len(header_line), 80) + "\n")
            
            for row in info['samples'][:5]:
                row_values = [str(val)[:25] for val in row[:8]]
                self.preview_text.insert(tk.END, " | ".join(row_values) + "\n")
    
    def confirm(self):
        if self.all_var.get():
            self.import_all = True
            self.selected_tables = list(self.table_vars.keys())
        else:
            self.selected_tables = [name for name, var in self.table_vars.items() if var.get()]
            self.import_all = False
            
            if not self.selected_tables:
                messagebox.showwarning("ማስጠንቀቂያ", 
                                      "እባክዎ ቢያንስ አንድ ሰንጠረዥ ይምረጡ!")
                return
        
        self.dialog.destroy()
    
    def cancel(self):
        self.selected_tables = []
        self.import_all = False
        self.dialog.destroy()


class AddRecordDialog(tk.Toplevel):
    """Dialog for adding/editing records in dynamic table"""
    
    def __init__(self, parent, columns, callback, record_id=None, record_data=None):
        super().__init__(parent)
        self.parent = parent
        self.columns = columns
        self.callback = callback
        self.record_id = record_id
        self.record_data = record_data
        self.continue_adding = False
        
        if record_id:
            self.title(f"እርምጃ ማስተካከል - {record_id}")
        else:
            self.title("አዲስ እርምጃ መመዝገቢያ")
        
        self.geometry("650x550")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        
        self.setup_ui()
        if self.record_data:
            self.populate_form()
    
    def get_next_id(self):
        if not DatabaseManager.current_table:
            return 1
        
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        cursor.execute(f'SELECT MAX(id) FROM "{DatabaseManager.current_table}"')
        max_id = cursor.fetchone()[0]
        conn.close()
        
        return (max_id or 0) + 1
    
    def setup_ui(self):
        main = tk.Frame(self, padx=20, pady=20)
        main.pack(fill=tk.BOTH, expand=True)
        
        if not self.record_id:
            next_id_frame = tk.Frame(main, bg="#e8f4fd", padx=10, pady=5)
            next_id_frame.pack(fill=tk.X, pady=(0, 10))
            next_id = self.get_next_id()
            tk.Label(next_id_frame, text=f"📌 ቀጣይ ቁጥር (Next ID): {next_id}", 
                    font=("Segoe UI", 11, "bold"), bg="#e8f4fd", fg="#2980b9").pack()
        
        canvas = tk.Canvas(main)
        scrollbar = tk.Scrollbar(main, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.entries = {}
        for i, col in enumerate(self.columns):
            frame = tk.Frame(scrollable_frame)
            frame.pack(fill=tk.X, pady=5)
            
            tk.Label(frame, text=col, font=("Segoe UI", 10, "bold"), width=20, anchor='w').pack(side=tk.LEFT, padx=5)
            entry = tk.Entry(frame, width=40, font=("Segoe UI", 10))
            entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
            self.entries[col] = entry
        
        btn_frame = tk.Frame(main)
        btn_frame.pack(pady=20)
        
        if not self.record_id:
            save_continue_btn = tk.Button(btn_frame, text="💾 አስቀምጥ እና ቀጥል", 
                                          bg="#f39c12", fg="white",
                                          font=("Segoe UI", 11, "bold"), 
                                          padx=20,
                                          command=self.save_and_continue)
            save_continue_btn.pack(side=tk.LEFT, padx=10)
        
        save_btn = tk.Button(btn_frame, text="💾 አስቀምጥ", 
                             bg="#27ae60", fg="white",
                             font=("Segoe UI", 11, "bold"), 
                             padx=20,
                             command=self.save)
        save_btn.pack(side=tk.LEFT, padx=10)
        
        cancel_btn = tk.Button(btn_frame, text="ተወው", 
                               bg="#e74c3c", fg="white",
                               font=("Segoe UI", 11), 
                               padx=20,
                               command=self.destroy)
        cancel_btn.pack(side=tk.LEFT, padx=10)
        
        if not self.record_id:
            inst_label = tk.Label(main, text="💡 በርካታ እርምጃዎችን ለመጨመር 'አስቀምጥ እና ቀጥል' ቁልፍን ይጠቀሙ", 
                                  font=("Segoe UI", 9), fg="#7f8c8d")
            inst_label.pack(pady=5)
    
    def populate_form(self):
        if self.record_data:
            for i, col in enumerate(self.columns):
                if i + 1 < len(self.record_data):
                    val = self.record_data[i + 1] or ''
                    self.entries[col].delete(0, tk.END)
                    self.entries[col].insert(0, str(val))
    
    def save(self):
        self.continue_adding = False
        self._do_save()
    
    def save_and_continue(self):
        self.continue_adding = True
        if self._do_save():
            for entry in self.entries.values():
                entry.delete(0, tk.END)
            if self.entries:
                list(self.entries.values())[0].focus()
            status_label = tk.Label(self, text="✅ ተቀምጧል! ቀጥል...", 
                                      font=("Segoe UI", 10), fg="#27ae60")
            status_label.pack(pady=5)
            self.after(2000, status_label.destroy)
    
    def _do_save(self):
        data = {}
        for col in self.columns:
            data[col] = self.entries[col].get().strip()
        
        if self.record_id:
            success, msg = DatabaseManager.update_record(self.record_id, data)
        else:
            success, msg = DatabaseManager.add_record(data)
        
        if success:
            if not self.continue_adding:
                messagebox.showinfo("ተሳክቷል", "ውሂብ በተሳካ ሁኔታ ተቀምጧል")
                self.callback()
                self.destroy()
            return True
        else:
            messagebox.showerror("ስህተት", msg)
            return False


class RelatedRecordsDialog(tk.Toplevel):
    """Dialog to view and manage related records"""
    
    def __init__(self, parent, parent_table, parent_id, parent_name, child_table):
        super().__init__(parent)
        self.parent = parent
        self.parent_table = parent_table
        self.parent_id = parent_id
        self.parent_name = parent_name
        self.child_table = child_table
        self.current_record_id = None
        
        self.title(f"Related Records: {child_table} for {parent_name}")
        self.geometry("900x600")
        self.transient(parent)
        self.grab_set()
        
        self.setup_ui()
        self.load_related_records()
    
    def setup_ui(self):
        header = tk.Frame(self, bg="#2c3e50", padx=10, pady=10)
        header.pack(fill=tk.X)
        
        tk.Label(header, text=f"📋 {self.child_table}", 
                font=("Segoe UI", 14, "bold"), fg="white", bg="#2c3e50").pack()
        tk.Label(header, text=f"Related to: {self.parent_name} (ID: {self.parent_id})", 
                font=("Segoe UI", 10), fg="#ecf0f1", bg="#2c3e50").pack()
        
        btn_frame = tk.Frame(self, pady=10)
        btn_frame.pack()
        
        tk.Button(btn_frame, text="➕ Add New", bg="#27ae60", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=15, pady=5,
                 command=self.add_related_record).pack(side=tk.LEFT, padx=5)
        
        tk.Button(btn_frame, text="✏ Edit", bg="#f39c12", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=15, pady=5,
                 command=self.edit_related_record).pack(side=tk.LEFT, padx=5)
        
        tk.Button(btn_frame, text="🗑 Delete", bg="#e74c3c", fg="white",
                 font=("Segoe UI", 10, "bold"), padx=15, pady=5,
                 command=self.delete_related_record).pack(side=tk.LEFT, padx=5)
        
        tk.Button(btn_frame, text="Close", bg="#95a5a6", fg="white",
                 font=("Segoe UI", 10), padx=15, pady=5,
                 command=self.destroy).pack(side=tk.LEFT, padx=5)
        
        tree_frame = tk.Frame(self)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scroll_y = tk.Scrollbar(tree_frame, orient=tk.VERTICAL)
        scroll_x = tk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        
        self.tree = ttk.Treeview(tree_frame, show='headings',
                                  yscrollcommand=scroll_y.set,
                                  xscrollcommand=scroll_x.set)
        
        scroll_y.config(command=self.tree.yview)
        scroll_x.config(command=self.tree.xview)
        
        scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        self.tree.bind('<Double-1>', lambda e: self.edit_related_record())
        self.tree.bind('<ButtonRelease-1>', self.on_select)
    
    def on_select(self, event):
        selected = self.tree.selection()
        if selected:
            values = self.tree.item(selected[0], 'values')
            if values:
                self.current_record_id = values[0]
    
    def load_related_records(self):
        records, columns = DatabaseManager.get_related_records(self.parent_table, self.parent_id, self.child_table)
        
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        if not records:
            self.tree['columns'] = []
            for widget in self.tree.master.winfo_children():
                if isinstance(widget, tk.Label):
                    widget.destroy()
            tk.Label(self.tree.master, text="No related records found", 
                    font=("Segoe UI", 12), fg="#7f8c8d").pack(expand=True)
            return
        
        for widget in self.tree.master.winfo_children():
            if isinstance(widget, tk.Label):
                widget.destroy()
        
        display_columns = ['id'] + [col for col in columns if col != 'id']
        self.tree['columns'] = display_columns
        
        for col in display_columns:
            self.tree.heading(col, text=col.replace('_', ' ').title())
            self.tree.column(col, width=120, minwidth=80)
        
        for record in records:
            self.tree.insert('', 'end', values=list(record))
    
    def add_related_record(self):
        dialog = RelatedRecordDialog(self, self.child_table, self.parent_table, self.parent_id, self.load_related_records)
        self.wait_window(dialog)
    
    def edit_related_record(self):
        if not self.current_record_id:
            messagebox.showwarning("Warning", "Please select a record to edit")
            return
        
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        cursor.execute(f'SELECT * FROM "{self.child_table}" WHERE id=?', (self.current_record_id,))
        record = cursor.fetchone()
        conn.close()
        
        if record:
            dialog = RelatedRecordDialog(self, self.child_table, self.parent_table, self.parent_id, 
                                         self.load_related_records, self.current_record_id, record)
            self.wait_window(dialog)
    
    def delete_related_record(self):
        if not self.current_record_id:
            messagebox.showwarning("Warning", "Please select a record to delete")
            return
        
        if messagebox.askyesno("Confirm Delete", f"Delete this record from {self.child_table}?"):
            success, msg = DatabaseManager.delete_related_record(self.child_table, self.current_record_id)
            if success:
                messagebox.showinfo("Success", msg)
                self.load_related_records()
            else:
                messagebox.showerror("Error", msg)


class RelatedRecordDialog(tk.Toplevel):
    """Dialog for adding/editing related records"""
    
    def __init__(self, parent, child_table, parent_table, parent_id, callback, record_id=None, record_data=None):
        super().__init__(parent)
        self.parent = parent
        self.child_table = child_table
        self.parent_table = parent_table
        self.parent_id = parent_id
        self.callback = callback
        self.record_id = record_id
        self.record_data = record_data
        
        if record_id:
            self.title(f"Edit Record in {child_table}")
        else:
            self.title(f"Add Record to {child_table}")
        
        self.geometry("600x500")
        self.transient(parent)
        self.grab_set()
        
        self.setup_ui()
        if self.record_data:
            self.populate_form()
    
    def setup_ui(self):
        main = tk.Frame(self, padx=20, pady=20)
        main.pack(fill=tk.BOTH, expand=True)
        
        canvas = tk.Canvas(main)
        scrollbar = tk.Scrollbar(main, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        cursor.execute(f'PRAGMA table_info("{self.child_table}")')
        columns_info = cursor.fetchall()
        
        cursor.execute(f'PRAGMA foreign_key_list("{self.child_table}")')
        fks = cursor.fetchall()
        foreign_key_col = None
        for fk in fks:
            if fk[2] == self.parent_table:
                foreign_key_col = fk[3]
                break
        conn.close()
        
        self.display_columns = [col[1] for col in columns_info if col[1] not in ['id', foreign_key_col]]
        
        self.entries = {}
        for col in self.display_columns:
            frame = tk.Frame(scrollable_frame)
            frame.pack(fill=tk.X, pady=5)
            
            tk.Label(frame, text=col.replace('_', ' ').title(), 
                    font=("Segoe UI", 10, "bold"), width=20, anchor='w').pack(side=tk.LEFT, padx=5)
            
            entry = tk.Entry(frame, width=40, font=("Segoe UI", 10))
            entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
            self.entries[col] = entry
        
        btn_frame = tk.Frame(main)
        btn_frame.pack(pady=20)
        
        tk.Button(btn_frame, text="Save", bg="#27ae60", fg="white",
                 font=("Segoe UI", 11, "bold"), padx=20,
                 command=self.save).pack(side=tk.LEFT, padx=10)
        
        tk.Button(btn_frame, text="Cancel", bg="#e74c3c", fg="white",
                 font=("Segoe UI", 11), padx=20,
                 command=self.destroy).pack(side=tk.LEFT, padx=10)
    
    def populate_form(self):
        if self.record_data:
            for i, col in enumerate(self.display_columns):
                idx = i + 1
                if idx < len(self.record_data):
                    val = self.record_data[idx] or ''
                    self.entries[col].delete(0, tk.END)
                    self.entries[col].insert(0, str(val))
    
    def save(self):
        data = {}
        for col in self.display_columns:
            data[col] = self.entries[col].get().strip()
        
        if self.record_id:
            success, msg = DatabaseManager.update_related_record(self.child_table, self.record_id, data)
        else:
            conn = sqlite3.connect(DatabaseManager.current_db_path)
            cursor = conn.cursor()
            cursor.execute(f'PRAGMA foreign_key_list("{self.child_table}")')
            fks = cursor.fetchall()
            foreign_key_col = None
            for fk in fks:
                if fk[2] == self.parent_table:
                    foreign_key_col = fk[3]
                    break
            conn.close()
            
            if foreign_key_col:
                success, msg = DatabaseManager.add_related_record(
                    self.child_table, data, foreign_key_col, self.parent_id
                )
            else:
                success, msg = False, "Foreign key column not found"
        
        if success:
            messagebox.showinfo("Success", msg)
            self.callback()
            self.destroy()
        else:
            messagebox.showerror("Error", msg)


class MemberApp:
    def __init__(self, root):
        self.root = root
        self.root.title("የአባላት አስተዳደር ሥርዓት - Dynamic CSV/DB Importer with CRUD")
        self.root.geometry("1400x800")
        
        self.current_columns = []
        self.current_table_name = None
        self.current_file_path = None
        
        self.setup_ui()
        DatabaseManager.detect_relationships()
    
    def setup_ui(self):
        header = tk.Frame(self.root, bg="#2c3e50", height=120)
        header.pack(fill=tk.X)
        
        title = tk.Label(header, text="📋 የአባላት አስተዳደር ሥርዓት", 
                        font=("Segoe UI", 22, "bold"), bg="#2c3e50", fg="white")
        title.pack(pady=10)
        
        button_panel = tk.Frame(header, bg="#2c3e50")
        button_panel.pack(pady=10)
        
        self.add_btn = tk.Button(button_panel, text="➕ አዲስ እርምጃ", 
                                  bg="#27ae60", fg="white", 
                                  font=("Segoe UI", 11, "bold"), 
                                  padx=15, pady=8,
                                  command=self.open_add_record,
                                  state=tk.DISABLED)
        self.add_btn.pack(side=tk.LEFT, padx=5)
        
        self.edit_btn = tk.Button(button_panel, text="✏ አርትዕ", 
                                   bg="#f39c12", fg="white", 
                                   font=("Segoe UI", 11, "bold"), 
                                   padx=15, pady=8,
                                   command=self.edit_record,
                                   state=tk.DISABLED)
        self.edit_btn.pack(side=tk.LEFT, padx=5)
        
        self.delete_btn = tk.Button(button_panel, text="🗑 ሰርዝ", 
                                     bg="#e74c3c", fg="white", 
                                     font=("Segoe UI", 11, "bold"), 
                                     padx=15, pady=8,
                                     command=self.delete_record,
                                     state=tk.DISABLED)
        self.delete_btn.pack(side=tk.LEFT, padx=5)
        
        self.refresh_btn = tk.Button(button_panel, text="🔄 አድስ", 
                                      bg="#3498db", fg="white", 
                                      font=("Segoe UI", 11, "bold"), 
                                      padx=15, pady=8,
                                      command=self.refresh_data,
                                      state=tk.DISABLED)
        self.refresh_btn.pack(side=tk.LEFT, padx=5)
        
        self.import_csv_btn = tk.Button(button_panel, text="📂 CSV ፋይል አምጣ", 
                                         bg="#2980b9", fg="white", 
                                         font=("Segoe UI", 11, "bold"), 
                                         padx=15, pady=8,
                                         command=self.import_csv_file)
        self.import_csv_btn.pack(side=tk.LEFT, padx=5)
        
        self.import_db_btn = tk.Button(button_panel, text="🗄️ ዳታቤዝ ፋይል አምጣ", 
                                        bg="#1abc9c", fg="white", 
                                        font=("Segoe UI", 11, "bold"), 
                                        padx=15, pady=8,
                                        command=self.import_database_file)
        self.import_db_btn.pack(side=tk.LEFT, padx=5)
        
        self.rel_btn = tk.Button(button_panel, text="🔗 ዝምድና ፍጠር", 
                                  bg="#9b59b6", fg="white", 
                                  font=("Segoe UI", 11, "bold"), 
                                  padx=15, pady=8,
                                  command=self.create_relationship,
                                  state=tk.DISABLED)
        self.rel_btn.pack(side=tk.LEFT, padx=5)
        
        self.clear_btn = tk.Button(button_panel, text="🗑 ሁሉንም አጥፋ", 
                                    bg="#e74c3c", fg="white", 
                                    font=("Segoe UI", 11), 
                                    padx=15, pady=8,
                                    command=self.clear_all_data)
        self.clear_btn.pack(side=tk.LEFT, padx=5)
        
        control = tk.Frame(self.root, bg="#ecf0f1", padx=15, pady=12)
        control.pack(fill=tk.X)
        
        self.file_label = tk.Label(control, text="ምንም ፋይል አልተመረጠም", 
                                    bg="#ecf0f1", font=("Segoe UI", 10, "bold"), fg="#e74c3c")
        self.file_label.pack(side=tk.LEFT, padx=10)
        
        self.search_frame = tk.Frame(control, bg="#ecf0f1")
        tk.Label(self.search_frame, text="🔍 ፈልግ:", bg="#ecf0f1", font=("Segoe UI", 11)).pack(side=tk.LEFT, padx=5)
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(self.search_frame, textvariable=self.search_var, width=30, font=("Segoe UI", 11))
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_var.trace('w', lambda *a: self.refresh_data())
        self.search_frame.pack(side=tk.RIGHT, padx=10)
        self.search_frame.pack_forget()
        
        self.export_btn = tk.Button(control, text="📎 ወደ ኤክሴል ላክ", bg="#3498db", fg="white", 
                                     font=("Segoe UI", 10), command=self.export_data)
        self.export_btn.pack(side=tk.RIGHT, padx=5)
        self.export_btn.pack_forget()
        
        self.stats_label = tk.Label(control, text="", bg="#ecf0f1", font=("Segoe UI", 11))
        self.stats_label.pack(side=tk.RIGHT, padx=15)
        
        self.main_frame = tk.Frame(self.root, bg="#f5f6fa")
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        self.welcome_frame = tk.Frame(self.main_frame, bg="#f5f6fa")
        self.welcome_frame.pack(fill=tk.BOTH, expand=True)
        
        welcome_text = """📂 እንኳን ደህና መጡ!

ይህ መተግበሪያ ማንኛውንም CSV ወይም ዳታቤዝ ፋይል ማምጣት ይችላል

👇 ለመጀመር:

📂 CSV ፋይል ካለዎት: 'CSV ፋይል አምጣ' ቁልፍን ይጫኑ
🗄️ ዳታቤዝ ፋይል ካለዎት: 'ዳታቤዝ ፋይል አምጣ' ቁልፍን ይጫኑ

🔗 ዝምድና ለመፍጠር: በመጀመሪያ ወላጅ ሰንጠረዥ ጫንዎት, ከዚያ 'ዝምድና ፍጠር' ይጫኑ

ውሂቡ ከጫነ በኋላ አዲስ እርምጃ መጨመር፣ ማስተካከል እና መሰረዝ ይችላሉ"""
        
        welcome_label = tk.Label(self.welcome_frame, text=welcome_text, 
                                  font=("Segoe UI", 12), bg="#f5f6fa", fg="#7f8c8d",
                                  justify=tk.CENTER)
        welcome_label.pack(expand=True)
        
        self.table_frame = tk.Frame(self.main_frame)
        self.scroll_y = tk.Scrollbar(self.table_frame, orient=tk.VERTICAL)
        self.scroll_x = tk.Scrollbar(self.table_frame, orient=tk.HORIZONTAL)
        self.tree = ttk.Treeview(self.table_frame, show='headings',
                                  yscrollcommand=self.scroll_y.set, 
                                  xscrollcommand=self.scroll_x.set)
        
        self.scroll_y.config(command=self.tree.yview)
        self.scroll_x.config(command=self.tree.xview)
        
        self.tree.bind('<Double-1>', self.edit_record)
        self.tree.bind('<Button-3>', self.show_context_menu)
        
        self.status = tk.Label(self.root, text="ዝግጁ | እባክዎ ፋይል ይምረጡ", 
                                bd=1, relief=tk.SUNKEN, anchor=tk.W, font=("Segoe UI", 10))
        self.status.pack(side=tk.BOTTOM, fill=tk.X)
    
    def import_csv_file(self):
        file_path = filedialog.askopenfilename(
            title="CSV ፋይል ምረጥ",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if file_path:
            self.perform_import(file_path, 'csv')
    
    def import_database_file(self):
        """Import database file with smart structure analysis"""
        file_path = filedialog.askopenfilename(
            title="ዳታቤዝ ፋይል ምረጥ",
            filetypes=[("Database files", "*.db"), ("SQLite files", "*.sqlite"), ("All files", "*.*")]
        )
        
        if not file_path:
            return
        
        selection_dialog = SmartTableSelectionDialog(self.root, file_path)
        self.root.wait_window(selection_dialog.dialog)
        
        selected_tables = selection_dialog.selected_tables
        
        if selected_tables:
            self.perform_import(file_path, 'db', selected_tables, import_all=False)
    
    def perform_import(self, file_path, file_type, tables=None, import_all=False):
        try:
            self.status.config(text="በመጫን ላይ... እባክዎ ይጠብቁ")
            self.root.update()
            
            file_display_name = os.path.basename(file_path)
            
            if file_type == 'csv':
                DatabaseManager.clear_database()
                DatabaseManager.set_database_path('members.db')
                table_name, columns, rows = DatabaseManager.import_csv(file_path)
                self.current_columns = columns
                self.current_table_name = table_name
                
                self.show_data_table()
                self.file_label.config(text=f"📁 {file_display_name}", fg="#27ae60")
                self.search_frame.pack(side=tk.RIGHT, padx=10)
                self.export_btn.pack(side=tk.RIGHT, padx=5)
                
                self.add_btn.config(state=tk.NORMAL)
                self.edit_btn.config(state=tk.NORMAL)
                self.delete_btn.config(state=tk.NORMAL)
                self.refresh_btn.config(state=tk.NORMAL)
                self.rel_btn.config(state=tk.NORMAL)
                
                messagebox.showinfo("ተሳክቷል", 
                    f"✅ {rows} እርምጃዎች በተሳካ ሁኔታ ተልከዋል!\n\n"
                    f"📋 {len(columns)} አምዶች ተገኝተዋል")
                
                self.refresh_data()
                self.update_status_bar()
                
            else:  # db import
                if tables and len(tables) > 0:
                    DatabaseManager.clear_database()
                    DatabaseManager.set_database_path('members.db')
                    
                    imported_tables = []
                    total_rows = 0
                    first_table_columns = None
                    first_table_name = None
                    
                    for idx, table_name in enumerate(tables):
                        try:
                            self.status.config(text=f"በመጫን ላይ... {table_name} ({idx+1}/{len(tables)})")
                            self.root.update()
                            
                            imported_name, columns, rows = DatabaseManager.import_table_from_db(file_path, table_name)
                            imported_tables.append(imported_name)
                            total_rows += rows
                            
                            if idx == 0:
                                first_table_columns = columns
                                first_table_name = imported_name
                                
                        except Exception as e:
                            messagebox.showwarning("ማስጠንቀቂያ", f"Failed to import table '{table_name}': {str(e)}")
                    
                    if imported_tables:
                        self.current_columns = first_table_columns
                        self.current_table_name = first_table_name
                        DatabaseManager.set_current_table(first_table_name, first_table_columns)
                        
                        self.show_data_table()
                        
                        if len(imported_tables) == 1:
                            self.file_label.config(text=f"📁 {file_display_name} → {imported_tables[0]}", fg="#27ae60")
                            messagebox.showinfo("ተሳክቷል", 
                                f"✅ {total_rows} እርምጃዎች በተሳካ ሁኔታ ተልከዋል!\n\n"
                                f"📋 {len(first_table_columns)} አምዶች ተገኝተዋል")
                        else:
                            self.file_label.config(text=f"📁 {file_display_name} → {len(imported_tables)} tables", fg="#27ae60")
                            table_list = "\n".join([f"   • {t}" for t in imported_tables[:5]])
                            if len(imported_tables) > 5:
                                table_list += f"\n   • ... and {len(imported_tables) - 5} more"
                            
                            messagebox.showinfo("ተሳክቷል", 
                                f"✅ {len(imported_tables)} ሰንጠረዦች በተሳካ ሁኔታ ተልከዋል!\n\n"
                                f"📊 ጠቅላላ ረድፎች: {total_rows}\n\n"
                                f"📋 የተላኩ ሰንጠረዦች:\n{table_list}")
                        
                        self.search_frame.pack(side=tk.RIGHT, padx=10)
                        self.export_btn.pack(side=tk.RIGHT, padx=5)
                        
                        self.add_btn.config(state=tk.NORMAL)
                        self.edit_btn.config(state=tk.NORMAL)
                        self.delete_btn.config(state=tk.NORMAL)
                        self.refresh_btn.config(state=tk.NORMAL)
                        self.rel_btn.config(state=tk.NORMAL)
                        
                        if len(imported_tables) > 1:
                            self.create_table_selector(imported_tables)
                        elif hasattr(self, 'table_selector_frame') and self.table_selector_frame:
                            self.table_selector_frame.destroy()
                            self.table_selector_frame = None
                        
                        self.refresh_data()
                        self.update_status_bar()
                    else:
                        messagebox.showwarning("ማስጠንቀቂያ", "No tables were successfully imported!")
                        return
                else:
                    messagebox.showwarning("ማስጠንቀቂያ", "ምንም ሰንጠረዥ አልተመረጠም!")
                    return
            
            self.status.config(text=f"ዝግጁ | ውሂብ በተሳካ ሁኔታ ተጭኗል")
            
        except Exception as e:
            messagebox.showerror("ስህተት", f"ፋይሉን ማምጣት አልተቻለም:\n{str(e)}")
            self.status.config(text="ዝግጁ | ስህተት ተከስቷል")

    def create_table_selector(self, tables):
        """Create a dropdown to switch between imported tables"""
        if hasattr(self, 'table_selector_frame') and self.table_selector_frame:
            self.table_selector_frame.destroy()
        
        self.table_selector_frame = tk.Frame(self.root, bg="#ecf0f1", padx=10, pady=5)
        
        control_frame = None
        for child in self.root.winfo_children():
            if isinstance(child, tk.Frame):
                for c in child.winfo_children():
                    if isinstance(c, tk.Frame) and c.cget("bg") == "#ecf0f1":
                        control_frame = c
                        break
            if control_frame:
                break
        
        if control_frame:
            self.table_selector_frame.pack(fill=tk.X, before=control_frame)
        else:
            self.table_selector_frame.pack(fill=tk.X)
        
        tk.Label(self.table_selector_frame, text="📋 Switch Table:", bg="#ecf0f1", 
                font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT, padx=5)
        
        self.table_selector_var = tk.StringVar()
        self.table_selector = ttk.Combobox(self.table_selector_frame, textvariable=self.table_selector_var, 
                                            values=tables, width=40, state="readonly")
        self.table_selector.pack(side=tk.LEFT, padx=5)
        self.table_selector.bind('<<ComboboxSelected>>', self.on_table_switch)
        
        tk.Label(self.table_selector_frame, text=f"({len(tables)} tables imported)", 
                bg="#ecf0f1", font=("Segoe UI", 9), fg="#27ae60").pack(side=tk.LEFT, padx=10)
        
        if tables:
            self.table_selector.set(tables[0])

    def on_table_switch(self, event=None):
        """Handle table switching - dynamically update columns for each table"""
        table_name = self.table_selector_var.get()
        if not table_name:
            return
        
        try:
            # Get ALL columns for the selected table
            conn = sqlite3.connect(DatabaseManager.current_db_path)
            cursor = conn.cursor()
            cursor.execute(f'PRAGMA table_info("{table_name}")')
            columns_info = cursor.fetchall()
            columns = [col[1] for col in columns_info]  # Get ALL columns
            conn.close()
            
            # Update current table info
            self.current_columns = columns
            self.current_table_name = table_name
            DatabaseManager.set_current_table(table_name, columns)
            
            # CRITICAL: Rebuild the treeview with the new columns
            self.refresh_treeview_columns()
            
            # Refresh data
            self.refresh_data()
            self.update_status_bar()
            self.status.config(text=f"ዝግጁ | ሰንጠረዥ ተቀይሯል: {table_name} ({len(columns)} አምዶች)")
            
        except Exception as e:
            messagebox.showerror("ስህተት", f"Failed to switch table: {str(e)}")
    
    def refresh_treeview_columns(self):
        """Dynamically rebuild the treeview with current table's columns"""
        # Clear existing treeview
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Remove all existing columns
        self.tree['columns'] = []
        for col in self.tree['columns']:
            self.tree.heading(col, text='')
        
        # Set new columns (ALL columns from current table)
        display_columns = self.current_columns
        self.tree['columns'] = display_columns
        
        # Configure each column
        for i, col in enumerate(display_columns):
            # Use column name as header
            header_text = col
            self.tree.heading(col, text=header_text)
            self.tree.column(col, width=120, minwidth=80)
    def show_data_table(self):
        """Show the data table with ALL columns from current table"""
        self.welcome_frame.pack_forget()
        self.table_frame.pack(fill=tk.BOTH, expand=True)
        self.scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # Use ALL columns from current table (no ID assumption)
        display_columns = self.current_columns
        self.tree['columns'] = display_columns
        
        for i, col in enumerate(display_columns):
            header_text = col
            self.tree.heading(col, text=header_text)
            self.tree.column(col, width=120, minwidth=80)
    def refresh_data(self):
        """Refresh the table with current data - show ALL columns"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        if not DatabaseManager.current_table:
            return
        
        rows, columns = DatabaseManager.get_current_data(self.search_var.get())
        
        for row in rows:
            self.tree.insert('', 'end', values=list(row))
        
        total = len(rows)
        self.stats_label.config(text=f"📊 ጠቅላላ: {total} እርምጃዎች | 📋 አምዶች: {len(columns)}")
        self.update_status_bar()
    
    def update_status_bar(self):
        if DatabaseManager.current_table:
            conn = sqlite3.connect(DatabaseManager.current_db_path)
            cursor = conn.cursor()
            cursor.execute(f'SELECT COUNT(*) FROM "{DatabaseManager.current_table}"')
            count = cursor.fetchone()[0]
            
            # Check if 'id' column exists before using it
            cursor.execute(f'PRAGMA table_info("{DatabaseManager.current_table}")')
            columns = cursor.fetchall()
            has_id_column = any(col[1].lower() == 'id' for col in columns)
            
            if has_id_column:
                cursor.execute(f'SELECT MAX(id) FROM "{DatabaseManager.current_table}"')
                max_id = cursor.fetchone()[0] or 0
                next_id_info = f" | 🔢 ቀጣይ ቁጥር: {max_id + 1}"
            else:
                next_id_info = ""
            
            conn.close()
            
            rel_info = ""
            if DatabaseManager.current_table in DatabaseManager.relationships:
                rel_info = " | 🔗 Has Related Tables"
            
            self.status.config(text=f"📊 ጠቅላላ: {count} እርምጃዎች{next_id_info}{rel_info} | ዝግጁ")
        else:
            self.status.config(text="ዝግጁ | እባክዎ ፋይል ይምረጡ")
    
    def open_add_record(self):
        if not self.current_columns:
            messagebox.showwarning("ማስጠንቀቂያ", "እባክዎ በመጀመሪያ ፋይል ያምጡ")
            return
        
        # Check if table has an 'id' column (if not, we can't auto-increment)
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        cursor.execute(f'PRAGMA table_info("{DatabaseManager.current_table}")')
        columns = cursor.fetchall()
        has_id = any(col[1].lower() == 'id' for col in columns)
        conn.close()
        
        if not has_id:
            messagebox.showwarning("ማስጠንቀቂያ", 
                                  "This table doesn't have an 'id' column.\n"
                                  "Add Record is only supported for tables with an 'id' column.")
            return
        
        dialog = AddRecordDialog(self.root, self.current_columns, self.refresh_data)
        self.root.wait_window(dialog)
        self.update_status_bar()
    
    def edit_record(self, event=None):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("ማስጠንቀቂያ", "እባክዎ ለማስተካከል አንድ እርምጃ ይምረጡ")
            return
        
        # Check if table has an 'id' column
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        cursor.execute(f'PRAGMA table_info("{DatabaseManager.current_table}")')
        columns = cursor.fetchall()
        has_id = any(col[1].lower() == 'id' for col in columns)
        conn.close()
        
        if not has_id:
            messagebox.showwarning("ማስጠንቀቂያ", 
                                  "This table doesn't have an 'id' column.\n"
                                  "Edit Record is only supported for tables with an 'id' column.")
            return
        
        item = selected[0]
        values = self.tree.item(item, 'values')
        
        # Find which column is the 'id' column
        id_index = -1
        for i, col in enumerate(self.current_columns):
            if col.lower() == 'id':
                id_index = i
                break
        
        if id_index == -1 or id_index >= len(values):
            messagebox.showerror("ስህተት", "Could not find ID column")
            return
        
        record_id = values[id_index]
        
        record = DatabaseManager.get_record_by_id(record_id)
        if record:
            dialog = AddRecordDialog(self.root, self.current_columns, self.refresh_data, record_id, record)
            self.root.wait_window(dialog)
            self.update_status_bar()
    
    def delete_record(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("ማስጠንቀቂያ", "እባክዎ ለመሰረዝ አንድ እርምጃ ይምረጡ")
            return
        
        # Check if table has an 'id' column
        conn = sqlite3.connect(DatabaseManager.current_db_path)
        cursor = conn.cursor()
        cursor.execute(f'PRAGMA table_info("{DatabaseManager.current_table}")')
        columns = cursor.fetchall()
        has_id = any(col[1].lower() == 'id' for col in columns)
        conn.close()
        
        if not has_id:
            messagebox.showwarning("ማስጠንቀቂያ", 
                                  "This table doesn't have an 'id' column.\n"
                                  "Delete Record is only supported for tables with an 'id' column.")
            return
        
        item = selected[0]
        values = self.tree.item(item, 'values')
        
        # Find which column is the 'id' column
        id_index = -1
        for i, col in enumerate(self.current_columns):
            if col.lower() == 'id':
                id_index = i
                break
        
        if id_index == -1 or id_index >= len(values):
            messagebox.showerror("ስህተት", "Could not find ID column")
            return
        
        record_id = values[id_index]
        
        if messagebox.askyesno("እርግጠኛ ነዎት?", "ይህን እርምጃ መሰረዝ ይፈልጋሉ?"):
            success, msg = DatabaseManager.delete_record(record_id)
            if success:
                messagebox.showinfo("ተሳክቷል", msg)
                self.refresh_data()
                self.update_status_bar()
            else:
                messagebox.showerror("ስህተት", msg)
    
    def show_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            menu = tk.Menu(self.root, tearoff=0)
            menu.add_command(label="✏ አርትዕ", command=self.edit_record)
            menu.add_command(label="🗑 ሰርዝ", command=self.delete_record)
            
            for child_table, relations in DatabaseManager.relationships.items():
                for rel in relations:
                    if rel['references_table'] == DatabaseManager.current_table:
                        menu.add_command(
                            label=f"🔗 View {child_table}", 
                            command=lambda ct=child_table: self.view_related_records(ct)
                        )
            
            menu.post(event.x_root, event.y_root)
    
    def view_related_records(self, child_table):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("ማስጠንቀቂያ", "እባክዎ ዝምድና ለማየት አንድ እርምጃ ይምረጡ")
            return
        
        item = selected[0]
        values = self.tree.item(item, 'values')
        parent_id = values[0]
        
        parent_name = f"Record {parent_id}"
        if len(values) > 1:
            parent_name = values[1] if values[1] else f"Record {parent_id}"
        
        dialog = RelatedRecordsDialog(self.root, DatabaseManager.current_table, parent_id, parent_name, child_table)
        self.wait_window(dialog)
        self.refresh_data()
    
    def create_relationship(self):
        if not DatabaseManager.current_table:
            messagebox.showwarning("ማስጠንቀቂያ", "እባክዎ በመጀመሪያ ወላጅ ሰንጠረዥ ይጫኑ")
            return
        
        child_table = simpledialog.askstring("የልጅ ሰንጠረዥ", 
                                             "ለዚህ ወላጅ ሰንጠረዥ የሚገናኝ አዲስ ሰንጠረዥ ስም ይስጡ:")
        
        if not child_table:
            return
        
        columns_text = simpledialog.askstring("አምዶች", 
                                              "አምዶችን በነጠላ ሰላሳ ይለዩ (ለምሳሌ: name, phone, address):")
        
        if not columns_text:
            return
        
        columns = [col.strip() for col in columns_text.split(',')]
        
        fk_column = simpledialog.askstring("የውጭ ቁልፍ አምድ", 
                                           "የውጭ ቁልፍ አምድ ስም ይስጡ (ለምሳሌ: parent_id):",
                                           initialvalue=f"{DatabaseManager.current_table}_id")
        
        if not fk_column:
            fk_column = f"{DatabaseManager.current_table}_id"
        
        success, msg = DatabaseManager.create_related_table(
            DatabaseManager.current_table, child_table, columns, fk_column
        )
        
        if success:
            messagebox.showinfo("ተሳክቷል", msg)
            self.status.config(text=f"ዝግጁ | አዲስ ዝምድና ተፈጥሯል: {DatabaseManager.current_table} → {child_table}")
        else:
            messagebox.showerror("ስህተት", msg)
    
    def export_data(self):
        if not DatabaseManager.current_table:
            return
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialfile=f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        )
        
        if file_path:
            rows, columns = DatabaseManager.get_current_data()
            
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                headers = ['ID'] + columns
                writer.writerow(headers)
                for row in rows:
                    writer.writerow(row)
            
            messagebox.showinfo("ተሳክቷል", f"{len(rows)} እርምጃዎች ወደ {file_path} ተልከዋል")
    
    def clear_all_data(self):
        if messagebox.askyesno("እርግጠኛ ነዎት?", "ሁሉንም ውሂብ መሰረዝ ይፈልጋሉ?\nይህ ተግባር ሊቀለበስ አይችልም!"):
            DatabaseManager.clear_database()
            
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            self.table_frame.pack_forget()
            self.welcome_frame.pack(fill=tk.BOTH, expand=True)
            self.search_frame.pack_forget()
            self.export_btn.pack_forget()
            
            self.add_btn.config(state=tk.DISABLED)
            self.edit_btn.config(state=tk.DISABLED)
            self.delete_btn.config(state=tk.DISABLED)
            self.refresh_btn.config(state=tk.DISABLED)
            self.rel_btn.config(state=tk.DISABLED)
            
            self.file_label.config(text="ምንም ፋይል አልተመረጠም", fg="#e74c3c")
            self.stats_label.config(text="")
            self.status.config(text="ዝግጁ | ሁሉም ውሂብ ተሰርዟል")
            
            messagebox.showinfo("ተሳክቷል", "ሁሉም ውሂብ በተሳካ ሁኔታ ተሰርዟል")


def main():
    if os.path.exists('members.db'):
        os.remove('members.db')
    
    root = tk.Tk()
    default_font = tkfont.nametofont("TkDefaultFont")
    default_font.configure(family="Segoe UI", size=10)
    app = MemberApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()