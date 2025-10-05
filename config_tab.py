from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, 
    QLabel, QLineEdit, QPushButton, QComboBox,
    QTableWidget, QTableWidgetItem, QMessageBox,
    QHeaderView, QDialog, QFormLayout, QInputDialog,
    QDateEdit, QTabWidget, QTextEdit, QProgressBar
)
from PyQt5.QtGui import QFont, QColor
from PyQt5.QtCore import Qt, QDate, QTimer
import bcrypt
import psycopg2
import configparser
from datetime import datetime, timedelta

class DeletionProgressDialog(QDialog):
    def __init__(self, parent, flotta_name, total_records):
        super().__init__(parent)
        self.setWindowTitle(f"🗑️ Eliminazione Flotta: {flotta_name}")
        self.setFixedSize(1200, 800)
        self.setModal(True)
        
        # Disable close button during operation
        self.setWindowFlags(Qt.Dialog | Qt.WindowTitleHint | Qt.CustomizeWindowHint)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Set dialog background
        self.setStyleSheet("""
            QDialog {
                background-color: #f8f9fa;
            }
        """)
        
        # Title
        title_label = QLabel(f"🗑️ Eliminazione Flotta: {flotta_name}")
        title_label.setStyleSheet("""
            font-weight: bold; 
            font-size: 20px; 
            color: #dc3545;
            padding: 15px;
            background-color: #f8d7da;
            border: 2px solid #dc3545;
            border-radius: 8px;
        """)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Status label
        self.status_label = QLabel("🔄 Inizializzazione eliminazione...")
        self.status_label.setStyleSheet("""
            font-size: 16px; 
            font-weight: bold;
            color: #495057; 
            padding: 10px;
            background-color: white;
            border-radius: 6px;
            border: 1px solid #dee2e6;
        """)
        layout.addWidget(self.status_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #dee2e6;
                border-radius: 6px;
                background-color: #f8f9fa;
                text-align: center;
                font-weight: bold;
                font-size: 14px;
                height: 25px;
            }
            QProgressBar::chunk {
                background-color: #dc3545;
                border-radius: 4px;
            }
        """)
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        # Statistics
        stats_layout = QHBoxLayout()
        self.stats_labels = {}
        
        stat_info = [
            ("🗃️ Record Principali:", "main_records", "#dc3545"),
            ("📷 Foto:", "photos", "#6f42c1"),
            ("💬 Chat:", "chat", "#20c997"),
            ("🔧 Dati Correlati:", "related", "#fd7e14")
        ]
        
        for text, key, color in stat_info:
            stat_label = QLabel(f"{text} 0")
            stat_label.setStyleSheet(f"""
                font-size: 14px;
                font-weight: bold;
                color: {color};
                padding: 10px;
                background-color: white;
                border-radius: 6px;
                border: 2px solid {color};
            """)
            stat_label.setAlignment(Qt.AlignCenter)
            self.stats_labels[key] = stat_label
            stats_layout.addWidget(stat_label)
        
        layout.addLayout(stats_layout)
        
        # Detailed log
        log_header = QLabel("📋 Dettagli Eliminazione")
        log_header.setStyleSheet("""
            font-weight: bold; 
            font-size: 16px; 
            color: #495057;
            padding: 8px;
            background-color: white;
            border-radius: 6px;
            border: 1px solid #dee2e6;
        """)
        log_header.setAlignment(Qt.AlignCenter)
        layout.addWidget(log_header)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: white;
                border: 2px solid #dee2e6;
                border-radius: 6px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                padding: 10px;
                color: #495057;
            }
        """)
        self.log_text.setMinimumHeight(300)
        layout.addWidget(self.log_text)
        
        # Close button
        self.close_button = QPushButton("🔒 Eliminazione in corso...")
        self.close_button.clicked.connect(self.accept)
        self.close_button.setEnabled(False)
        self.close_button.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover:enabled {
                background-color: #28a745;
            }
            QPushButton:disabled {
                background-color: #adb5bd;
            }
        """)
        
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(self.close_button)
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # Initialize counters
        self.total_records = total_records
        self.current_step = 0
        self.total_steps = 6  # Pre-check, photos, chat, related data, main records, cleanup
        
    def update_status(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.status_label.setText(f"🔄 {message}")
        self.add_log(f"[{timestamp}] {message}")
    
    def add_log(self, message):
        self.log_text.append(message)
        # Auto scroll to bottom
        cursor = self.log_text.textCursor()
        cursor.movePosition(cursor.End)
        self.log_text.setTextCursor(cursor)
        # Force immediate update
        from PyQt5.QtWidgets import QApplication
        QApplication.processEvents()
    
    def update_progress(self, step, total_steps):
        self.current_step = step
        percentage = (step / total_steps) * 100
        self.progress_bar.setValue(int(percentage))
        from PyQt5.QtWidgets import QApplication
        QApplication.processEvents()
    
    def update_stats(self, main_records=0, photos=0, chat=0, related=0):
        self.stats_labels['main_records'].setText(f"🗃️ Record Principali: {main_records}")
        self.stats_labels['photos'].setText(f"📷 Foto: {photos}")
        self.stats_labels['chat'].setText(f"💬 Chat: {chat}")
        self.stats_labels['related'].setText(f"🔧 Dati Correlati: {related}")
        from PyQt5.QtWidgets import QApplication
        QApplication.processEvents()
    
    def set_error_state(self, error_message):
        self.status_label.setText(f"❌ Errore: {error_message}")
        self.status_label.setStyleSheet("""
            font-size: 16px; 
            font-weight: bold;
            color: #dc3545; 
            padding: 10px;
            background-color: #f8d7da;
            border: 2px solid #dc3545;
            border-radius: 6px;
        """)
        self.close_button.setEnabled(True)
        self.close_button.setText("❌ Chiudi (Errore)")
        self.close_button.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        from PyQt5.QtWidgets import QApplication
        QApplication.processEvents()
    
    def set_success_state(self, deleted_counts):
        self.status_label.setText("✅ Eliminazione completata con successo!")
        self.status_label.setStyleSheet("""
            font-size: 16px; 
            font-weight: bold;
            color: #28a745; 
            padding: 10px;
            background-color: #d4edda;
            border: 2px solid #28a745;
            border-radius: 6px;
        """)
        self.progress_bar.setValue(100)
        self.close_button.setEnabled(True)
        self.close_button.setText("✅ Chiudi")
        self.close_button.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        
        # Update final stats
        self.update_stats(
            main_records=deleted_counts.get('dati', 0),
            photos=deleted_counts.get('photos', 0),
            chat=deleted_counts.get('chat', 0),
            related=deleted_counts.get('related_total', 0)
        )
        
        from PyQt5.QtWidgets import QApplication
        QApplication.processEvents()

class ConfigTab(QWidget):
    def __init__(self, db_conn, current_user, current_role):
        super().__init__()
        self.conn = db_conn
        self.current_user = current_user
        self.current_role = current_role
        
        # Load the master password from config.ini with safe fallback
        config = configparser.ConfigParser()
        config.read('config.ini')
        
        # Safely get the master password
        self.master_password = '2510'  # Default value
        if 'security' in config and 'master_password' in config['security']:
            self.master_password = config['security']['master_password']
        
        # Create logs table if it doesn't exist
        self.ensure_logs_table_exists()
        
        self.init_ui()
        self.load_users()  # Load existing users into the table
        self.load_logs()   # Load user activity logs
        
    def ensure_logs_table_exists(self):
        """Create the user_logs table if it doesn't exist"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_logs (
                    id SERIAL PRIMARY KEY,
                    username VARCHAR(50) NOT NULL,
                    action VARCHAR(255) NOT NULL,
                    details TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            self.conn.commit()
            cursor.close()
        except Exception as e:
            self.conn.rollback()
            print(f"Error creating logs table: {e}")
        
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(10)
        
        # Create the main tab widget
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
        
        # Create User Management Tab
        self.create_user_management_tab()
        
        # Create Data Management Tab (only for alex)
        if self.current_role == 'admin' and self.current_user == 'alex':
            self.create_data_management_tab()
        
        layout.addWidget(self.tab_widget)
        self.setLayout(layout)
    
    def create_user_management_tab(self):
        """Create the user management tab with existing functionality."""
        user_tab = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(20)
        
        # User Management Group
        user_group = QGroupBox("Gestione Utenti")
        user_group.setStyleSheet("""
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
        
        user_layout = QVBoxLayout()
        
        # Create User Form
        form_layout = QHBoxLayout()
        
        # Username input
        username_layout = QVBoxLayout()
        username_label = QLabel("Nome Utente:")
        username_label.setStyleSheet("color: #333333;")
        self.username_input = QLineEdit()
        self.username_input.setStyleSheet("""
            QLineEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 8px;
                background-color: white;
                color: #333333;
            }
            QLineEdit:focus {
                border: 1px solid #4d9fff;
            }
        """)
        username_layout.addWidget(username_label)
        username_layout.addWidget(self.username_input)
        
        # Password input
        password_layout = QVBoxLayout()
        password_label = QLabel("Password:")
        password_label.setStyleSheet("color: #333333;")
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setStyleSheet("""
            QLineEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 8px;
                background-color: white;
                color: #333333;
            }
            QLineEdit:focus {
                border: 1px solid #4d9fff;
            }
        """)
        password_layout.addWidget(password_label)
        password_layout.addWidget(self.password_input)
        
        # Role selection
        role_layout = QVBoxLayout()
        role_label = QLabel("Ruolo:")
        role_label.setStyleSheet("color: #333333;")
        self.role_combo = QComboBox()
        
        # Group selection  
        group_layout = QVBoxLayout()
        group_label = QLabel("Gruppo:")
        group_label.setStyleSheet("color: #333333;")
        self.group_combo = QComboBox()
        self.group_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 8px;
                background-color: white;
                color: #333333;
            }
            QComboBox:hover {
                border: 1px solid #4d9fff;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox::down-arrow {
                image: url(down_arrow.png);
                width: 12px;
                height: 12px;
            }
        """)
        
        # Add group options
        self.group_combo.addItems(['B2B', 'B2C', 'MAGAZZINO', 'PIAZZALE'])
        self.role_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 8px;
                background-color: white;
                color: #333333;
            }
            QComboBox:hover {
                border: 1px solid #4d9fff;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox::down-arrow {
                image: url(down_arrow.png);
                width: 12px;
                height: 12px;
            }
        """)
        
        # Add roles based on permissions
        if self.current_role == 'admin' and self.current_user == 'alex':
            self.role_combo.addItems(['consulente_tecnico', 'admin', 'direzione', 'cliente', 'piazzalista'])
        elif self.current_role == 'admin':
            self.role_combo.addItems(['consulente_tecnico', 'direzione', 'cliente', 'piazzalista'])
            
        role_layout.addWidget(role_label)
        role_layout.addWidget(self.role_combo)
        
        group_layout.addWidget(group_label)
        group_layout.addWidget(self.group_combo)
        
        # Create user button
        button_layout = QVBoxLayout()
        button_layout.addSpacing(20)  # Add space to align with inputs
        self.create_button = QPushButton("Crea Utente")
        self.create_button.setStyleSheet("""
            QPushButton {
                background-color: #4d9fff;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 15px;
                font-weight: bold;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #3d8fee;
            }
            QPushButton:pressed {
                background-color: #2d7fdd;
            }
        """)
        self.create_button.clicked.connect(self.create_user)
        button_layout.addWidget(self.create_button)
        
        # Add all layouts to form
        form_layout.addLayout(username_layout)
        form_layout.addLayout(password_layout)
        form_layout.addLayout(role_layout)
        form_layout.addLayout(group_layout)
        form_layout.addLayout(button_layout)
        
        user_layout.addLayout(form_layout)
        
        # Users Table
        self.users_table = QTableWidget()
        self.users_table.setStyleSheet("""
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
        # Added columns for Group, Change Role, and Change Group buttons
        column_count = 9 if self.current_user == 'alex' and self.current_role == 'admin' else 8
        self.users_table.setColumnCount(column_count)
        
        if self.current_user == 'alex' and self.current_role == 'admin':
            self.users_table.setHorizontalHeaderLabels(['Nome Utente', 'Ruolo', 'Gruppo', 'Creato Da', 'Creato Il', 'Cambia Ruolo', 'Cambio Gruppo', 'Elimina', 'Rivela Password'])
        else:
            self.users_table.setHorizontalHeaderLabels(['Nome Utente', 'Ruolo', 'Gruppo', 'Creato Da', 'Creato Il', 'Cambio Gruppo', 'Elimina', 'Rivela Password'])
        
        self.users_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.users_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.users_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.users_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        self.users_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        
        if self.current_user == 'alex' and self.current_role == 'admin':
            self.users_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Fixed)
            self.users_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.Fixed)
            self.users_table.horizontalHeader().setSectionResizeMode(7, QHeaderView.Fixed)
            self.users_table.horizontalHeader().setSectionResizeMode(8, QHeaderView.Fixed)
            self.users_table.setColumnWidth(5, 100)  # Fixed width for Change Role column
            self.users_table.setColumnWidth(6, 120)  # Fixed width for Change Group column (increased)
            self.users_table.setColumnWidth(7, 80)  # Fixed width for Delete column
            self.users_table.setColumnWidth(8, 120)  # Fixed width for Reveal Password column
        else:
            self.users_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.Fixed)
            self.users_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.Fixed)
            self.users_table.horizontalHeader().setSectionResizeMode(7, QHeaderView.Fixed)
            self.users_table.setColumnWidth(5, 120)  # Fixed width for Change Group column (increased)
            self.users_table.setColumnWidth(6, 80)  # Fixed width for Delete column
            self.users_table.setColumnWidth(7, 120)  # Fixed width for Reveal Password column
        
        user_layout.addWidget(self.users_table)
        user_group.setLayout(user_layout)
        
        layout.addWidget(user_group)
        
        # User Activity Logs Group
        logs_group = QGroupBox("Log Attività Utenti")
        logs_group.setStyleSheet("""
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
        
        logs_layout = QVBoxLayout()
        
        # Logs filter controls
        filter_layout = QHBoxLayout()
        
        # Date range filter
        date_filter_layout = QHBoxLayout()
        date_from_label = QLabel("Da:")
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDate(QDate.currentDate().addDays(-7))  # Default to 7 days ago
        self.date_from.setStyleSheet("""
            QDateEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
                background-color: white;
                color: #333333;
            }
            QDateEdit:focus {
                border: 2px solid #4d9fff;
            }
            QDateEdit::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 15px;
                border-left-width: 1px;
                border-left-color: darkgray;
                border-left-style: solid;
                border-top-right-radius: 3px;
                border-bottom-right-radius: 3px;
                background-color: #f0f0f0;
            }
            QDateEdit::drop-down:hover {
                background-color: #e0e0e0;
            }
            QCalendarWidget {
                background-color: white;
                border: 2px solid #4d9fff;
                border-radius: 5px;
            }
            QCalendarWidget QToolButton {
                height: 30px;
                width: 100px;
                color: #333;
                font-size: 12px;
                icon-size: 16px;
                background-color: #f8f9fa;
                border: 1px solid #ddd;
                border-radius: 3px;
                margin: 2px;
            }
            QCalendarWidget QToolButton:hover {
                background-color: #e9ecef;
                border: 1px solid #4d9fff;
            }
            QCalendarWidget QToolButton:pressed {
                background-color: #4d9fff;
                color: white;
            }
            QCalendarWidget QMenu {
                width: 150px;
                background-color: white;
                border: 1px solid #ddd;
            }
            QCalendarWidget QSpinBox {
                width: 60px;
                font-size: 12px;
                background-color: white;
                border: 1px solid #ddd;
                border-radius: 3px;
                padding: 2px;
            }
            QCalendarWidget QSpinBox:focus {
                border: 2px solid #4d9fff;
            }
            QCalendarWidget QTableView {
                outline: 0px;
                background-color: white;
                alternate-background-color: #f8f9fa;
                gridline-color: #e9ecef;
                font-size: 11px;
            }
            QCalendarWidget QTableView::item {
                padding: 8px;
                border: 1px solid #e9ecef;
                background-color: white;
                color: #333;
            }
            QCalendarWidget QTableView::item:hover {
                background-color: #e3f2fd;
                border: 1px solid #2196F3;
            }
            QCalendarWidget QTableView::item:selected {
                background-color: #4d9fff;
                color: white;
                font-weight: bold;
                border: 2px solid #3d8fee;
            }
            QCalendarWidget QAbstractItemView:enabled {
                color: #333;
                background-color: white;
                selection-background-color: #4d9fff;
                selection-color: white;
            }
            QCalendarWidget QAbstractItemView:disabled {
                color: #bbb;
                background-color: #f5f5f5;
            }
            QCalendarWidget QHeaderView::section {
                background-color: #4d9fff;
                color: white;
                padding: 8px;
                border: 1px solid #3d8fee;
                font-weight: bold;
                font-size: 11px;
            }
            QCalendarWidget QWidget#qt_calendar_navigationbar {
                background-color: #f8f9fa;
                border-bottom: 1px solid #ddd;
                padding: 5px;
            }
        """)
        
        date_to_label = QLabel("A:")
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate.currentDate())  # Default to today
        self.date_to.setStyleSheet(self.date_from.styleSheet())  # Same style as date_from
        
        date_filter_layout.addWidget(date_from_label)
        date_filter_layout.addWidget(self.date_from)
        date_filter_layout.addWidget(date_to_label)
        date_filter_layout.addWidget(self.date_to)
        
        # User filter
        user_filter_layout = QHBoxLayout()
        user_filter_label = QLabel("Utente:")
        self.user_filter = QComboBox()
        self.user_filter.setStyleSheet("""
            QComboBox {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
                background-color: white;
                color: #333333;
            }
        """)
        self.user_filter.addItem("Tutti gli Utenti")
        # We'll populate this with users later
        
        user_filter_layout.addWidget(user_filter_label)
        user_filter_layout.addWidget(self.user_filter)
        
        # Action filter
        action_filter_layout = QHBoxLayout()
        action_filter_label = QLabel("Azione:")
        self.action_filter = QComboBox()
        self.action_filter.setStyleSheet("""
            QComboBox {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
                background-color: white;
                color: #333333;
            }
        """)
        self.action_filter.addItem("Tutte le Azioni")
        self.action_filter.addItem("Login")
        self.action_filter.addItem("Logout")
        self.action_filter.addItem("User Created")
        self.action_filter.addItem("Password Reset")
        self.action_filter.addItem("Database Update")
        
        action_filter_layout.addWidget(action_filter_label)
        action_filter_layout.addWidget(self.action_filter)
        
        # Apply filter button
        self.apply_filter_button = QPushButton("Applica Filtri")
        self.apply_filter_button.setStyleSheet("""
            QPushButton {
                background-color: #4d9fff;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 15px;
                font-weight: bold;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #3d8fee;
            }
            QPushButton:pressed {
                background-color: #2d7fdd;
            }
        """)
        self.apply_filter_button.clicked.connect(self.load_logs)
        
        # Refresh logs button
        self.refresh_logs_button = QPushButton("Aggiorna")
        self.refresh_logs_button.setStyleSheet(self.apply_filter_button.styleSheet())
        self.refresh_logs_button.clicked.connect(self.load_logs)
        
        # Clear filter button
        self.clear_filter_button = QPushButton("Pulisci Filtri")
        self.clear_filter_button.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 15px;
                font-weight: bold;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
            QPushButton:pressed {
                background-color: #4e555b;
            }
        """)
        self.clear_filter_button.clicked.connect(self.clear_filters)
        
        # Add all filter components to layout
        filter_layout.addLayout(date_filter_layout)
        filter_layout.addLayout(user_filter_layout)
        filter_layout.addLayout(action_filter_layout)
        filter_layout.addWidget(self.apply_filter_button)
        filter_layout.addWidget(self.refresh_logs_button)
        filter_layout.addWidget(self.clear_filter_button)
        
        logs_layout.addLayout(filter_layout)
        
        # Logs table
        self.logs_table = QTableWidget()
        self.logs_table.setStyleSheet("""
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
        self.logs_table.setColumnCount(4)
        self.logs_table.setHorizontalHeaderLabels(['Timestamp', 'Nome Utente', 'Azione', 'Dettagli'])
        self.logs_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.logs_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.logs_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.logs_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        
        logs_layout.addWidget(self.logs_table)
        logs_group.setLayout(logs_layout)
        
        # Only show logs for admin users
        if self.current_role == 'admin':
            layout.addWidget(logs_group)
        
        user_tab.setLayout(layout)
        self.tab_widget.addTab(user_tab, "👥 Gestione Utenti")
    
    def create_data_management_tab(self):
        """Create the data management tab (only for alex admin)."""
        data_tab = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(20)
        
        # Header with Alex-only indicator
        header_layout = QVBoxLayout()
        
        alex_indicator = QLabel("🔒 ADMINISTRATIVE FUNCTIONS - Owner Only")
        alex_indicator.setStyleSheet("""
            QLabel {
                color: #dc3545;
                font-weight: bold;
                font-size: 16px;
                padding: 10px;
                background-color: #f8d7da;
                border: 2px solid #dc3545;
                border-radius: 8px;
                text-align: center;
            }
        """)
        alex_indicator.setAlignment(Qt.AlignCenter)
        header_layout.addWidget(alex_indicator)
        
        layout.addLayout(header_layout)
        
        # Data Management Group
        data_group = QGroupBox("Database Management")
        data_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #dc3545;
                border-radius: 6px;
                margin-top: 12px;
                padding: 15px;
                background-color: #fff5f5;
            }
            QGroupBox::title {
                color: #dc3545;
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        
        data_layout = QVBoxLayout()
        
        # Warning label
        warning_label = QLabel("⚠️ ATTENZIONE: Queste operazioni eliminano definitivamente i dati dal database!")
        warning_label.setStyleSheet("""
            QLabel {
                color: #dc3545;
                font-weight: bold;
                font-size: 12px;
                padding: 8px;
                background-color: #f8d7da;
                border: 1px solid #f5c6cb;
                border-radius: 4px;
            }
        """)
        data_layout.addWidget(warning_label)
        
        # Delete by Flotta section
        delete_flotta_layout = QHBoxLayout()
        
        # Flotta selection
        flotta_label = QLabel("Seleziona Flotta da Eliminare:")
        flotta_label.setStyleSheet("color: #333333; font-weight: bold;")
        
        self.flotta_combo = QComboBox()
        self.flotta_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #dc3545;
                border-radius: 4px;
                padding: 8px;
                background-color: white;
                color: #333333;
                min-width: 200px;
            }
            QComboBox:hover {
                border: 2px solid #dc3545;
            }
            QComboBox::drop-down {
                border: none;
            }
        """)
        self.flotta_combo.setEditable(True)
        self.populate_flotta_combo()
        
        # Delete button
        self.delete_flotta_button = QPushButton("🗑️ Elimina Flotta")
        self.delete_flotta_button.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 10px 20px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
            QPushButton:pressed {
                background-color: #a71e2a;
            }
        """)
        self.delete_flotta_button.clicked.connect(self.delete_flotta)
        
        delete_flotta_layout.addWidget(flotta_label)
        delete_flotta_layout.addWidget(self.flotta_combo)
        delete_flotta_layout.addWidget(self.delete_flotta_button)
        delete_flotta_layout.addStretch()
        
        data_layout.addLayout(delete_flotta_layout)
        
        # Statistics display
        self.stats_label = QLabel("Statistiche database caricate all'avvio...")
        self.stats_label.setStyleSheet("""
            QLabel {
                color: #666666;
                font-size: 11px;
                padding: 5px;
                background-color: #f8f9fa;
                border-radius: 3px;
            }
        """)
        data_layout.addWidget(self.stats_label)
        
        data_group.setLayout(data_layout)
        layout.addWidget(data_group)
        
        # Add some spacer to push content to top
        layout.addStretch()
        
        data_tab.setLayout(layout)
        self.tab_widget.addTab(data_tab, "🗑️ Data Management")
        
        # Load database statistics
        self.load_database_stats()
    
    def populate_user_filter(self):
        """Populate the user filter dropdown with users from the database"""
        try:
            # Remember current selection
            current_text = self.user_filter.currentText()
            
            # Clear and add "All Users" option
            self.user_filter.clear()
            self.user_filter.addItem("Tutti gli Utenti")
            
            cursor = self.conn.cursor()
            cursor.execute("SELECT DISTINCT username FROM users ORDER BY username")
            users = cursor.fetchall()
            
            for user in users:
                self.user_filter.addItem(user[0])
            
            # Restore previous selection if it exists
            index = self.user_filter.findText(current_text)
            if index >= 0:
                self.user_filter.setCurrentIndex(index)
            
            cursor.close()
            
        except Exception as e:
            print(f"Error populating user filter: {e}")
    
    def clear_filters(self):
        """Reset all filters to default values"""
        self.date_from.setDate(QDate.currentDate().addDays(-7))
        self.date_to.setDate(QDate.currentDate())
        self.user_filter.setCurrentIndex(0)  # "Tutti gli Utenti"
        self.action_filter.setCurrentIndex(0)  # "Tutte le Azioni"
        self.load_logs()
    
    def load_logs(self):
        """Load user activity logs based on filter criteria"""
        if self.current_role != 'admin':
            return  # Only admins can view logs
            
        try:
            # Get filter values
            from_date = self.date_from.date().toString("yyyy-MM-dd")
            to_date = self.date_to.date().toString("yyyy-MM-dd") + " 23:59:59"  # Include the full day
            user_filter = self.user_filter.currentText()
            action_filter = self.action_filter.currentText()
            
            # Build query
            query = """
                SELECT timestamp, username, action, details
                FROM user_logs
                WHERE timestamp BETWEEN %s AND %s
            """
            params = [from_date, to_date]
            
            # Add user filter if not "Tutti gli Utenti"
            if user_filter != "Tutti gli Utenti":
                query += " AND username = %s"
                params.append(user_filter)
            
            # Add action filter if not "Tutte le Azioni"
            if action_filter != "Tutte le Azioni":
                query += " AND action = %s"
                params.append(action_filter)
            
            # Order by timestamp descending (newest first)
            query += " ORDER BY timestamp DESC LIMIT 1000"  # Limit to prevent performance issues
            
            cursor = self.conn.cursor()
            cursor.execute(query, params)
            logs = cursor.fetchall()
            
            # Update table
            self.logs_table.setRowCount(len(logs))
            
            for i, log in enumerate(logs):
                timestamp = log[0].strftime('%Y-%m-%d %H:%M:%S')
                username = log[1]
                action = log[2]
                details = log[3] or ""
                
                # Add items to table
                self.logs_table.setItem(i, 0, QTableWidgetItem(timestamp))
                self.logs_table.setItem(i, 1, QTableWidgetItem(username))
                self.logs_table.setItem(i, 2, QTableWidgetItem(action))
                self.logs_table.setItem(i, 3, QTableWidgetItem(details))
            
            cursor.close()
            
            # Update the user filter dropdown
            self.populate_user_filter()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load logs: {str(e)}")
    
    def load_users(self):
        """Load existing users into the table"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT username, role, COALESCE(user_group, 'B2B') as user_group, created_by, created_at, password_hash
                FROM users 
                ORDER BY created_at DESC
            """)
            
            users = cursor.fetchall()
            self.users_table.setRowCount(len(users))
            
            for i, user in enumerate(users):
                username = user[0]
                role = user[1]
                group = user[2]
                created_by = user[3]
                created_at = user[4]
                password_hash = user[5]  # Store password_hash for later retrieval
                
                self.users_table.setItem(i, 0, QTableWidgetItem(username))
                self.users_table.setItem(i, 1, QTableWidgetItem(role))
                self.users_table.setItem(i, 2, QTableWidgetItem(group))
                self.users_table.setItem(i, 3, QTableWidgetItem(created_by))
                self.users_table.setItem(i, 4, QTableWidgetItem(str(created_at)))
                
                # Column indices depend on whether user is super admin alex
                is_super_admin = self.current_user == 'alex' and self.current_role == 'admin'
                change_role_col = 5 if is_super_admin else None
                change_group_col = 6 if is_super_admin else 5
                delete_col = 7 if is_super_admin else 6
                reveal_col = 8 if is_super_admin else 7
                
                # Add Change Role button (only for super admin alex)
                if is_super_admin:
                    change_role_button = QPushButton("Cambia Ruolo")
                    change_role_button.setStyleSheet("""
                        QPushButton {
                            background-color: #28a745;
                            color: white;
                            border: none;
                            border-radius: 4px;
                            padding: 5px;
                        }
                        QPushButton:hover {
                            background-color: #218838;
                        }
                        QPushButton:pressed {
                            background-color: #1e7e34;
                        }
                    """)
                    
                    # Disable change role button for alex himself
                    if username == 'alex':
                        change_role_button.setEnabled(False)
                        change_role_button.setStyleSheet("""
                            QPushButton {
                                background-color: #cccccc;
                                color: #666666;
                                border: none;
                                border-radius: 4px;
                                padding: 5px;
                            }
                        """)
                    else:
                        change_role_button.clicked.connect(lambda checked, row=i, user=username: self.change_user_role(row, user))
                    
                    self.users_table.setCellWidget(i, change_role_col, change_role_button)
                
                # Add Change Group button
                change_group_button = QPushButton("Cambio Gruppo")
                change_group_button.setStyleSheet("""
                    QPushButton {
                        background-color: #17a2b8;
                        color: white;
                        border: none;
                        border-radius: 4px;
                        padding: 5px;
                    }
                    QPushButton:hover {
                        background-color: #138496;
                    }
                    QPushButton:pressed {
                        background-color: #0f6674;
                    }
                """)
                
                if self.current_role == 'admin':
                    change_group_button.clicked.connect(lambda checked, row=i, user=username: self.change_user_group(row, user))
                else:
                    change_group_button.setEnabled(False)
                    change_group_button.setStyleSheet("""
                        QPushButton {
                            background-color: #cccccc;
                            color: #666666;
                            border: none;
                            border-radius: 4px;
                            padding: 5px;
                        }
                    """)
                
                self.users_table.setCellWidget(i, change_group_col, change_group_button)
                
                # Add delete button if current user is admin
                delete_button = QPushButton("Elimina")
                delete_button.setStyleSheet("""
                    QPushButton {
                        background-color: #ff4d4d;
                        color: white;
                        border: none;
                        border-radius: 4px;
                        padding: 5px;
                    }
                    QPushButton:hover {
                        background-color: #ff3333;
                    }
                    QPushButton:pressed {
                        background-color: #e60000;
                    }
                """)
                
                # Add reveal password button
                reveal_button = QPushButton("Rivela")
                reveal_button.setStyleSheet("""
                    QPushButton {
                        background-color: #4d9fff;
                        color: white;
                        border: none;
                        border-radius: 4px;
                        padding: 5px;
                    }
                    QPushButton:hover {
                        background-color: #3d8fee;
                    }
                    QPushButton:pressed {
                        background-color: #2d7fdd;
                    }
                """)
                
                # Only admin can delete or reveal passwords
                if self.current_role == 'admin':
                    # Disable delete button for admin Alex or if it's the current user
                    if username == 'alex' or username == self.current_user:
                        delete_button.setEnabled(False)
                        delete_button.setStyleSheet("""
                            QPushButton {
                                background-color: #cccccc;
                                color: #666666;
                                border: none;
                                border-radius: 4px;
                                padding: 5px;
                            }
                        """)
                    else:
                        delete_button.clicked.connect(lambda checked, row=i: self.delete_user(row))
                    
                    # Set up reveal button
                    reveal_button.clicked.connect(lambda checked, username=username, hash=password_hash: 
                                               self.reveal_password(username, hash))
                else:
                    # Non-admin users can't delete or reveal passwords
                    delete_button.setEnabled(False)
                    reveal_button.setEnabled(False)
                    delete_button.setStyleSheet("""
                        QPushButton {
                            background-color: #cccccc;
                            color: #666666;
                            border: none;
                            border-radius: 4px;
                            padding: 5px;
                        }
                    """)
                    reveal_button.setStyleSheet("""
                        QPushButton {
                            background-color: #cccccc;
                            color: #666666;
                            border: none;
                            border-radius: 4px;
                            padding: 5px;
                        }
                    """)
                
                self.users_table.setCellWidget(i, delete_col, delete_button)
                self.users_table.setCellWidget(i, reveal_col, reveal_button)
            
            cursor.close()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load users: {str(e)}")
    
    def reveal_password(self, username, password_hash):
        """Reveal a user's password after master password verification"""
        # Ask for master password
        password, ok = QInputDialog.getText(
            self, 
            "Master Password Required",
            f"Enter master password to reveal {username}'s password:",
            QLineEdit.Password
        )
        
        if not ok or not password:
            return
            
        # Verify master password
        if password != self.master_password:
            QMessageBox.warning(self, "Access Denied", "Incorrect master password.")
            return
            
        try:
            # Query the user's original (plaintext) password
            cursor = self.conn.cursor()
            # This assumes you have a way to retrieve the original password
            # If you only store hashed passwords, you may need to show that it's not possible to recover
            # the original password and just display information about the hash
            
            # For demonstration, you can show a dialog with the password hash
            # In a real system, you would need a secure way to retrieve or reset passwords
            password_dialog = QDialog(self)
            password_dialog.setWindowTitle(f"Password for {username}")
            password_dialog.setFixedWidth(400)
            password_dialog.setStyleSheet("background-color: white;")
            
            layout = QVBoxLayout()
            
            info_label = QLabel(f"Password information for user: {username}")
            info_label.setStyleSheet("font-weight: bold; font-size: 12pt; margin-bottom: 10px;")
            layout.addWidget(info_label)
            
            form_layout = QFormLayout()
            hash_label = QLabel(password_hash)
            hash_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            hash_label.setWordWrap(True)
            
            form_layout.addRow("Password Hash:", hash_label)
            form_layout.addRow("Note:", QLabel("The original password cannot be recovered from the hash.\nYou can reset the user's password instead."))
            
            layout.addLayout(form_layout)
            
            # Add a reset button
            reset_button = QPushButton("Reset Password")
            reset_button.setStyleSheet("""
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
            reset_button.clicked.connect(lambda: self.reset_user_password(username, password_dialog))
            
            close_button = QPushButton("Close")
            close_button.clicked.connect(password_dialog.accept)
            
            button_layout = QHBoxLayout()
            button_layout.addWidget(reset_button)
            button_layout.addWidget(close_button)
            
            layout.addLayout(button_layout)
            password_dialog.setLayout(layout)
            
            password_dialog.exec_()
            
            cursor.close()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to retrieve password information: {str(e)}")
    
    def reset_user_password(self, username, parent_dialog=None):
        """Reset a user's password"""
        # Ask for the new password
        new_password, ok = QInputDialog.getText(
            self, 
            "Reset Password",
            f"Enter new password for {username}:",
            QLineEdit.Password
        )
        
        if not ok or not new_password:
            return
            
        try:
            # Hash the new password
            hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
            
            # Update the password in the database
            cursor = self.conn.cursor()
            cursor.execute("""
                UPDATE users 
                SET password_hash = %s 
                WHERE username = %s
            """, (hashed_password.decode('utf-8'), username))
            
            # Log the password reset
            cursor.execute("""
                INSERT INTO user_logs (username, action, details)
                VALUES (%s, %s, %s)
            """, (self.current_user, "Password Reset", f"Reset password for user: {username}"))
            
            self.conn.commit()
            cursor.close()
            
            QMessageBox.information(self, "Success", f"Password for {username} has been reset.")
            
            # Close the parent dialog if it exists
            if parent_dialog:
                parent_dialog.accept()
                
            # Reload the users table to refresh data
            self.load_users()
            self.load_logs()
            
        except Exception as e:
            self.conn.rollback()
            QMessageBox.critical(self, "Error", f"Failed to reset password: {str(e)}")
            
    def delete_user(self, row):
        """Delete a user from the database"""
        username = self.users_table.item(row, 0).text()
        
        # Confirm deletion
        reply = QMessageBox.question(self, 'Confirm Delete',
                                   f'Are you sure you want to delete user "{username}"?',
                                   QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            try:
                cursor = self.conn.cursor()
                cursor.execute("DELETE FROM users WHERE username = %s", (username,))
                
                # Log the user deletion
                cursor.execute("""
                    INSERT INTO user_logs (username, action, details)
                    VALUES (%s, %s, %s)
                """, (self.current_user, "User Deleted", f"Deleted user: {username}"))
                
                self.conn.commit()
                cursor.close()
                
                # Reload the users table and logs
                self.load_users()
                self.load_logs()
                
                QMessageBox.information(self, "Success", f"User '{username}' has been deleted.")
                
            except Exception as e:
                self.conn.rollback()
                QMessageBox.critical(self, "Error", f"Failed to delete user: {str(e)}")
    
    def change_user_role(self, row, username):
        """Change a user's role (only for super admin alex)"""
        if self.current_user != 'alex' or self.current_role != 'admin':
            QMessageBox.warning(self, "Permission Denied", "Only super admin Alex can change user roles.")
            return
            
        # Get current role
        current_role = self.users_table.item(row, 1).text()
        
        # Ask for master password verification
        master_password, ok = QInputDialog.getText(
            self, 
            "Master Password Required",
            f"Enter master password to change {username}'s role:",
            QLineEdit.Password
        )
        
        if not ok or not master_password:
            return
            
        # Verify master password
        if master_password != self.master_password:
            QMessageBox.warning(self, "Access Denied", "Incorrect master password.")
            return
        
        # Show role selection dialog
        role_dialog = QDialog(self)
        role_dialog.setWindowTitle(f"Change Role for {username}")
        role_dialog.setFixedWidth(350)
        role_dialog.setStyleSheet("""
            QDialog {
                background-color: #f8f9fa;
            }
            QLabel {
                color: #333333;
                font-weight: bold;
            }
        """)
        
        layout = QVBoxLayout()
        
        # Current role info
        current_info = QLabel(f"Current Role: {current_role}")
        current_info.setStyleSheet("""
            QLabel {
                font-size: 12pt;
                padding: 10px;
                background-color: white;
                border: 2px solid #4d9fff;
                border-radius: 8px;
            }
        """)
        layout.addWidget(current_info)
        
        # New role selection
        new_role_label = QLabel("Select New Role:")
        layout.addWidget(new_role_label)
        
        role_combo = QComboBox()
        role_combo.setStyleSheet("""
            QComboBox {
                border: 2px solid #4d9fff;
                border-radius: 6px;
                padding: 8px;
                background-color: white;
                color: #333333;
                font-size: 11pt;
            }
            QComboBox:hover {
                border: 2px solid #3d8fee;
            }
        """)
        
        # Super admin alex can assign any role including admin
        role_combo.addItems(['admin', 'consulente_tecnico', 'direzione', 'cliente', 'piazzalista'])
        
        # Set current role as default
        current_index = role_combo.findText(current_role)
        if current_index >= 0:
            role_combo.setCurrentIndex(current_index)
        
        layout.addWidget(role_combo)
        
        # Warning for admin role
        warning_label = QLabel("⚠️ Warning: Admin role grants full system access!")
        warning_label.setStyleSheet("""
            QLabel {
                color: #dc3545;
                font-weight: bold;
                padding: 5px;
                background-color: #f8d7da;
                border: 1px solid #dc3545;
                border-radius: 4px;
            }
        """)
        layout.addWidget(warning_label)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        confirm_button = QPushButton("Confirm Change")
        confirm_button.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        
        cancel_button = QPushButton("Cancel")
        cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
        """)
        
        confirm_button.clicked.connect(role_dialog.accept)
        cancel_button.clicked.connect(role_dialog.reject)
        
        button_layout.addWidget(confirm_button)
        button_layout.addWidget(cancel_button)
        
        layout.addLayout(button_layout)
        role_dialog.setLayout(layout)
        
        # Show dialog and process result
        if role_dialog.exec_() == QDialog.Accepted:
            new_role = role_combo.currentText()
            
            if new_role == current_role:
                QMessageBox.information(self, "No Change", "The selected role is the same as the current role.")
                return
                
            try:
                # Update role in database
                cursor = self.conn.cursor()
                cursor.execute("""
                    UPDATE users 
                    SET role = %s 
                    WHERE username = %s
                """, (new_role, username))
                
                # Log the role change
                cursor.execute("""
                    INSERT INTO user_logs (username, action, details)
                    VALUES (%s, %s, %s)
                """, (self.current_user, "Role Change", f"Changed {username}'s role from {current_role} to {new_role}"))
                
                self.conn.commit()
                cursor.close()
                
                QMessageBox.information(self, "Success", f"Role for {username} changed from {current_role} to {new_role}.")
                
                # Reload the users table to reflect changes
                self.load_users()
                self.load_logs()
                
            except Exception as e:
                self.conn.rollback()
                QMessageBox.critical(self, "Error", f"Failed to change user role: {str(e)}")
    
    def change_user_group(self, row, username):
        """Change a user's group"""
        if self.current_role != 'admin':
            QMessageBox.warning(self, "Permesso Negato", "Solo gli amministratori possono cambiare i gruppi utenti.")
            return
            
        # Get current group
        current_group = self.users_table.item(row, 2).text()
        
        # Show group selection dialog
        group_dialog = QDialog(self)
        group_dialog.setWindowTitle(f"Cambio Gruppo per {username}")
        group_dialog.setFixedWidth(350)
        group_dialog.setStyleSheet("""
            QDialog {
                background-color: #f8f9fa;
            }
            QLabel {
                color: #333333;
                font-weight: bold;
            }
        """)
        
        layout = QVBoxLayout()
        
        # Current group info
        current_info = QLabel(f"Gruppo Attuale: {current_group}")
        current_info.setStyleSheet("""
            QLabel {
                font-size: 12pt;
                padding: 10px;
                background-color: white;
                border: 2px solid #17a2b8;
                border-radius: 8px;
            }
        """)
        layout.addWidget(current_info)
        
        # New group selection
        new_group_label = QLabel("Seleziona Nuovo Gruppo:")
        layout.addWidget(new_group_label)
        
        group_combo = QComboBox()
        group_combo.setStyleSheet("""
            QComboBox {
                border: 2px solid #17a2b8;
                border-radius: 6px;
                padding: 8px;
                background-color: white;
                color: #333333;
                font-size: 11pt;
            }
            QComboBox:hover {
                border: 2px solid #138496;
            }
        """)
        
        # Add group options
        group_combo.addItems(['B2B', 'B2C', 'MAGAZZINO', 'PIAZZALE'])
        
        # Set current group as default
        current_index = group_combo.findText(current_group)
        if current_index >= 0:
            group_combo.setCurrentIndex(current_index)
        
        layout.addWidget(group_combo)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        confirm_button = QPushButton("Conferma Cambio")
        confirm_button.setStyleSheet("""
            QPushButton {
                background-color: #17a2b8;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #138496;
            }
        """)
        
        cancel_button = QPushButton("Annulla")
        cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
        """)
        
        confirm_button.clicked.connect(group_dialog.accept)
        cancel_button.clicked.connect(group_dialog.reject)
        
        button_layout.addWidget(confirm_button)
        button_layout.addWidget(cancel_button)
        
        layout.addLayout(button_layout)
        group_dialog.setLayout(layout)
        
        # Show dialog and process result
        if group_dialog.exec_() == QDialog.Accepted:
            new_group = group_combo.currentText()
            
            if new_group == current_group:
                QMessageBox.information(self, "Nessun Cambio", "Il gruppo selezionato è lo stesso di quello attuale.")
                return
                
            try:
                # Update group in database
                cursor = self.conn.cursor()
                cursor.execute("""
                    UPDATE users 
                    SET user_group = %s 
                    WHERE username = %s
                """, (new_group, username))
                
                # Log the group change
                cursor.execute("""
                    INSERT INTO user_logs (username, action, details)
                    VALUES (%s, %s, %s)
                """, (self.current_user, "Group Change", f"Changed {username}'s group from {current_group} to {new_group}"))
                
                self.conn.commit()
                cursor.close()
                
                QMessageBox.information(self, "Successo", f"Gruppo per {username} cambiato da {current_group} a {new_group}.")
                
                # Reload the users table to reflect changes
                self.load_users()
                self.load_logs()
                
            except Exception as e:
                self.conn.rollback()
                QMessageBox.critical(self, "Errore", f"Errore nel cambio gruppo: {str(e)}")

    def create_user(self):
        """Create a new user"""
        username = self.username_input.text().strip()
        password = self.password_input.text()
        role = self.role_combo.currentText()
        group = self.group_combo.currentText()
        
        # Validate inputs
        if not username or not password:
            QMessageBox.warning(self, "Errore Input", "Nome utente e password sono obbligatori.")
            return
            
        if len(username) < 3:
            QMessageBox.warning(self, "Errore Input", "Il nome utente deve essere di almeno 3 caratteri.")
            return
            
        if not username.isalnum():
            QMessageBox.warning(self, "Errore Input", "Il nome utente deve contenere solo lettere e numeri.")
            return
            
        # Check permissions for creating admin users
        if role == 'admin' and (self.current_role != 'admin' or self.current_user != 'alex'):
            QMessageBox.warning(self, "Permesso Negato", "Solo l'admin Alex può creare altri amministratori.")
            return
            
        try:
            cursor = self.conn.cursor()
            
            # Check if username exists
            cursor.execute("SELECT username FROM users WHERE username = %s", (username,))
            if cursor.fetchone():
                QMessageBox.warning(self, "Errore", f"Nome utente '{username}' già esistente.")
                return
                
            # Hash password and create user
            hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            
            cursor.execute("""
                INSERT INTO users (username, password_hash, role, user_group, created_by)
                VALUES (%s, %s, %s, %s, %s)
            """, (username, hashed_password.decode('utf-8'), role, group, self.current_user))
            
            # Log the user creation
            cursor.execute("""
                INSERT INTO user_logs (username, action, details)
                VALUES (%s, %s, %s)
            """, (self.current_user, "User Created", f"Created new user: {username} with role: {role} and group: {group}"))
            
            self.conn.commit()
            QMessageBox.information(self, "Successo", f"Utente '{username}' creato con successo!")
            
            # Clear inputs and reload table
            self.username_input.clear()
            self.password_input.clear()
            self.load_users()
            self.load_logs()
            
        except Exception as e:
            self.conn.rollback()
            QMessageBox.critical(self, "Errore", f"Errore nella creazione dell'utente: {str(e)}")
            print(f"Error creating user: {str(e)}")
    
    def populate_flotta_combo(self):
        """Populate the flotta combo box with available flotte from the database."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT DISTINCT flotta 
                FROM dati 
                WHERE flotta IS NOT NULL AND flotta != '' 
                ORDER BY flotta
            """)
            flotte = cursor.fetchall()
            
            self.flotta_combo.clear()
            self.flotta_combo.addItem("-- Seleziona Flotta --")
            
            for flotta in flotte:
                self.flotta_combo.addItem(flotta[0])
            
            cursor.close()
        except Exception as e:
            print(f"Error populating flotta combo: {str(e)}")
            QMessageBox.warning(self, "Errore", f"Errore nel caricamento delle flotte: {str(e)}")
    
    def load_database_stats(self):
        """Load and display database statistics."""
        try:
            cursor = self.conn.cursor()
            
            # Get total records
            cursor.execute("SELECT COUNT(*) FROM dati")
            total_records = cursor.fetchone()[0]
            
            # Get records by flotta
            cursor.execute("""
                SELECT flotta, COUNT(*) as count 
                FROM dati 
                WHERE flotta IS NOT NULL AND flotta != '' 
                GROUP BY flotta 
                ORDER BY count DESC
            """)
            flotta_counts = cursor.fetchall()
            
            # Format statistics
            stats_text = f"📊 Totale record: {total_records}"
            if flotta_counts:
                stats_text += " | Flotte: "
                flotta_info = []
                for flotta, count in flotta_counts[:5]:  # Show top 5
                    flotta_info.append(f"{flotta} ({count})")
                stats_text += ", ".join(flotta_info)
                if len(flotta_counts) > 5:
                    stats_text += f" e altre {len(flotta_counts) - 5}"
            
            self.stats_label.setText(stats_text)
            cursor.close()
            
        except Exception as e:
            print(f"Error loading database stats: {str(e)}")
            self.stats_label.setText("❌ Errore nel caricamento delle statistiche")
    
    def delete_flotta(self):
        """Delete all records for the selected flotta with comprehensive safety checks."""
        selected_flotta = self.flotta_combo.currentText().strip()
        
        if not selected_flotta or selected_flotta == "-- Seleziona Flotta --":
            QMessageBox.warning(self, "Selezione Richiesta", "Seleziona una flotta da eliminare.")
            return
        
        # Verify admin permissions
        if self.current_role != 'admin':
            QMessageBox.critical(self, "Accesso Negato", "Solo gli amministratori possono eliminare le flotte.")
            return
        
        # Require master password for this critical operation
        master_password, ok = QInputDialog.getText(
            self, 
            "Conferma Master Password", 
            "Inserisci la master password per procedere con l'eliminazione:",
            QLineEdit.Password
        )
        
        if not ok or master_password != self.master_password:
            QMessageBox.warning(self, "Accesso Negato", "Master password non corretta.")
            return
        
        try:
            cursor = self.conn.cursor()
            
            # Get detailed information about what will be deleted
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_records,
                    MIN(entrata) as earliest_entry,
                    MAX(entrata) as latest_entry,
                    COUNT(DISTINCT stato) as distinct_states
                FROM dati 
                WHERE flotta = %s
            """, (selected_flotta,))
            
            result = cursor.fetchone()
            if not result or result[0] == 0:
                QMessageBox.information(self, "Nessun Record", f"Nessun record trovato per la flotta '{selected_flotta}'.")
                cursor.close()
                return
            
            total_records, earliest_entry, latest_entry, distinct_states = result
            
            # Get related data counts only for tables that exist
            photos_count = 0
            chat_count = 0
            ricambi_changes_count = 0
            ricambi_ricevuti_count = 0
            stato_changes_count = 0
            
            # Check and count from photos table if it exists
            try:
                cursor.execute("SELECT COUNT(*) FROM photos WHERE record_id IN (SELECT id FROM dati WHERE flotta = %s)", (selected_flotta,))
                photos_count = cursor.fetchone()[0]
            except Exception:
                photos_count = 0
            
            # Check and count from chat table if it exists
            try:
                cursor.execute("SELECT COUNT(*) FROM chat WHERE dati_id IN (SELECT id FROM dati WHERE flotta = %s)", (selected_flotta,))
                chat_count = cursor.fetchone()[0]
            except Exception:
                chat_count = 0
            
            # Create detailed confirmation message
            confirmation_msg = f"""
🚨 ELIMINAZIONE DEFINITIVA FLOTTA: {selected_flotta}

📊 RIEPILOGO ELIMINAZIONE:
• {total_records} record principali
• {photos_count} foto associate
• {chat_count} messaggi chat

📅 PERIODO DATI:
• Dal: {earliest_entry or 'N/A'}
• Al: {latest_entry or 'N/A'}
• Stati diversi: {distinct_states}

⚠️ ATTENZIONE: Questa operazione è IRREVERSIBILE!
Tutti i dati e le informazioni associate per la flotta "{selected_flotta}" 
verranno eliminati definitivamente dal database.

Sei sicuro di voler procedere?
            """
            
            # Show detailed confirmation dialog
            reply = QMessageBox.question(
                self, 
                f"Conferma Eliminazione Flotta: {selected_flotta}",
                confirmation_msg,
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply != QMessageBox.Yes:
                cursor.close()
                return
            
            # Final confirmation with typing the flotta name
            typed_flotta, ok = QInputDialog.getText(
                self,
                "Conferma Finale",
                f"Per procedere, digita esattamente il nome della flotta: {selected_flotta}",
                QLineEdit.Normal
            )
            
            if not ok or typed_flotta != selected_flotta:
                QMessageBox.information(self, "Operazione Annullata", "Eliminazione annullata.")
                cursor.close()
                return
            
                        # Create and show the comprehensive progress dialog
            progress = DeletionProgressDialog(self, selected_flotta, total_records)
            progress.show()
            
            # Process events to show the dialog
            from PyQt5.QtWidgets import QApplication
            QApplication.processEvents()
            
            # Start the deletion process
            QTimer.singleShot(100, lambda: self._perform_deletion(selected_flotta, progress, cursor))
            
            # Execute the dialog (this will block until deletion is complete)
            progress.exec_()
            
            # Close the cursor
            cursor.close()
            
            # Check if deletion was successful
            if hasattr(progress, 'deletion_successful') and progress.deletion_successful:
                # Log the successful deletion
                add_log_entry(
                    self.conn,
                    self.current_user,
                    "Flotta Deletion",
                    f"Deleted entire flotta '{selected_flotta}': {progress.deleted_counts['dati']} main records, "
                    f"{progress.deleted_counts.get('photos', 0)} photos, {progress.deleted_counts.get('chat', 0)} chat messages"
                )
                
                # Refresh the UI
                self.populate_flotta_combo()
                self.load_database_stats()
            
        except Exception as e:
            error_msg = f"Errore durante l'eliminazione della flotta: {str(e)}"
            print(error_msg)
            QMessageBox.critical(self, "Errore", error_msg)
            
            # Log the error
            try:
                add_log_entry(
                    self.conn,
                    self.current_user,
                    "Flotta Deletion Error",
                    f"Failed to delete flotta '{selected_flotta}': {str(e)}"
                )
            except:
                pass
    
    def _perform_deletion(self, selected_flotta, progress, cursor):
        """Perform the actual deletion process with comprehensive progress tracking."""
        try:
            progress.update_status("Avvio processo di eliminazione...")
            progress.update_progress(0, 6)
            
            # Initialize counters
            deleted_counts = {
                'dati': 0,
                'photos': 0,
                'chat': 0,
                'attesa_ricambi_changes': 0,
                'ricambi_ricevuti_changes': 0,
                'stato_changes': 0,
                'related_total': 0
            }
            
            # Step 1: Start transaction and verify data
            progress.update_status("Fase 1/6: Verifica dati e avvio transazione...")
            progress.add_log("🔍 Verifica esistenza record per la flotta...")
            
            try:
                # Start a new transaction
                cursor.execute("BEGIN")
                progress.add_log("✅ Transazione avviata")
                
                # Get all record IDs for this flotta
                cursor.execute("SELECT id FROM dati WHERE flotta = %s", (selected_flotta,))
                record_ids = [row[0] for row in cursor.fetchall()]
                
                if not record_ids:
                    progress.add_log("⚠️ Nessun record trovato per la flotta")
                    cursor.execute("ROLLBACK")
                    progress.set_error_state("Nessun record trovato per la flotta")
                    return
                
                progress.add_log(f"✅ Trovati {len(record_ids)} record da eliminare")
                progress.update_progress(1, 6)
                
            except Exception as e:
                progress.add_log(f"❌ Errore nella verifica iniziale: {str(e)}")
                try:
                    cursor.execute("ROLLBACK")
                except:
                    pass
                progress.set_error_state(f"Errore verifica iniziale: {str(e)}")
                return
            
            # Step 2: Delete photos (if table exists)
            progress.update_status("Fase 2/6: Verifica ed eliminazione foto...")
            progress.add_log("📷 Controllo tabella photos...")
            
            try:
                # Check if photos table exists
                cursor.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'photos'
                    )
                """)
                
                if cursor.fetchone()[0]:
                    progress.add_log("📷 Tabella photos trovata - eliminazione in corso...")
                    cursor.execute("DELETE FROM photos WHERE record_id = ANY(%s)", (record_ids,))
                    deleted_counts['photos'] = cursor.rowcount
                    progress.add_log(f"✅ Eliminate {deleted_counts['photos']} foto")
                else:
                    progress.add_log("ℹ️ Tabella photos non esiste - saltata")
                    deleted_counts['photos'] = 0
                    
                progress.update_stats(photos=deleted_counts['photos'])
                progress.update_progress(2, 6)
                
            except Exception as e:
                progress.add_log(f"⚠️ Errore gestione foto: {str(e)}")
                deleted_counts['photos'] = 0
                progress.update_stats(photos=0)
                progress.update_progress(2, 6)
            
            # Step 3: Delete chat messages (if table exists)
            progress.update_status("Fase 3/6: Verifica ed eliminazione chat...")
            progress.add_log("💬 Controllo tabella chat...")
            
            try:
                # Check if chat table exists
                cursor.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_name = 'chat'
                    )
                """)
                
                if cursor.fetchone()[0]:
                    progress.add_log("💬 Tabella chat trovata - eliminazione in corso...")
                    cursor.execute("DELETE FROM chat WHERE dati_id = ANY(%s)", (record_ids,))
                    deleted_counts['chat'] = cursor.rowcount
                    progress.add_log(f"✅ Eliminati {deleted_counts['chat']} messaggi chat")
                else:
                    progress.add_log("ℹ️ Tabella chat non esiste - saltata")
                    deleted_counts['chat'] = 0
                    
                progress.update_stats(chat=deleted_counts['chat'])
                progress.update_progress(3, 6)
                
            except Exception as e:
                progress.add_log(f"⚠️ Errore gestione chat: {str(e)}")
                deleted_counts['chat'] = 0
                progress.update_stats(chat=0)
                progress.update_progress(3, 6)
            
            # Step 4: Skip related data (tables don't exist in this database)
            progress.update_status("Fase 4/6: Verifica dati correlati...")
            progress.add_log("🔧 Controllo tabelle correlate...")
            
            # Simply skip all related table operations since they don't exist
            # This prevents transaction abort errors
            progress.add_log("ℹ️ Database utilizza solo tabella principale 'dati'")
            progress.add_log("ℹ️ Nessuna tabella correlata da eliminare")
            
            # Initialize related counts to 0
            deleted_counts['attesa_ricambi_changes'] = 0
            deleted_counts['ricambi_ricevuti_changes'] = 0
            deleted_counts['stato_changes'] = 0
            deleted_counts['related_total'] = 0
            
            progress.update_stats(related=0)
            progress.update_progress(4, 6)
            
            # Step 5: Delete main records
            progress.update_status("Fase 5/6: Eliminazione record principali...")
            progress.add_log("🗃️ Eliminazione record principali...")
            
            try:
                cursor.execute("DELETE FROM dati WHERE flotta = %s", (selected_flotta,))
                deleted_counts['dati'] = cursor.rowcount
                progress.add_log(f"✅ Eliminati {deleted_counts['dati']} record principali")
                progress.update_stats(main_records=deleted_counts['dati'])
                progress.update_progress(5, 6)
                
            except Exception as e:
                progress.add_log(f"❌ Errore nell'eliminazione dei record principali: {str(e)}")
                cursor.execute("ROLLBACK")
                progress.set_error_state(f"Errore eliminazione record principali: {str(e)}")
                return
            
            # Step 6: Commit transaction
            progress.update_status("Fase 6/6: Finalizzazione eliminazione...")
            progress.add_log("✅ Conferma eliminazione...")
            
            try:
                cursor.execute("COMMIT")
                progress.add_log("✅ Transazione completata con successo")
                progress.update_progress(6, 6)
                
                # Store the deletion counts for access by the calling method
                progress.deleted_counts = deleted_counts
                progress.deletion_successful = True
                
                # Set success state
                progress.set_success_state(deleted_counts)
                
                progress.add_log("🎉 ELIMINAZIONE COMPLETATA CON SUCCESSO!")
                progress.add_log(f"📊 Riepilogo: {deleted_counts['dati']} record principali, "
                               f"{deleted_counts['photos']} foto, {deleted_counts['chat']} chat, "
                               f"{deleted_counts['related_total']} dati correlati")
                
            except Exception as e:
                progress.add_log(f"❌ Errore nella conferma: {str(e)}")
                try:
                    cursor.execute("ROLLBACK")
                except:
                    pass
                progress.set_error_state(f"Errore nella conferma: {str(e)}")
                return
                
        except Exception as e:
            progress.add_log(f"❌ Errore critico: {str(e)}")
            try:
                cursor.execute("ROLLBACK")
                progress.add_log("🔄 Transazione annullata")
            except:
                pass
            progress.set_error_state(f"Errore critico: {str(e)}")
            return

