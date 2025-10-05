import sys
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QMessageBox, QHeaderView, QDateEdit, QComboBox, QTextEdit,
    QSplitter, QTabWidget, QProgressBar, QCheckBox, QSizePolicy
)
from PyQt5.QtGui import QFont, QIcon, QPixmap
from PyQt5.QtCore import Qt, QDate, QThread, pyqtSignal
import psycopg2
from datetime import datetime, timedelta
import configparser

class TargaAuditWindow(QMainWindow):
    def __init__(self, db_conn, current_user, current_role):
        super().__init__()
        self.conn = db_conn
        self.current_user = current_user
        self.current_role = current_role
        
        # Window setup
        self.setWindowTitle("🔍 Sistema Audit e Ricerca Targhe")
        self.setGeometry(100, 100, 1200, 700)
        
        # Set window icon
        try:
            icon_path = 'logo_2.ico'
            self.setWindowIcon(QIcon(icon_path))
        except Exception:
            pass
        
        # Set main window background
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f9f9f9;
            }
        """)
        
        # Initialize user tracking system
        self.ensure_audit_table_exists()
        
        self.init_ui()
        self.load_data()
    
    def ensure_audit_table_exists(self):
        """Create the targa_audit table if it doesn't exist"""
        try:
            # Reset any aborted transaction
            self.conn.rollback()
            cursor = self.conn.cursor()
            
            # Create audit table for tracking targa insertions/modifications
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS targa_audit (
                    id SERIAL PRIMARY KEY,
                    targa TEXT NOT NULL,
                    record_id INTEGER,
                    action VARCHAR(50) NOT NULL CHECK (action IN ('INSERT', 'UPDATE', 'DELETE')),
                    performed_by VARCHAR(50) NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    old_data TEXT,
                    new_data TEXT,
                    details TEXT
                );
            """)
            
            # Drop foreign key constraint if it exists (to prevent constraint violations)
            try:
                cursor.execute("""
                    ALTER TABLE targa_audit DROP CONSTRAINT IF EXISTS targa_audit_record_id_fkey;
                """)
            except Exception as e:
                print(f"Note: Could not drop constraint (may not exist): {e}")
            
            # Create index on targa for faster searches
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_targa_audit_targa ON targa_audit(targa);
            """)
            
            # Create index on timestamp for date filtering
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_targa_audit_timestamp ON targa_audit(timestamp);
            """)
            
            # Add columns to dati table for user tracking if they don't exist
            cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'dati'
            """)
            existing_columns = [row[0] for row in cursor.fetchall()]
            
            if 'created_by' not in existing_columns:
                cursor.execute("""
                    ALTER TABLE dati ADD COLUMN created_by VARCHAR(50) DEFAULT 'unknown'
                """)
                print("Added 'created_by' column to dati table")
            
            if 'created_at' not in existing_columns:
                cursor.execute("""
                    ALTER TABLE dati ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                """)
                print("Added 'created_at' column to dati table")
            
            if 'last_modified_by' not in existing_columns:
                cursor.execute("""
                    ALTER TABLE dati ADD COLUMN last_modified_by VARCHAR(50)
                """)
                print("Added 'last_modified_by' column to dati table")
                
            if 'last_modified_at' not in existing_columns:
                cursor.execute("""
                    ALTER TABLE dati ADD COLUMN last_modified_at TIMESTAMP
                """)
                print("Added 'last_modified_at' column to dati table")
            
            self.conn.commit()
            cursor.close()
            print("✅ Sistema audit inizializzato con successo")
            
        except Exception as e:
            self.conn.rollback()
            print(f"❌ Errore inizializzazione sistema audit: {e}")
    
    def init_ui(self):
        """Initialize the user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(5, 5, 5, 5)
        
        # Header
        self.create_header(main_layout)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #cccccc;
                border-radius: 4px;
                background-color: #f9f9f9;
                padding: 5px;
            }
            QTabBar::tab {
                background-color: #e0e0e0;
                border: 1px solid #ccc;
                border-bottom: none;
                padding: 4px 18px 4px 6px;
                margin-right: 1px;
                min-width: 80px;
                max-width: 120px;
                font-size: 11px;
            }
            QTabBar::tab:selected {
                background-color: #f0f0f0;
            }
            QTabBar::tab:hover:!selected {
                background-color: #e8e8e8;
            }
        """)
        
        # Create tabs
        self.create_search_tab()
        self.create_audit_tab()
        self.create_statistics_tab()
        
        main_layout.addWidget(self.tab_widget)
        
        # Status bar
        self.statusBar().showMessage(f"Connected as {self.current_user} ({self.current_role})")
    
    def create_header(self, layout):
        """Create the header section"""
        header_group = QGroupBox()
        header_group.setStyleSheet("""
            QGroupBox {
                border: 2px solid #4a90e2;
                border-radius: 6px;
                background-color: #f0f8ff;
                margin-top: 8px;
                padding: 10px;
            }
        """)
        
        header_layout = QVBoxLayout()
        
        # Title
        title_label = QLabel("🔍 Sistema Audit e Ricerca Targhe")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            QLabel {
                color: #007bff;
                font-size: 14pt;
                font-weight: bold;
                margin: 8px;
            }
        """)
        header_layout.addWidget(title_label)
        
        # Subtitle
        subtitle_label = QLabel("Tracciamento completo delle operazioni su targhe e responsabilità utenti")
        subtitle_label.setAlignment(Qt.AlignCenter)
        subtitle_label.setStyleSheet("""
            QLabel {
                color: #6c757d;
                font-size: 10pt;
                margin: 3px;
            }
        """)
        header_layout.addWidget(subtitle_label)
        
        header_group.setLayout(header_layout)
        layout.addWidget(header_group)
    
    def create_search_tab(self):
        """Create the targa search tab"""
        search_tab = QWidget()
        layout = QVBoxLayout(search_tab)
        layout.setSpacing(10)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Search controls
        search_group = QGroupBox("🔎 Ricerca Targhe")
        search_group.setStyleSheet(self.get_groupbox_style())
        search_layout = QVBoxLayout()
        search_layout.setSpacing(10)
        search_layout.setContentsMargins(5, 5, 5, 5)
        
        # Search input row
        input_layout = QHBoxLayout()
        
        # Targa search
        targa_label = QLabel('<span style="font-size:9pt;"><b>Targa:</b></span>')
        targa_label.setStyleSheet("color: #333333;")
        self.search_targa_input = QLineEdit()
        self.search_targa_input.setPlaceholderText("Inserisci targa da cercare...")
        self.search_targa_input.setStyleSheet(self.get_input_style())
        self.search_targa_input.returnPressed.connect(self.search_targa)
        
        # User filter
        user_label = QLabel('<span style="font-size:9pt;"><b>Utente:</b></span>')
        user_label.setStyleSheet("color: #333333;")
        self.user_filter = QComboBox()
        self.user_filter.setStyleSheet(self.get_input_style())
        
        # Search button
        search_button = QPushButton("🔍 Cerca")
        search_button.setStyleSheet(self.get_button_style())
        search_button.clicked.connect(self.search_targa)
        
        # Clear button
        clear_button = QPushButton("🗑️ Pulisci")
        clear_button.setStyleSheet(self.get_secondary_button_style())
        clear_button.clicked.connect(self.clear_search)
        
        input_layout.addWidget(targa_label)
        input_layout.addWidget(self.search_targa_input)
        input_layout.addWidget(user_label)
        input_layout.addWidget(self.user_filter)
        input_layout.addWidget(search_button)
        input_layout.addWidget(clear_button)
        
        search_layout.addLayout(input_layout)
        search_group.setLayout(search_layout)
        layout.addWidget(search_group)
        
        # Results table
        results_group = QGroupBox("📋 Risultati Ricerca")
        results_group.setStyleSheet(self.get_groupbox_style())
        results_layout = QVBoxLayout()
        results_layout.setSpacing(5)
        results_layout.setContentsMargins(5, 5, 5, 5)
        
        # Table
        self.search_results_table = QTableWidget()
        self.search_results_table.setStyleSheet(self.get_table_style())
        self.search_results_table.setColumnCount(8)
        self.search_results_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.search_results_table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.search_results_table.setHorizontalHeaderLabels([
            'Targa', 'Flotta', 'Modello', 'Stato', 'Data Entrata', 'Creato da', 'Data Creazione', 'Dettagli'
        ])
        
        # Set column widths - use Stretch mode like main app
        header = self.search_results_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        
        # Double-click to view details
        self.search_results_table.itemDoubleClicked.connect(self.view_record_details)
        
        results_layout.addWidget(self.search_results_table)
        results_group.setLayout(results_layout)
        layout.addWidget(results_group)
        
        self.tab_widget.addTab(search_tab, "🔍 Ricerca Targhe")
    
    def create_audit_tab(self):
        """Create the audit history tab"""
        audit_tab = QWidget()
        layout = QVBoxLayout(audit_tab)
        layout.setSpacing(10)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Filter controls
        filter_group = QGroupBox("🕒 Filtri Audit")
        filter_group.setStyleSheet(self.get_groupbox_style())
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(10)
        filter_layout.setContentsMargins(5, 5, 5, 5)
        
        # Date filters
        from_label = QLabel('<span style="font-size:9pt;"><b>Da:</b></span>')
        from_label.setStyleSheet("color: #333333;")
        self.date_from = QDateEdit()
        self.date_from.setDate(QDate.currentDate().addDays(-30))
        self.date_from.setCalendarPopup(True)
        self.date_from.setStyleSheet(self.get_input_style())
        
        to_label = QLabel('<span style="font-size:9pt;"><b>A:</b></span>')
        to_label.setStyleSheet("color: #333333;")
        self.date_to = QDateEdit()
        self.date_to.setDate(QDate.currentDate())
        self.date_to.setCalendarPopup(True)
        self.date_to.setStyleSheet(self.get_input_style())
        
        # Action filter
        action_label = QLabel('<span style="font-size:9pt;"><b>Azione:</b></span>')
        action_label.setStyleSheet("color: #333333;")
        self.action_filter = QComboBox()
        self.action_filter.addItems(['Tutte', 'INSERT', 'UPDATE', 'DELETE'])
        self.action_filter.setStyleSheet(self.get_input_style())
        
        # User filter for audit
        audit_user_label = QLabel('<span style="font-size:9pt;"><b>Utente:</b></span>')
        audit_user_label.setStyleSheet("color: #333333;")
        self.audit_user_filter = QComboBox()
        self.audit_user_filter.setStyleSheet(self.get_input_style())
        
        # Apply filter button
        apply_filter_button = QPushButton("📊 Applica Filtri")
        apply_filter_button.setStyleSheet(self.get_button_style())
        apply_filter_button.clicked.connect(self.load_audit_history)
        
        filter_layout.addWidget(from_label)
        filter_layout.addWidget(self.date_from)
        filter_layout.addWidget(to_label)
        filter_layout.addWidget(self.date_to)
        filter_layout.addWidget(action_label)
        filter_layout.addWidget(self.action_filter)
        filter_layout.addWidget(audit_user_label)
        filter_layout.addWidget(self.audit_user_filter)
        filter_layout.addWidget(apply_filter_button)
        filter_layout.addStretch()
        
        filter_group.setLayout(filter_layout)
        layout.addWidget(filter_group)
        
        # Audit table
        audit_group = QGroupBox("📝 Storia Audit")
        audit_group.setStyleSheet(self.get_groupbox_style())
        audit_layout = QVBoxLayout()
        audit_layout.setSpacing(5)
        audit_layout.setContentsMargins(5, 5, 5, 5)
        
        self.audit_table = QTableWidget()
        self.audit_table.setStyleSheet(self.get_table_style())
        self.audit_table.setColumnCount(7)
        self.audit_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.audit_table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.audit_table.setHorizontalHeaderLabels([
            'Orario', 'Targa', 'Azione', 'Utente', 'ID Record', 'Dettagli', 'Dati'
        ])
        
        # Set column widths for audit table - use Stretch mode like main app
        header = self.audit_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        
        # Double-click to view audit details
        self.audit_table.itemDoubleClicked.connect(self.view_audit_details)
        
        audit_layout.addWidget(self.audit_table)
        audit_group.setLayout(audit_layout)
        layout.addWidget(audit_group)
        
        self.tab_widget.addTab(audit_tab, "📝 Cronologia Audit")
    
    def create_statistics_tab(self):
        """Create the statistics tab"""
        stats_tab = QWidget()
        layout = QVBoxLayout(stats_tab)
        layout.setSpacing(10)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Statistics group
        stats_group = QGroupBox("📊 Statistiche Sistema")
        stats_group.setStyleSheet(self.get_groupbox_style())
        stats_layout = QVBoxLayout()
        stats_layout.setSpacing(10)
        stats_layout.setContentsMargins(5, 5, 5, 5)
        
        # Stats text area
        self.stats_text = QTextEdit()
        self.stats_text.setReadOnly(True)
        self.stats_text.setStyleSheet("""
            QTextEdit {
                background-color: #f9f9f9;
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 8px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 9pt;
                color: #333333;
            }
            QTextEdit:focus {
                border: 1px solid #4a90e2;
            }
        """)
        
        # Refresh button
        refresh_stats_button = QPushButton("🔄 Aggiorna Statistiche")
        refresh_stats_button.setStyleSheet(self.get_button_style())
        refresh_stats_button.clicked.connect(self.load_statistics)
        
        stats_layout.addWidget(self.stats_text)
        stats_layout.addWidget(refresh_stats_button)
        
        stats_group.setLayout(stats_layout)
        layout.addWidget(stats_group)
        
        self.tab_widget.addTab(stats_tab, "📊 Statistiche")
    
    def get_groupbox_style(self):
        """Get consistent group box styling"""
        return """
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 6px;
                background-color: #f9f9f9;
            }
        """
    
    def get_input_style(self):
        """Get consistent input styling"""
        return """
            QLineEdit, QComboBox, QDateEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 4px;
                background-color: white;
                color: #333333;
                font-size: 9pt;
            }
            QLineEdit:focus, QComboBox:focus, QDateEdit:focus {
                border: 1px solid #4a90e2;
            }
            QLineEdit:hover, QComboBox:hover, QDateEdit:hover {
                border: 1px solid #4a90e2;
            }
        """
    
    def get_button_style(self):
        """Get primary button styling"""
        return """
            QPushButton {
                background-color: #4a90e2;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 4px;
                font-weight: bold;
                font-size: 9pt;
            }
            QPushButton:hover {
                background-color: #357abd;
            }
            QPushButton:pressed {
                background-color: #2a5885;
            }
        """
    
    def get_secondary_button_style(self):
        """Get secondary button styling"""
        return """
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 4px;
                font-weight: bold;
                font-size: 9pt;
            }
            QPushButton:hover {
                background-color: #545b62;
            }
            QPushButton:pressed {
                background-color: #3d4142;
            }
        """
    
    def get_table_style(self):
        """Get consistent table styling"""
        return """
            QTableWidget {
                background-color: white;
                color: #333333;
                gridline-color: #cccccc;
                border: 1px solid #cccccc;
                font-size: 9pt;
            }
            QTableWidget::item {
                padding: 4px;
            }
            QTableWidget::item:selected {
                background-color: #e0e0e0;
                color: #333333;
            }
            QHeaderView::section {
                background-color: #f0f0f0;
                color: #333333;
                padding: 4px;
                border: 1px solid #cccccc;
                font-weight: bold;
                font-size: 9pt;
            }
        """
    
    def load_data(self):
        """Load initial data for the window"""
        self.populate_user_filters()
        self.load_statistics()
        self.load_audit_history()
    
    def populate_user_filters(self):
        """Populate user filter dropdowns"""
        try:
            # Ensure clean transaction state
            self.conn.rollback()
            cursor = self.conn.cursor()
            
            # Get all users who have created or modified records
            cursor.execute("""
                SELECT DISTINCT username FROM users 
                UNION 
                SELECT DISTINCT created_by FROM dati WHERE created_by IS NOT NULL AND created_by != 'unknown'
                UNION
                SELECT DISTINCT last_modified_by FROM dati WHERE last_modified_by IS NOT NULL AND last_modified_by != 'unknown'
                UNION
                SELECT DISTINCT performed_by FROM targa_audit WHERE performed_by IS NOT NULL AND performed_by != 'unknown'
                ORDER BY username
            """)
            
            users = [row[0] for row in cursor.fetchall() if row[0]]
            
            # Populate search user filter
            self.user_filter.clear()
            self.user_filter.addItem("Tutti gli utenti")
            self.user_filter.addItems(users)
            
            # Populate audit user filter
            self.audit_user_filter.clear()
            self.audit_user_filter.addItem("Tutti gli utenti")
            self.audit_user_filter.addItems(users)
            
            cursor.close()
            
        except Exception as e:
            print(f"Errore popolamento filtri utente: {e}")
    
    def search_targa(self):
        """Search for targa records"""
        try:
            targa_query = self.search_targa_input.text().strip().upper()
            selected_user = self.user_filter.currentText()
            
            # Ensure clean transaction state
            self.conn.rollback()
            cursor = self.conn.cursor()
            
            # Build query
            query = """
                SELECT 
                    d.targa, d.flotta, d.modello, d.stato, d.entrata,
                    COALESCE(d.created_by, 'unknown') as created_by,
                    COALESCE(d.created_at::text, 'N/A') as created_at,
                    d.id
                FROM dati d
                WHERE 1=1
            """
            params = []
            
            # Add targa filter
            if targa_query:
                query += " AND d.targa ILIKE %s"
                params.append(f"%{targa_query}%")
            
            # Add user filter
            if selected_user != "Tutti gli utenti":
                query += " AND (d.created_by = %s OR d.last_modified_by = %s)"
                params.extend([selected_user, selected_user])
            
            query += " ORDER BY d.created_at DESC, d.entrata DESC"
            
            cursor.execute(query, params)
            results = cursor.fetchall()
            
            # Update table
            self.search_results_table.setRowCount(len(results))
            
            for i, row in enumerate(results):
                for j, value in enumerate(row[:-1]):  # Exclude ID from display
                    if value is None:
                        value = "N/A"
                    elif isinstance(value, datetime):
                        value = value.strftime('%Y-%m-%d %H:%M')
                    
                    item = QTableWidgetItem(str(value))
                    item.setData(Qt.UserRole, row[-1])  # Store record ID
                    self.search_results_table.setItem(i, j, item)
                
                # Add details button
                details_button = QPushButton("📋")
                details_button.setStyleSheet(self.get_button_style())
                details_button.setFixedSize(40, 25)
                details_button.setToolTip("Visualizza dettagli")
                details_button.clicked.connect(lambda checked, record_id=row[-1]: self.view_record_details_by_id(record_id))
                self.search_results_table.setCellWidget(i, 7, details_button)
            
            cursor.close()
            
            # Update status
            self.statusBar().showMessage(f"Trovati {len(results)} risultati per la ricerca")
            
        except Exception as e:
            QMessageBox.critical(self, "Errore Ricerca", f"Errore durante la ricerca: {str(e)}")
            print(f"Errore ricerca: {e}")
    
    def clear_search(self):
        """Clear search inputs and results"""
        self.search_targa_input.clear()
        self.user_filter.setCurrentIndex(0)
        self.search_results_table.setRowCount(0)
        self.statusBar().showMessage("Ricerca pulita")
    
    def load_audit_history(self):
        """Load audit history based on filters"""
        try:
            # Ensure clean transaction state
            self.conn.rollback()
            cursor = self.conn.cursor()
            
            # Get filter values
            from_date = self.date_from.date().toString("yyyy-MM-dd")
            to_date = self.date_to.date().toString("yyyy-MM-dd") + " 23:59:59"
            selected_action = self.action_filter.currentText()
            selected_user = self.audit_user_filter.currentText()
            
            # Build query
            query = """
                SELECT 
                    a.timestamp, a.targa, a.action, a.performed_by,
                    a.record_id, a.details, a.old_data, a.new_data
                FROM targa_audit a
                WHERE a.timestamp BETWEEN %s AND %s
            """
            params = [from_date, to_date]
            
            # Add action filter
            if selected_action != "Tutte":
                query += " AND a.action = %s"
                params.append(selected_action)
            
            # Add user filter
            if selected_user != "Tutti gli utenti":
                query += " AND a.performed_by = %s"
                params.append(selected_user)
            
            query += " ORDER BY a.timestamp DESC LIMIT 1000"
            
            cursor.execute(query, params)
            results = cursor.fetchall()
            
            # Update audit table
            self.audit_table.setRowCount(len(results))
            
            for i, row in enumerate(results):
                timestamp = row[0].strftime('%Y-%m-%d %H:%M:%S') if row[0] else "N/A"
                targa = row[1] or "N/A"
                action = row[2] or "N/A"
                user = row[3] if row[3] and row[3] != 'unknown' else "Sconosciuto"
                record_id = str(row[4]) if row[4] else "N/A"
                details = row[5] or "N/A"
                
                items = [timestamp, targa, action, user, record_id, details]
                for j, value in enumerate(items):
                    item = QTableWidgetItem(str(value))
                    # Color code by action
                    if action == "INSERT":
                        item.setBackground(Qt.green)
                    elif action == "UPDATE":
                        item.setBackground(Qt.yellow)
                    elif action == "DELETE":
                        item.setBackground(Qt.red)
                    
                    self.audit_table.setItem(i, j, item)
                
                # Add data view button
                view_data_button = QPushButton("👁️")
                view_data_button.setStyleSheet(self.get_button_style())
                view_data_button.setFixedSize(40, 25)
                view_data_button.setToolTip("Visualizza dati")
                view_data_button.clicked.connect(
                    lambda checked, old=row[6], new=row[7]: self.view_audit_data(old, new)
                )
                self.audit_table.setCellWidget(i, 6, view_data_button)
            
            cursor.close()
            
            self.statusBar().showMessage(f"Caricati {len(results)} record di audit")
            
        except Exception as e:
            QMessageBox.critical(self, "Errore Audit", f"Errore nel caricamento audit: {str(e)}")
            print(f"Errore caricamento audit: {e}")
    
    def load_statistics(self):
        """Load and display system statistics"""
        try:
            # Ensure clean transaction state
            self.conn.rollback()
            cursor = self.conn.cursor()
            
            stats_text = "📊 STATISTICHE SISTEMA TARGA AUDIT\n"
            stats_text += "=" * 50 + "\n\n"
            
            # Total records
            cursor.execute("SELECT COUNT(*) FROM dati")
            total_records = cursor.fetchone()[0]
            stats_text += f"🗃️ Totale record: {total_records:,}\n\n"
            
            # Records by user
            cursor.execute("""
                SELECT 
                    COALESCE(created_by, 'unknown') as user,
                    COUNT(*) as count
                FROM dati
                GROUP BY created_by
                ORDER BY count DESC
            """)
            user_stats = cursor.fetchall()
            
            stats_text += "👥 Record per utente:\n"
            for user, count in user_stats:
                stats_text += f"   • {user}: {count:,} record\n"
            stats_text += "\n"
            
            # Activity by date (last 30 days)
            cursor.execute("""
                SELECT 
                    DATE(created_at) as date,
                    COUNT(*) as count
                FROM dati
                WHERE created_at >= NOW() - INTERVAL '30 days'
                GROUP BY DATE(created_at)
                ORDER BY date DESC
                LIMIT 10
            """)
            date_stats = cursor.fetchall()
            
            stats_text += "📅 Attività ultime (ultimi 10 giorni):\n"
            for date, count in date_stats:
                formatted_date = date.strftime('%Y-%m-%d') if date else "N/A"
                stats_text += f"   • {formatted_date}: {count:,} record\n"
            stats_text += "\n"
            
            # Most active flotte
            cursor.execute("""
                SELECT 
                    flotta,
                    COUNT(*) as count
                FROM dati
                WHERE flotta IS NOT NULL AND flotta != ''
                GROUP BY flotta
                ORDER BY count DESC
                LIMIT 10
            """)
            flotta_stats = cursor.fetchall()
            
            stats_text += "🚗 Flotte più attive:\n"
            for flotta, count in flotta_stats:
                stats_text += f"   • {flotta}: {count:,} record\n"
            stats_text += "\n"
            
            # Audit statistics
            cursor.execute("SELECT COUNT(*) FROM targa_audit")
            audit_count = cursor.fetchone()[0]
            stats_text += f"📝 Totale operazioni audit: {audit_count:,}\n"
            
            cursor.execute("""
                SELECT action, COUNT(*) 
                FROM targa_audit 
                GROUP BY action 
                ORDER BY COUNT(*) DESC
            """)
            audit_actions = cursor.fetchall()
            
            stats_text += "\n🔧 Operazioni per tipo:\n"
            for action, count in audit_actions:
                stats_text += f"   • {action}: {count:,}\n"
            
            # Last updated
            stats_text += f"\n🕐 Ultimo aggiornamento: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            
            self.stats_text.setText(stats_text)
            cursor.close()
            
        except Exception as e:
            self.stats_text.setText(f"❌ Errore nel caricamento statistiche: {str(e)}")
            print(f"Errore statistiche: {e}")
    
    def view_record_details(self, item):
        """View details of a record"""
        record_id = item.data(Qt.UserRole)
        if record_id:
            self.view_record_details_by_id(record_id)
    
    def view_record_details_by_id(self, record_id):
        """View record details by ID"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM dati WHERE id = %s", (record_id,))
            record = cursor.fetchone()
            
            if record:
                # Get column names
                column_names = [desc[0] for desc in cursor.description]
                
                # Create details dialog
                details_text = f"📋 DETTAGLI RECORD ID: {record_id}\n"
                details_text += "=" * 40 + "\n\n"
                
                for i, (col_name, value) in enumerate(zip(column_names, record)):
                    if value is not None:
                        if isinstance(value, datetime):
                            value = value.strftime('%Y-%m-%d %H:%M:%S')
                        details_text += f"{col_name.upper()}: {value}\n"
                
                QMessageBox.information(self, f"Dettagli Record {record_id}", details_text)
            else:
                QMessageBox.warning(self, "Record Non Trovato", f"Record con ID {record_id} non trovato.")
            
            cursor.close()
            
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Errore nel caricamento dettagli: {str(e)}")
    
    def view_audit_details(self, item):
        """View audit entry details"""
        row = item.row()
        timestamp = self.audit_table.item(row, 0).text()
        targa = self.audit_table.item(row, 1).text()
        action = self.audit_table.item(row, 2).text()
        user = self.audit_table.item(row, 3).text()
        record_id = self.audit_table.item(row, 4).text()
        details = self.audit_table.item(row, 5).text()
        
        detail_text = f"📝 DETTAGLI AUDIT\n"
        detail_text += "=" * 30 + "\n\n"
        detail_text += f"Orario: {timestamp}\n"
        detail_text += f"Targa: {targa}\n"
        detail_text += f"Azione: {action}\n"
        detail_text += f"Utente: {user}\n"
        detail_text += f"ID Record: {record_id}\n"
        detail_text += f"Dettagli: {details}\n"
        
        QMessageBox.information(self, "Dettagli Audit", detail_text)
    
    def view_audit_data(self, old_data, new_data):
        """View old and new data from audit"""
        data_text = "🔍 DATI AUDIT\n"
        data_text += "=" * 20 + "\n\n"
        
        if old_data:
            data_text += f"DATI PRECEDENTI:\n{old_data}\n\n"
        
        if new_data:
            data_text += f"DATI NUOVI:\n{new_data}\n"
        
        if not old_data and not new_data:
            data_text += "Nessun dato aggiuntivo disponibile."
        
        QMessageBox.information(self, "Dati Audit", data_text)
    
    @staticmethod
    def log_targa_operation(conn, targa, record_id, action, user, old_data=None, new_data=None, details=None):
        """Static method to log targa operations from other parts of the application"""
        try:
            # Ensure clean transaction state
            conn.rollback()
            cursor = conn.cursor()
            
            # First ensure the audit table exists
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS targa_audit (
                    id SERIAL PRIMARY KEY,
                    targa TEXT NOT NULL,
                    record_id INTEGER,
                    action VARCHAR(50) NOT NULL,
                    performed_by VARCHAR(50) NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    old_data TEXT,
                    new_data TEXT,
                    details TEXT
                );
            """)
            
            cursor.execute("""
                INSERT INTO targa_audit (targa, record_id, action, performed_by, old_data, new_data, details)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (targa, record_id, action, user, str(old_data) if old_data else None, str(new_data) if new_data else None, details))
            conn.commit()
            cursor.close()
            return True
        except Exception as e:
            print(f"Errore registrazione operazione targa: {e}")
            try:
                conn.rollback()
            except:
                pass
            return False

if __name__ == "__main__":
    # This is for testing purposes
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # Mock database connection for testing
    # In actual implementation, pass real connection
    window = TargaAuditWindow(None, "test_user", "admin")
    window.show()
    
    sys.exit(app.exec_())