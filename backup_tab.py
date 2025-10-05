from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, 
    QLabel, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFileDialog, QTimeEdit,
    QCheckBox, QProgressBar
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt, QTimer, QTime, QDate, QDateTime, QThread, pyqtSignal
import os
import subprocess
import psycopg2
import configparser
from datetime import datetime, timedelta
import shutil
import threading
import time

class BackupThread(QThread):
    """Thread for performing database backups without blocking the UI"""
    backup_complete = pyqtSignal(bool, str)
    progress_update = pyqtSignal(int)
    
    def __init__(self, db_config, backup_path, parent=None):
        super().__init__(parent)
        self.db_config = db_config
        self.backup_path = backup_path
        
    def run(self):
        conn = None
        try:
            # Update progress to 10%
            self.progress_update.emit(10)
            
            # Prepare backup file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = os.path.join(self.backup_path, f"backup_{timestamp}.sql")
            
            # Update progress to 20%
            self.progress_update.emit(20)
            
            # Connect to the database with autocommit enabled
            conn = psycopg2.connect(
                dbname=self.db_config['name'],
                user=self.db_config['user'],
                password=self.db_config['password'],
                host=self.db_config['host'],
                port=self.db_config['port']
            )
            conn.autocommit = True  # Set autocommit to avoid transaction issues
            cur = conn.cursor()
            
            # Update progress to 30%
            self.progress_update.emit(30)
            
            # Open the output file
            with open(backup_file, 'w', encoding='utf-8') as f:
                # Write header
                f.write("-- Database Backup\n")
                f.write(f"-- Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("-- Disable foreign key checks during restoration\n")
                f.write("SET session_replication_role = 'replica';\n\n")
                
                # Create a separate connection for metadata queries to avoid transaction issues
                meta_conn = psycopg2.connect(
                    dbname=self.db_config['name'],
                    user=self.db_config['user'],
                    password=self.db_config['password'],
                    host=self.db_config['host'],
                    port=self.db_config['port']
                )
                meta_conn.autocommit = True
                meta_cur = meta_conn.cursor()
                
                # First pass: Get sequences
                try:
                    # Get a list of all sequences
                    meta_cur.execute("""
                        SELECT
                            sequence_name
                        FROM
                            information_schema.sequences
                        WHERE
                            sequence_schema = 'public'
                        ORDER BY
                            sequence_name
                    """)
                    sequences = [row[0] for row in meta_cur.fetchall()]
                    
                    # Export sequences - create and set values
                    f.write("-- Sequences\n")
                    for seq_name in sequences:
                        # Drop if exists
                        f.write(f"DROP SEQUENCE IF EXISTS {seq_name} CASCADE;\n")
                        
                        # Get sequence details
                        meta_cur.execute(f"SELECT last_value, start_value, increment_by, max_value, min_value, cache_value, is_cycled FROM {seq_name}")
                        seq_details = meta_cur.fetchone()
                        
                        if seq_details:
                            last_value, start_value, increment_by, max_value, min_value, cache_value, is_cycled = seq_details
                            
                            # Create sequence with parameters
                            f.write(f"CREATE SEQUENCE {seq_name}\n")
                            f.write(f"    INCREMENT BY {increment_by}\n")
                            f.write(f"    MINVALUE {min_value}\n")
                            
                            if max_value != 9223372036854775807:  # Default max for bigint
                                f.write(f"    MAXVALUE {max_value}\n")
                            else:
                                f.write(f"    NO MAXVALUE\n")
                                
                            f.write(f"    START WITH {start_value}\n")
                            f.write(f"    CACHE {cache_value}\n")
                            
                            if is_cycled:
                                f.write(f"    CYCLE;\n\n")
                            else:
                                f.write(f"    NO CYCLE;\n\n")
                            
                            # Set the sequence value (we'll do this after data import)
                            f.write(f"-- Will set sequence value later: SELECT setval('{seq_name}', {last_value}, true);\n\n")
                except Exception as e:
                    f.write(f"-- Error exporting sequences: {str(e)}\n\n")
                
                # Second pass: Get a list of all tables
                meta_cur.execute("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                    AND table_type = 'BASE TABLE'
                    ORDER BY table_name
                """)
                tables = [row[0] for row in meta_cur.fetchall()]
                
                # If no tables, handle gracefully
                if not tables:
                    # Write an empty backup file with a comment
                    f.write("-- No tables found in database\n")
                    
                    # Close connections
                    meta_cur.close()
                    meta_conn.close()
                    cur.close()
                    conn.close()
                    
                    # Signal completion
                    self.backup_complete.emit(True, backup_file)
                    return
                
                # Update progress to 40%
                self.progress_update.emit(40)
                
                # Third pass: Schema Creation
                f.write("-- Tables schema\n")
                for i, table in enumerate(tables):
                    try:
                        # Get table schema
                        meta_cur.execute("""
                            SELECT 
                                column_name, 
                                data_type, 
                                character_maximum_length,
                                numeric_precision,
                                numeric_scale,
                                is_nullable,
                                column_default
                            FROM 
                                information_schema.columns 
                            WHERE 
                                table_schema = 'public' AND 
                                table_name = %s
                            ORDER BY 
                                ordinal_position
                        """, (table,))
                        columns = meta_cur.fetchall()
                        
                        # Create DROP TABLE statement
                        f.write(f"DROP TABLE IF EXISTS {table} CASCADE;\n")
                        
                        # Create CREATE TABLE statement
                        f.write(f"CREATE TABLE {table} (\n")
                        column_defs = []
                        
                        for column in columns:
                            # Handle missing columns by using default values
                            col_name = column[0] if len(column) > 0 else "unknown"
                            data_type = column[1] if len(column) > 1 else "text"
                            max_length = column[2] if len(column) > 2 else None
                            num_precision = column[3] if len(column) > 3 else None
                            num_scale = column[4] if len(column) > 4 else None
                            is_nullable = column[5] if len(column) > 5 else "YES"
                            default_val = column[6] if len(column) > 6 else None
                            
                            col_def = f"    {col_name} {data_type}"
                            
                            # Handle data type specifics
                            if data_type.lower() in ('character varying', 'varchar', 'character', 'char') and max_length:
                                col_def += f"({max_length})"
                            elif data_type.lower() in ('numeric', 'decimal') and num_precision:
                                if num_scale:
                                    col_def += f"({num_precision}, {num_scale})"
                                else:
                                    col_def += f"({num_precision})"
                            
                            # Nullable constraint
                            if is_nullable == 'NO':
                                col_def += " NOT NULL"
                                
                            # Default value
                            if default_val:
                                col_def += f" DEFAULT {default_val}"
                                
                            column_defs.append(col_def)
                        
                        f.write(",\n".join(column_defs))
                        f.write("\n);\n\n")
                    except Exception as e:
                        # Log the error but continue with other tables
                        f.write(f"-- Error creating schema for table {table}: {str(e)}\n\n")
                    
                    # Progress update for schema creation
                    progress = 40 + (i / max(1, len(tables)) * 10)
                    self.progress_update.emit(int(progress))
                
                # Fourth pass: Primary keys, foreign keys, indexes, and constraints
                f.write("-- Primary keys and Indexes\n")
                for i, table in enumerate(tables):
                    try:
                        # Get primary key
                        meta_cur.execute("""
                            SELECT
                                tc.constraint_name,
                                kcu.column_name
                            FROM
                                information_schema.table_constraints AS tc
                                JOIN information_schema.key_column_usage AS kcu
                                ON tc.constraint_name = kcu.constraint_name
                            WHERE
                                tc.constraint_type = 'PRIMARY KEY' AND
                                tc.table_schema = 'public' AND
                                tc.table_name = %s
                            ORDER BY
                                kcu.ordinal_position
                        """, (table,))
                        pk_rows = meta_cur.fetchall()
                        
                        if pk_rows:
                            pk_name = pk_rows[0][0]
                            pk_columns = ", ".join([row[1] for row in pk_rows])
                            f.write(f"ALTER TABLE {table} ADD CONSTRAINT {pk_name} PRIMARY KEY ({pk_columns});\n")
                        
                        # Get indexes (excluding primary key)
                        meta_cur.execute("""
                            SELECT
                                indexname,
                                indexdef
                            FROM
                                pg_indexes
                            WHERE
                                schemaname = 'public' AND
                                tablename = %s AND
                                indexname NOT LIKE '%pkey'
                        """, (table,))
                        indexes = meta_cur.fetchall()
                        
                        for idx_name, idx_def in indexes:
                            f.write(f"{idx_def};\n")
                    except Exception as e:
                        # Log the error but continue with other tables
                        f.write(f"-- Error creating constraints for table {table}: {str(e)}\n\n")
                    
                    # Progress update
                    progress = 50 + (i / max(1, len(tables)) * 10)
                    self.progress_update.emit(int(progress))
                
                # Fifth pass: Foreign keys
                f.write("\n-- Foreign keys\n")
                for i, table in enumerate(tables):
                    try:
                        # Get foreign keys
                        meta_cur.execute("""
                            SELECT
                                tc.constraint_name,
                                kcu.column_name,
                                ccu.table_name AS foreign_table_name,
                                ccu.column_name AS foreign_column_name,
                                rc.update_rule,
                                rc.delete_rule
                            FROM
                                information_schema.table_constraints AS tc
                                JOIN information_schema.key_column_usage AS kcu
                                ON tc.constraint_name = kcu.constraint_name
                                JOIN information_schema.constraint_column_usage AS ccu
                                ON ccu.constraint_name = tc.constraint_name
                                JOIN information_schema.referential_constraints AS rc
                                ON rc.constraint_name = tc.constraint_name
                            WHERE
                                tc.constraint_type = 'FOREIGN KEY' AND
                                tc.table_schema = 'public' AND
                                tc.table_name = %s
                        """, (table,))
                        fks = meta_cur.fetchall()
                        
                        for fk_name, column, ref_table, ref_column, update_rule, delete_rule in fks:
                            f.write(f"ALTER TABLE {table} ADD CONSTRAINT {fk_name} " +
                                f"FOREIGN KEY ({column}) REFERENCES {ref_table}({ref_column}) " +
                                f"ON UPDATE {update_rule} ON DELETE {delete_rule};\n")
                        
                        if fks:
                            f.write("\n")
                    except Exception as e:
                        # Log the error but continue with other tables
                        f.write(f"-- Error creating foreign keys for table {table}: {str(e)}\n\n")
                    
                    # Progress update
                    progress = 60 + (i / max(1, len(tables)) * 10)
                    self.progress_update.emit(int(progress))
                
                # Create a new connection for data export to avoid any transaction issues
                data_conn = psycopg2.connect(
                    dbname=self.db_config['name'],
                    user=self.db_config['user'],
                    password=self.db_config['password'],
                    host=self.db_config['host'],
                    port=self.db_config['port']
                )
                data_conn.autocommit = True
                data_cur = data_conn.cursor()
                
                # Sixth pass: Data export
                f.write("\n-- Table data\n\n")
                for i, table in enumerate(tables):
                    try:
                        # Get table data
                        data_cur.execute(f"SELECT * FROM {table}")
                        rows = data_cur.fetchall()
                        
                        if rows:
                            # Get column names
                            col_names = [desc[0] for desc in data_cur.description]
                            
                            # Write INSERT statements
                            for row in rows:
                                values = []
                                for val in row:
                                    if val is None:
                                        values.append("NULL")
                                    elif isinstance(val, (int, float)):
                                        values.append(str(val))
                                    elif isinstance(val, datetime):
                                        values.append(f"'{val.strftime('%Y-%m-%d %H:%M:%S')}'")
                                    elif isinstance(val, (bytes, bytearray)):
                                        # Handle binary data
                                        values.append(f"'\\x{val.hex()}'")
                                    else:
                                        # Escape single quotes
                                        val_str = str(val).replace("'", "''")
                                        values.append(f"'{val_str}'")
                                
                                f.write(f"INSERT INTO {table} ({', '.join(col_names)}) VALUES ({', '.join(values)});\n")
                                
                            f.write("\n")
                    except Exception as e:
                        # Log the error but continue with other tables
                        f.write(f"-- Error exporting data for table {table}: {str(e)}\n\n")
                    
                    # Progress update for data export
                    progress = 70 + (i / max(1, len(tables)) * 20)
                    self.progress_update.emit(int(progress))
                
                # Last pass: Set sequence values
                f.write("\n-- Set sequence values\n")
                try:
                    for seq_name in sequences:
                        # Get sequence current value
                        meta_cur.execute(f"SELECT last_value FROM {seq_name}")
                        last_value = meta_cur.fetchone()[0]
                        
                        # Write statement to set sequence value
                        f.write(f"SELECT setval('{seq_name}', {last_value}, true);\n")
                except Exception as e:
                    f.write(f"-- Error setting sequence values: {str(e)}\n")
                
                # Re-enable foreign key checks
                f.write("\n-- Re-enable foreign key checks\n")
                f.write("SET session_replication_role = 'origin';\n")
                
                # Close data connection
                data_cur.close()
                data_conn.close()
                
                # Close metadata connection
                meta_cur.close()
                meta_conn.close()
            
            # Close main connection
            cur.close()
            conn.close()
            
            # Final progress update
            self.progress_update.emit(100)
            
            # Signal completion
            self.backup_complete.emit(True, backup_file)
                
        except Exception as e:
            # Clean up connections if they exist
            if conn:
                try:
                    conn.close()
                except:
                    pass
            
            self.backup_complete.emit(False, str(e))

class BackupRestorationThread(QThread):
    """Thread for restoring database from a backup file"""
    restore_complete = pyqtSignal(bool, str)
    progress_update = pyqtSignal(int)
    
    def __init__(self, db_config, backup_file, parent=None):
        super().__init__(parent)
        self.db_config = db_config
        self.backup_file = backup_file
        
    def run(self):
        conn = None
        try:
            # Update progress
            self.progress_update.emit(10)
            
            # Read SQL file
            with open(self.backup_file, 'r', encoding='utf-8') as f:
                sql_script = f.read()
            
            # Update progress
            self.progress_update.emit(20)
            
            # Connect to the database with autocommit disabled for transaction control
            conn = psycopg2.connect(
                dbname=self.db_config['name'],
                user=self.db_config['user'],
                password=self.db_config['password'],
                host=self.db_config['host'],
                port=self.db_config['port']
            )
            conn.autocommit = False  # We'll handle transactions manually
            cur = conn.cursor()
            
            # Parse the script into statements and categorize them
            sequences = []
            tables = []
            constraints = []
            data = []
            post_data = []
            
            current_statement = ""
            current_section = None
            
            # First pass: Parse and categorize statements
            for line in sql_script.split('\n'):
                line = line.strip()
                
                # Skip empty lines and comments
                if not line or line.startswith('--'):
                    # Check for section markers in comments
                    if "-- Sequences" in line:
                        current_section = "sequences"
                    elif "-- Tables schema" in line:
                        current_section = "tables"
                    elif "-- Primary keys and Indexes" in line or "-- Foreign keys" in line:
                        current_section = "constraints"
                    elif "-- Table data" in line:
                        current_section = "data"
                    elif "-- Set sequence values" in line:
                        current_section = "post_data"
                    continue
                
                # Add the line to the current statement
                current_statement += line + " "
                
                # If the line ends with a semicolon, we have a complete statement
                if line.endswith(';'):
                    # Add statement to the appropriate category
                    if current_section == "sequences" or "CREATE SEQUENCE" in current_statement:
                        sequences.append(current_statement)
                    elif current_section == "tables" or "CREATE TABLE" in current_statement:
                        tables.append(current_statement)
                    elif current_section == "constraints" or "CONSTRAINT" in current_statement or "INDEX" in current_statement:
                        constraints.append(current_statement)
                    elif current_section == "data" or "INSERT INTO" in current_statement:
                        data.append(current_statement)
                    elif current_section == "post_data" or "setval" in current_statement:
                        post_data.append(current_statement)
                    else:
                        # If we can't categorize, add to the appropriate section based on the statement type
                        if "SEQUENCE" in current_statement:
                            sequences.append(current_statement)
                        elif "TABLE" in current_statement:
                            tables.append(current_statement)
                        elif "CONSTRAINT" in current_statement or "INDEX" in current_statement:
                            constraints.append(current_statement)
                        elif "INSERT" in current_statement:
                            data.append(current_statement)
                        elif "setval" in current_statement:
                            post_data.append(current_statement)
                    
                    # Reset the current statement
                    current_statement = ""
            
            # Calculate total statements
            total_statements = len(sequences) + len(tables) + len(constraints) + len(data) + len(post_data)
            statements_completed = 0
            
            # Function to update progress
            def update_progress():
                nonlocal statements_completed
                statements_completed += 1
                progress = 20 + ((statements_completed / max(1, total_statements)) * 70)
                self.progress_update.emit(int(progress))
            
            # Execute each group of statements in separate transactions
            
            # First transaction: Sequences
            try:
                cur.execute("BEGIN;")
                self.progress_update.emit(30)
                print(f"Executing {len(sequences)} sequence statements")
                for stmt in sequences:
                    try:
                        cur.execute(stmt)
                    except Exception as e:
                        print(f"Error executing sequence statement: {e}")
                        print(f"Statement: {stmt}")
                    update_progress()
                conn.commit()
                print("Sequences transaction committed")
            except Exception as e:
                conn.rollback()
                print(f"Sequences transaction rolled back: {e}")
            
            # Second transaction: Tables
            try:
                cur.execute("BEGIN;")
                self.progress_update.emit(40)
                print(f"Executing {len(tables)} table statements")
                for stmt in tables:
                    try:
                        cur.execute(stmt)
                    except Exception as e:
                        print(f"Error executing table statement: {e}")
                        print(f"Statement: {stmt}")
                    update_progress()
                conn.commit()
                print("Tables transaction committed")
            except Exception as e:
                conn.rollback()
                print(f"Tables transaction rolled back: {e}")
            
            # Third transaction: Constraints
            try:
                cur.execute("BEGIN;")
                self.progress_update.emit(50)
                print(f"Executing {len(constraints)} constraint statements")
                for stmt in constraints:
                    try:
                        cur.execute(stmt)
                    except Exception as e:
                        print(f"Error executing constraint statement: {e}")
                        print(f"Statement: {stmt}")
                    update_progress()
                conn.commit()
                print("Constraints transaction committed")
            except Exception as e:
                conn.rollback()
                print(f"Constraints transaction rolled back: {e}")
            
            # Fourth transaction: Data (with smaller batches to avoid large transactions)
            self.progress_update.emit(60)
            print(f"Executing {len(data)} data statements")
            batch_size = 1000  # Process 1000 inserts at a time
            for i in range(0, len(data), batch_size):
                try:
                    cur.execute("BEGIN;")
                    batch = data[i:i+batch_size]
                    for stmt in batch:
                        try:
                            cur.execute(stmt)
                        except Exception as e:
                            print(f"Error executing data statement: {e}")
                            print(f"Statement: {stmt}")
                        update_progress()
                    conn.commit()
                    print(f"Data batch {i//batch_size + 1} transaction committed")
                except Exception as e:
                    conn.rollback()
                    print(f"Data batch {i//batch_size + 1} transaction rolled back: {e}")
            
            # Fifth transaction: Post-data
            try:
                cur.execute("BEGIN;")
                self.progress_update.emit(80)
                print(f"Executing {len(post_data)} post-data statements")
                for stmt in post_data:
                    try:
                        cur.execute(stmt)
                    except Exception as e:
                        print(f"Error executing post-data statement: {e}")
                        print(f"Statement: {stmt}")
                    update_progress()
                conn.commit()
                print("Post-data transaction committed")
            except Exception as e:
                conn.rollback()
                print(f"Post-data transaction rolled back: {e}")
            
            # Close database connection
            cur.close()
            conn.close()
            
            # Final progress update
            self.progress_update.emit(100)
            
            # Signal completion
            self.restore_complete.emit(True, "Restoration completed successfully")
                
        except Exception as e:
            error_message = str(e)
            print(f"Error restoring database: {error_message}")
            
            # Ensure connection is closed
            if conn:
                try:
                    conn.close()
                except:
                    pass
                
            self.restore_complete.emit(False, error_message)

class BackupTab(QWidget):
    def __init__(self, db_conn, current_user, current_role):
        super().__init__()
        self.conn = db_conn
        self.current_user = current_user
        self.current_role = current_role
        
        # Load database configuration
        config = configparser.ConfigParser()
        config.read('config.ini')
        
        self.db_config = {
            'name': config['database']['name'],
            'user': config['database']['user'],
            'password': config['database']['password'],
            'host': config['database']['host'],
            'port': config['database']['port']
        }
        
        # Create or get backup directory
        self.backup_dir = os.path.join(os.getcwd(), "database_backups")
        if not os.path.exists(self.backup_dir):
            os.makedirs(self.backup_dir)
            
        # Initialize the timer for scheduled backups
        self.backup_timer = QTimer(self)
        self.backup_timer.timeout.connect(self.run_scheduled_backup)
        
        # Set default backup time to 3:00 AM
        self.default_backup_time = QTime(3, 0, 0)
        
        # Initialize UI
        self.init_ui()
        
        # Check for existing backup schedule
        self.load_schedule()
        
        # Load existing backups
        self.load_backups()
        
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(20)
        
        # Manual Backup Group
        manual_group = QGroupBox("Manual Backup")
        manual_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding: 15px;
                background-color: white;
            }
            QGroupBox::title {
                color: #333333;
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        
        manual_layout = QVBoxLayout()
        
        # Backup button
        backup_button_layout = QHBoxLayout()
        backup_info = QLabel("Create a backup of the current database state:")
        backup_info.setStyleSheet("color: #333333;")
        self.backup_button = QPushButton("Create Backup Now")
        self.backup_button.setStyleSheet("""
            QPushButton {
                background-color: #4d9fff;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 15px;
                font-weight: bold;
                min-width: 150px;
            }
            QPushButton:hover {
                background-color: #3d8fee;
            }
            QPushButton:pressed {
                background-color: #2d7fdd;
            }
        """)
        self.backup_button.clicked.connect(self.create_backup)
        
        backup_button_layout.addWidget(backup_info)
        backup_button_layout.addWidget(self.backup_button)
        backup_button_layout.addStretch()
        
        # Progress bar for backup operation
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)  # Initially hidden
        
        manual_layout.addLayout(backup_button_layout)
        manual_layout.addWidget(self.progress_bar)
        manual_group.setLayout(manual_layout)
        
        # Scheduled Backup Group
        schedule_group = QGroupBox("Automated Backup Schedule")
        schedule_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding: 15px;
                background-color: white;
            }
            QGroupBox::title {
                color: #333333;
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        
        schedule_layout = QVBoxLayout()
        
        # Enable scheduled backups checkbox
        schedule_enable_layout = QHBoxLayout()
        self.schedule_checkbox = QCheckBox("Enable daily automatic backups")
        self.schedule_checkbox.setStyleSheet("color: #333333;")
        self.schedule_checkbox.toggled.connect(self.toggle_schedule)
        schedule_enable_layout.addWidget(self.schedule_checkbox)
        
        # Time selection
        time_label = QLabel("Backup time:")
        time_label.setStyleSheet("color: #333333;")
        self.time_edit = QTimeEdit()
        self.time_edit.setTime(self.default_backup_time)
        self.time_edit.setStyleSheet("""
            QTimeEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
                background-color: white;
                color: #333333;
            }
        """)
        
        schedule_enable_layout.addWidget(time_label)
        schedule_enable_layout.addWidget(self.time_edit)
        schedule_enable_layout.addStretch()
        
        # Apply schedule button
        self.apply_schedule_button = QPushButton("Apply Schedule")
        self.apply_schedule_button.setStyleSheet("""
            QPushButton {
                background-color: #4d9fff;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 15px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3d8fee;
            }
            QPushButton:pressed {
                background-color: #2d7fdd;
            }
        """)
        self.apply_schedule_button.clicked.connect(self.apply_schedule)
        schedule_enable_layout.addWidget(self.apply_schedule_button)
        
        schedule_layout.addLayout(schedule_enable_layout)
        
        # Next scheduled backup info
        self.next_backup_label = QLabel("Next scheduled backup: Not scheduled")
        self.next_backup_label.setStyleSheet("color: #333333; font-style: italic;")
        schedule_layout.addWidget(self.next_backup_label)
        
        schedule_group.setLayout(schedule_layout)
        
        # Backup History Group
        history_group = QGroupBox("Backup History")
        history_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding: 15px;
                background-color: white;
            }
            QGroupBox::title {
                color: #333333;
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        
        history_layout = QVBoxLayout()
        
        # Backup table
        self.backups_table = QTableWidget()
        self.backups_table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                color: #333333;
                gridline-color: #e0e0e0;
                border: 1px solid #cccccc;
            }
            QTableWidget::item {
                padding: 5px;
            }
            QTableWidget::item:selected {
                background-color: #e6f3ff;
                color: #333333;
            }
            QHeaderView::section {
                background-color: #f5f5f5;
                color: #333333;
                padding: 5px;
                border: none;
                border-right: 1px solid #cccccc;
                border-bottom: 1px solid #cccccc;
            }
        """)
        self.backups_table.setColumnCount(4)
        self.backups_table.setHorizontalHeaderLabels(['Timestamp', 'File Name', 'Size', 'Actions'])
        self.backups_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.backups_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.backups_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.backups_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Fixed)
        self.backups_table.setColumnWidth(3, 200)  # Fixed width for Actions column
        
        # Refresh backups button
        refresh_button_layout = QHBoxLayout()
        self.refresh_button = QPushButton("Refresh Backup List")
        self.refresh_button.setStyleSheet("""
            QPushButton {
                background-color: #4d9fff;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 15px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3d8fee;
            }
            QPushButton:pressed {
                background-color: #2d7fdd;
            }
        """)
        self.refresh_button.clicked.connect(self.load_backups)
        refresh_button_layout.addStretch()
        refresh_button_layout.addWidget(self.refresh_button)
        
        history_layout.addWidget(self.backups_table)
        history_layout.addLayout(refresh_button_layout)
        history_group.setLayout(history_layout)
        
        # Add all groups to main layout
        layout.addWidget(manual_group)
        layout.addWidget(schedule_group)
        layout.addWidget(history_group)
        
        # Set main layout
        self.setLayout(layout)
    
    def load_schedule(self):
        """Load the saved backup schedule if it exists"""
        config = configparser.ConfigParser()
        if os.path.exists('backup_config.ini'):
            config.read('backup_config.ini')
            if 'schedule' in config:
                enabled = config['schedule'].getboolean('enabled', fallback=False)
                time_str = config['schedule'].get('time', "03:00:00")
                
                self.schedule_checkbox.setChecked(enabled)
                try:
                    time_parts = time_str.split(':')
                    hour = int(time_parts[0])
                    minute = int(time_parts[1])
                    second = int(time_parts[2]) if len(time_parts) > 2 else 0
                    
                    self.time_edit.setTime(QTime(hour, minute, second))
                    
                    if enabled:
                        self.update_next_backup_time()
                        self.start_backup_timer()
                except Exception as e:
                    print(f"Error loading backup schedule: {e}")
    
    def save_schedule(self, enabled, backup_time):
        """Save the backup schedule to a configuration file"""
        config = configparser.ConfigParser()
        config['schedule'] = {
            'enabled': str(enabled),
            'time': backup_time.toString("HH:mm:ss")
        }
        
        with open('backup_config.ini', 'w') as f:
            config.write(f)
    
    def toggle_schedule(self, enabled):
        """Handle the schedule checkbox toggle"""
        self.time_edit.setEnabled(enabled)
        self.apply_schedule_button.setEnabled(enabled)
        
        if enabled:
            self.update_next_backup_time()
        else:
            self.next_backup_label.setText("Next scheduled backup: Not scheduled")
            self.backup_timer.stop()
    
    def apply_schedule(self):
        """Apply the backup schedule"""
        if self.schedule_checkbox.isChecked():
            backup_time = self.time_edit.time()
            
            # Save the schedule
            self.save_schedule(True, backup_time)
            
            # Start the timer
            self.start_backup_timer()
            
            # Update the next backup time label
            self.update_next_backup_time()
            
            QMessageBox.information(self, "Schedule Applied", 
                                  f"Automatic backups scheduled daily at {backup_time.toString('HH:mm')}")
        else:
            self.save_schedule(False, self.time_edit.time())
            self.backup_timer.stop()
            self.next_backup_label.setText("Next scheduled backup: Not scheduled")
    
    def start_backup_timer(self):
        """Start the timer for scheduled backups"""
        # Stop any existing timer
        self.backup_timer.stop()
        
        # Calculate milliseconds until next backup
        now = QDateTime.currentDateTime()
        backup_time = self.time_edit.time()
        target = QDateTime(QDate.currentDate(), backup_time)
        
        # If the target time is earlier than the current time, schedule for tomorrow
        if target <= now:
            target = target.addDays(1)
        
        # Calculate milliseconds until the target time
        msecs_to_target = now.msecsTo(target)
        
        # Start the timer
        self.backup_timer.start(msecs_to_target)
    
    def update_next_backup_time(self):
        """Update the label showing the next scheduled backup time"""
        if not self.schedule_checkbox.isChecked():
            self.next_backup_label.setText("Next scheduled backup: Not scheduled")
            return
            
        backup_time = self.time_edit.time()
        now = QDateTime.currentDateTime()
        target = QDateTime(QDate.currentDate(), backup_time)
        
        # If the target time is earlier than the current time, schedule for tomorrow
        if target <= now:
            target = target.addDays(1)
            
        # Format the date and time
        formatted_date = target.toString("dddd, MMMM d, yyyy 'at' HH:mm")
        self.next_backup_label.setText(f"Next scheduled backup: {formatted_date}")
    
    def run_scheduled_backup(self):
        """Run a scheduled backup"""
        self.create_backup(scheduled=True)
        
        # Reschedule for tomorrow
        self.start_backup_timer()
        self.update_next_backup_time()
    
    def create_backup(self, scheduled=False):
        """Create a backup of the database"""
        try:
            # If not scheduled, ask user for save location
            if not scheduled:
                # Ask user for save folder
                backup_dir = QFileDialog.getExistingDirectory(
                    self,
                    "Select Backup Folder",
                    self.backup_dir,
                    QFileDialog.ShowDirsOnly
                )
                
                # If user cancels, abort backup
                if not backup_dir:
                    return
            else:
                # Use default directory for scheduled backups
                backup_dir = self.backup_dir
            
            # Show progress bar
            self.progress_bar.setValue(0)
            self.progress_bar.setVisible(True)
            self.backup_button.setEnabled(False)
            
            # Create a backup thread
            self.backup_thread = BackupThread(self.db_config, backup_dir)
            self.backup_thread.progress_update.connect(self.update_progress)
            self.backup_thread.backup_complete.connect(
                lambda success, result: self.on_backup_complete(success, result, scheduled)
            )
            self.backup_thread.start()
            
        except Exception as e:
            self.progress_bar.setVisible(False)
            self.backup_button.setEnabled(True)
            QMessageBox.critical(self, "Backup Error", f"Failed to create backup: {str(e)}")
    
    def update_progress(self, value):
        """Update the progress bar value"""
        self.progress_bar.setValue(value)
    
    def on_backup_complete(self, success, result, scheduled=False):
        """Handle backup completion"""
        self.progress_bar.setVisible(False)
        self.backup_button.setEnabled(True)
        
        if success:
            # Log the backup
            from config_tab import add_log_entry
            add_log_entry(
                self.conn, 
                self.current_user, 
                "Database Backup", 
                f"{'Scheduled' if scheduled else 'Manual'} backup created: {os.path.basename(result)}"
            )
            
            # Refresh the backups list
            self.load_backups()
            
            if not scheduled:  # Only show message for manual backups
                QMessageBox.information(self, "Backup Complete", f"Backup created successfully: {os.path.basename(result)}")
        else:
            QMessageBox.critical(self, "Backup Error", f"Failed to create backup: {result}")
    
    def load_backups(self):
        """Load the list of existing backups"""
        try:
            # Get all backup files
            backup_files = []
            for file in os.listdir(self.backup_dir):
                if file.startswith("backup_") and file.endswith(".sql"):
                    file_path = os.path.join(self.backup_dir, file)
                    file_stats = os.stat(file_path)
                    backup_files.append({
                        'name': file,
                        'path': file_path,
                        'size': file_stats.st_size,
                        'modified': file_stats.st_mtime
                    })
            
            # Sort by modification time (newest first)
            backup_files.sort(key=lambda x: x['modified'], reverse=True)
            
            # Update the table
            self.backups_table.setRowCount(len(backup_files))
            
            for i, backup in enumerate(backup_files):
                # Convert timestamp
                timestamp = datetime.fromtimestamp(backup['modified']).strftime('%Y-%m-%d %H:%M:%S')
                
                # Format size
                size_str = self.format_size(backup['size'])
                
                # Add items to table
                self.backups_table.setItem(i, 0, QTableWidgetItem(timestamp))
                self.backups_table.setItem(i, 1, QTableWidgetItem(backup['name']))
                self.backups_table.setItem(i, 2, QTableWidgetItem(size_str))
                
                # Add action buttons
                actions_widget = QWidget()
                actions_layout = QHBoxLayout(actions_widget)
                actions_layout.setContentsMargins(0, 0, 0, 0)
                
                # Restore button
                restore_button = QPushButton("Restore")
                restore_button.setStyleSheet("""
                    QPushButton {
                        background-color: #4d9fff;
                        color: white;
                        border: none;
                        border-radius: 4px;
                        padding: 5px;
                        min-width: 70px;
                    }
                    QPushButton:hover {
                        background-color: #3d8fee;
                    }
                    QPushButton:pressed {
                        background-color: #2d7fdd;
                    }
                """)
                restore_button.clicked.connect(lambda checked, path=backup['path']: self.restore_backup(path))
                
                # Delete button
                delete_button = QPushButton("Delete")
                delete_button.setStyleSheet("""
                    QPushButton {
                        background-color: #ff4d4d;
                        color: white;
                        border: none;
                        border-radius: 4px;
                        padding: 5px;
                        min-width: 70px;
                    }
                    QPushButton:hover {
                        background-color: #ff3333;
                    }
                    QPushButton:pressed {
                        background-color: #e60000;
                    }
                """)
                delete_button.clicked.connect(lambda checked, path=backup['path']: self.delete_backup(path))
                
                actions_layout.addWidget(restore_button)
                actions_layout.addWidget(delete_button)
                actions_layout.addStretch()
                
                self.backups_table.setCellWidget(i, 3, actions_widget)
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load backups: {str(e)}")
    
    def format_size(self, size_bytes):
        """Format a file size in bytes to a human-readable string"""
        # Define units
        units = ['B', 'KB', 'MB', 'GB', 'TB']
        
        # Base case
        if size_bytes < 1024:
            return f"{size_bytes} {units[0]}"
        
        # Find appropriate unit
        i = 1
        size = size_bytes / 1024.0
        while size >= 1024 and i < len(units) - 1:
            size /= 1024.0
            i += 1
            
        return f"{size:.2f} {units[i]}"
    
    def restore_backup(self, backup_path):
        """Restore the database from a backup file"""
        # Confirm restoration
        reply = QMessageBox.question(
            self, 
            'Confirm Restoration',
            'Restoring from backup will overwrite the current database. This action cannot be undone. Continue?',
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
            
        try:
            # Show progress bar
            self.progress_bar.setValue(0)
            self.progress_bar.setVisible(True)
            self.backup_button.setEnabled(False)
            
            # Create a restoration thread
            self.restore_thread = BackupRestorationThread(self.db_config, backup_path)
            self.restore_thread.progress_update.connect(self.update_progress)
            self.restore_thread.restore_complete.connect(self.on_restore_complete)
            self.restore_thread.start()
            
        except Exception as e:
            self.progress_bar.setVisible(False)
            self.backup_button.setEnabled(True)
            QMessageBox.critical(self, "Restoration Error", f"Failed to restore from backup: {str(e)}")
    
    def on_restore_complete(self, success, result):
        """Handle restoration completion"""
        self.progress_bar.setVisible(False)
        self.backup_button.setEnabled(True)
        
        if success:
            # Log the restoration
            from config_tab import add_log_entry
            add_log_entry(
                self.conn, 
                self.current_user, 
                "Database Restoration", 
                f"Database restored from backup."
            )
            
            QMessageBox.information(self, "Restoration Complete", "Database has been restored successfully.")
        else:
            QMessageBox.critical(self, "Restoration Error", f"Failed to restore from backup: {result}")
    
    def delete_backup(self, backup_path):
        """Delete a backup file"""
        try:
            # Confirm deletion
            reply = QMessageBox.question(
                self, 
                'Confirm Delete',
                f'Are you sure you want to delete this backup file?\n{os.path.basename(backup_path)}',
                QMessageBox.Yes | QMessageBox.No, 
                QMessageBox.No
            )
            
            if reply != QMessageBox.Yes:
                return
                
            # Delete the file
            os.remove(backup_path)
            
            # Log the deletion
            from config_tab import add_log_entry
            add_log_entry(
                self.conn, 
                self.current_user, 
                "Backup Deleted", 
                f"Deleted backup file: {os.path.basename(backup_path)}"
            )
            
            # Refresh the backups list
            self.load_backups()
            
            QMessageBox.information(self, "Backup Deleted", "Backup file has been deleted successfully.")
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to delete backup: {str(e)}") 