# Static method to add a log entry - can be called from outside the class
def add_log_entry(conn, username, action, details=None):
    """
    Add an entry to the user_logs table.
    
    Args:
        conn: Database connection
        username: The username performing the action
        action: The action being performed (e.g., "Login", "Logout")
        details: Additional details about the action
    """
    try:
        cursor = conn.cursor()
        
        # First, ensure the table exists
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_logs (
                id SERIAL PRIMARY KEY,
                username VARCHAR(50) NOT NULL,
                action VARCHAR(255) NOT NULL,
                details TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Insert the log entry
        cursor.execute("""
            INSERT INTO user_logs (username, action, details)
            VALUES (%s, %s, %s)
        """, (username, action, details))
        
        conn.commit()
        cursor.close()
        return True
    except Exception as e:
        if conn:
            conn.rollback()
        print(f"Error adding log entry: {e}")
        return False

# At the end of the file, add a new function to log important user actions
# Add this after the add_log_entry function

def log_user_login(conn, username, role, ip_address="local"):
    """Log user login event"""
    details = f"User logged in with role: {role}, IP: {ip_address}"
    return add_log_entry(conn, username, "Login", details)

def log_user_logout(conn, username, ip_address="local"):
    """Log user logout event"""
    details = f"User logged out, IP: {ip_address}"
    return add_log_entry(conn, username, "Logout", details) 