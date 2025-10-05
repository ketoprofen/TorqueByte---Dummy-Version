from PyQt5.QtWidgets import (QMainWindow, QVBoxLayout, QWidget,  
                             QMessageBox, QLabel,  QSizePolicy, QSpacerItem,)
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QAction
import sys
import os
import pandas as pd 
from database import engine
from closeable_tab_widget import CloseableTabWidget, TabManager
from targa_audit_window import TargaAuditWindow
from admin_panel_window import AdminPanelWindow
from statistiche_window import StatisticheWindow

def resource_path(relative_path):
    """Helper to find resources when frozen with PyInstaller."""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    
    # Ensure the path exists
    full_path = os.path.join(base_path, relative_path)
    if not os.path.exists(full_path):
        print(f"Warning: Resource not found: {full_path}")
        return relative_path  # Return original path if resource not found
    
    return full_path

class MainWindow(QMainWindow):
    def __init__(self, db_conn, logged_in_user, user_role, user_group='B2B'):
        super().__init__()
        self.conn = db_conn
        self.logged_in_user = logged_in_user  # Store the logged-in username
        self.user_role = user_role  # Store the user's role
        self.user_group = user_group  # Store the user's group (B2B, B2C, MAGAZZINO, PIAZZALE)
        self._connection_dialog_shown = False  # Track if connection error dialog is already shown
        self._connection_error_timer = None  # Timer to prevent rapid-fire connection errors
        
        # Keep track of child windows for proper management
        self.child_windows = []

        self.cursor = self.conn.cursor()
        
        # Initialize database tables for update system
        self.init_update_system_tables()
        
        # Import the logging function
        try:
            from config_tab import add_log_entry
            self.add_log_entry = add_log_entry
        except ImportError:
            # Define a dummy function if import fails
            self.add_log_entry = lambda conn, username, action, details: None
            print("Warning: Logging functionality not available")
        
        self.setWindowTitle("TorqueByte - Rctopcar")
        
        # Use resource_path for the logo
        logo_path = resource_path('logo_2.png')
        self.setWindowIcon(QIcon(logo_path))
        
        self.resize(1400, 600)
        
        # Create menu bar
        self.menu_bar = self.menuBar()
        
        # Style the main window and menu bar to match the app's color scheme
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f9f9f9;
            }
            QMenuBar {
                background-color: #f0f0f0;
                color: #333333;
                border-bottom: 1px solid #cccccc;
                padding: 2px;
                font-size: 11px;
            }
            QMenuBar::item {
                background-color: transparent;
                padding: 4px 8px;
                margin: 1px;
                border-radius: 3px;
            }
            QMenuBar::item:selected {
                background-color: #e0e0e0;
                color: #333333;
            }
            QMenuBar::item:pressed {
                background-color: #d0d0d0;
            }
            QMenu {
                background-color: #f9f9f9;
                color: #333333;
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 2px;
            }
            QMenu::item {
                padding: 6px 20px;
                background-color: transparent;
            }
            QMenu::item:selected {
                background-color: #e0e0e0;
                color: #333333;
            }
            QMenu::separator {
                height: 1px;
                background-color: #cccccc;
                margin: 2px 5px;
            }
        """)
        
        # Main layout and tabs - use closeable tab widget
        self.tab_widget = CloseableTabWidget()
        self.layout = QVBoxLayout()
        
        # Create tab manager
        self.tab_manager = TabManager(self, self.tab_widget)
        
        # Create Windows menu for reopening closed tabs
        self.windows_menu = self.tab_manager.create_windows_menu(self.menu_bar)
        
        # Define group-based and role-based access control
        # Check if user is in B2B group or PIAZZALE group (PIAZZALE gets inserimento_dati access)
        if self.user_group == 'B2B':
            # B2B users get normal role-based permissions
            # Distinguish between super admin (alex) and regular admins
            is_super_admin = (self.user_role == 'admin' and self.logged_in_user.lower() == 'alex')
            
            if is_super_admin:
                # Super admin (alex hardcoded) - access to everything
                permissions = ['inserimento_dati', 'stato_lavorazioni', 'stato_lavorazioni_2', 'statistiche', 'export_excels', 'info_aggiornamenti']
            elif self.user_role == 'admin':
                # Admin users - extended access including stato_lavorazioni_2, both statistiche
                permissions = ['inserimento_dati', 'stato_lavorazioni', 'stato_lavorazioni_2', 'statistiche', 'export_excels', 'info_aggiornamenti']
            elif self.user_role == 'consulente_tecnico':
                # Consulente tecnico - extended access including stato_lavorazioni_2 and both statistiche
                permissions = ['inserimento_dati', 'stato_lavorazioni', 'stato_lavorazioni_2', 'statistiche', 'export_excels', 'info_aggiornamenti']
            elif self.user_role == 'direzione':
                # Direzione - management view with both stato_lavorazioni and both statistiche
                permissions = ['stato_lavorazioni', 'stato_lavorazioni_2', 'statistiche', 'export_excels', 'info_aggiornamenti']
            elif self.user_role == 'piazzalista':
                # Piazzalista - only inserimento_dati (with restrictions) and info_aggiornamenti
                permissions = ['inserimento_dati', 'info_aggiornamenti']
            else:
                # Default for unknown roles in B2B
                permissions = ['info_aggiornamenti']
        elif self.user_group == 'PIAZZALE':
            # PIAZZALE group gets inserimento_dati access regardless of role
            permissions = ['inserimento_dati', 'info_aggiornamenti']
        else:
            # Users in B2C, MAGAZZINO groups get no access - show placeholder interface
            permissions = []
        
        # Store permissions for later use
        self.user_permissions = permissions
        
        # Check if user should see full interface or placeholder
        if self.user_group in ['B2B', 'PIAZZALE']:
            # Create full interface for B2B and PIAZZALE users
            self.create_full_interface(permissions)
        else:
            # Create placeholder interface for B2C, MAGAZZINO users
            self.create_placeholder_interface()

        # Add user info to window title with group information
        self.setWindowTitle(f"TorqueByte - Rctopcar ({self.logged_in_user} - {self.user_role} - {self.user_group})")

    def create_full_interface(self, permissions):
        """Create the full interface for B2B users"""
        # Create menus that depend on permissions
        self.create_statistiche_menu()
        self.create_tools_menu()
        
        # Create Help menu as the last menu
        self.help_menu = self.tab_manager.create_help_menu(self.menu_bar)
        
        # Create initial tabs using tab manager
        self.tab_manager.create_initial_tabs(permissions)
        
        # Set layout
        self.layout.addWidget(self.tab_widget)
        self.central_widget = QWidget()
        self.central_widget.setLayout(self.layout)
        self.setCentralWidget(self.central_widget)

    def create_placeholder_interface(self):
        """Create placeholder interface for non-B2B groups (B2C, MAGAZZINO, PIAZZALE)"""
        # Create minimal menu for placeholder interface
        help_menu = self.menu_bar.addMenu('&Aiuto')
        
        # Create a simple placeholder widget
        placeholder_widget = QWidget()
        placeholder_layout = QVBoxLayout()
        
        # Add some spacing at the top
        placeholder_layout.addSpacerItem(QSpacerItem(20, 100, QSizePolicy.Minimum, QSizePolicy.Expanding))
        
        # Create main message
        message_label = QLabel("Stiamo implementando il tutto a breve.")
        message_label.setAlignment(Qt.AlignCenter)
        message_label.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: bold;
                color: #333333;
                padding: 20px;
                background-color: #f9f9f9;
                border: 2px solid #e0e0e0;
                border-radius: 10px;
                margin: 20px;
            }
        """)
        placeholder_layout.addWidget(message_label)
        
        # Add group-specific information
        group_info_label = QLabel(f"Gruppo Utente: {self.user_group}")
        group_info_label.setAlignment(Qt.AlignCenter)
        group_info_label.setStyleSheet("""
            QLabel {
                font-size: 16px;
                color: #666666;
                padding: 10px;
                margin: 10px;
            }
        """)
        placeholder_layout.addWidget(group_info_label)
        
        # Add a note about coming soon functionality
        coming_soon_label = QLabel("Le funzionalità specifiche per il tuo gruppo\nsaranno disponibili a breve.")
        coming_soon_label.setAlignment(Qt.AlignCenter)
        coming_soon_label.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #888888;
                padding: 15px;
                margin: 10px;
                font-style: italic;
            }
        """)
        placeholder_layout.addWidget(coming_soon_label)
        
        # Add bottom spacing
        placeholder_layout.addSpacerItem(QSpacerItem(20, 100, QSizePolicy.Minimum, QSizePolicy.Expanding))
        
        placeholder_widget.setLayout(placeholder_layout)
        self.setCentralWidget(placeholder_widget)

    def create_statistiche_menu(self):
        """Create Statistiche menu for statistics windows"""
        statistiche_menu = self.menu_bar.addMenu('&Statistiche')
        
        # Only show to users with statistiche permission
        if 'statistiche' in self.user_permissions:
            statistiche_action = QAction("📊 &Statistiche", self)
            statistiche_action.setShortcut("Ctrl+S")
            statistiche_action.setStatusTip("Apri la finestra Statistiche")
            statistiche_action.triggered.connect(self.open_statistiche_window)
            statistiche_menu.addAction(statistiche_action)
        
        # If no actions were added, hide the menu
        if statistiche_menu.isEmpty():
            statistiche_menu.menuAction().setVisible(False)

    def create_tools_menu(self):
        """Create Tools menu with utility functions"""
        tools_menu = self.menu_bar.addMenu('&Strumenti')
        
        # Admin tools - Only for admin users
        if self.user_role == 'admin':
            targa_audit_action = QAction("🔍 &Sistema Audit Targhe", self)
            targa_audit_action.setShortcut("Ctrl+T")
            targa_audit_action.setStatusTip("Apri il sistema di audit e ricerca targhe")
            targa_audit_action.triggered.connect(self.open_targa_audit_window)
            tools_menu.addAction(targa_audit_action)
            
            # Admin Panel
            admin_panel_action = QAction("⚙️ &Pannello Admin", self)
            admin_panel_action.setShortcut("Ctrl+A")
            admin_panel_action.setStatusTip("Apri il pannello di amministrazione")
            admin_panel_action.triggered.connect(self.open_admin_panel_window)
            tools_menu.addAction(admin_panel_action)
            
            # Separator
            tools_menu.addSeparator()
        
        # Add other tools here in the future
        # For now, if no admin tools, add a placeholder
        if self.user_role != 'admin':
            no_tools_action = QAction("Nessuno strumento disponibile per questo ruolo", self)
            no_tools_action.setEnabled(False)
            tools_menu.addAction(no_tools_action)

    def open_targa_audit_window(self):
        """Open the Targa Audit window"""
        try:
            if not hasattr(self, 'targa_audit_window') or not self.targa_audit_window.isVisible():
                self.targa_audit_window = TargaAuditWindow(
                    self.conn, 
                    self.logged_in_user, 
                    self.user_role
                )
                
                # Pass current_user to child widgets for tracking
                self.targa_audit_window.current_user = self.logged_in_user
                
                # Add to child windows list for management
                self.child_windows.append(self.targa_audit_window)
                
                # Ensure proper window flags and positioning
                self.targa_audit_window.setWindowFlags(Qt.Window | Qt.WindowTitleHint | Qt.WindowSystemMenuHint | Qt.WindowCloseButtonHint | Qt.WindowMinMaxButtonsHint)
                
                # Center the window
                self.targa_audit_window.setGeometry(
                    self.x() + 50, 
                    self.y() + 50, 
                    1400, 
                    900
                )
                
                self.targa_audit_window.show()
                self.targa_audit_window.raise_()
                self.targa_audit_window.activateWindow()
            else:
                # If window already exists, just bring it to front
                self.targa_audit_window.raise_()
                self.targa_audit_window.activateWindow()
                
        except Exception as e:
            QMessageBox.critical(
                self, 
                "Errore", 
                f"Errore nell'apertura del Sistema Audit Targhe:\n{str(e)}"
            )
            print(f"Error opening Targa Audit window: {e}")

    def open_admin_panel_window(self):
        """Open the Admin Panel window"""
        try:
            if not hasattr(self, 'admin_panel_window') or not self.admin_panel_window.isVisible():
                self.admin_panel_window = AdminPanelWindow(
                    self.conn, 
                    self.logged_in_user, 
                    self.user_role
                )
                
                # Pass current_user to child widgets for tracking
                self.admin_panel_window.current_user = self.logged_in_user
                
                # Add to child windows list for management
                self.child_windows.append(self.admin_panel_window)
                
                # Ensure proper window flags and positioning
                self.admin_panel_window.setWindowFlags(Qt.Window | Qt.WindowTitleHint | Qt.WindowSystemMenuHint | Qt.WindowCloseButtonHint | Qt.WindowMinMaxButtonsHint)
                
                # Center the window
                self.admin_panel_window.setGeometry(
                    self.x() + 50, 
                    self.y() + 50, 
                    1200, 
                    700
                )
                
                self.admin_panel_window.show()
                self.admin_panel_window.raise_()
                self.admin_panel_window.activateWindow()
            else:
                # If window already exists, just bring it to front
                self.admin_panel_window.raise_()
                self.admin_panel_window.activateWindow()
                
        except Exception as e:
            QMessageBox.critical(
                self, 
                "Errore", 
                f"Errore nell'apertura del Pannello Admin:\n{str(e)}"
            )
            print(f"Error opening Admin Panel window: {e}")

    def open_statistiche_window(self):
        """Open the Statistiche window"""
        try:
            if not hasattr(self, 'statistiche_window') or not self.statistiche_window.isVisible():
                self.statistiche_window = StatisticheWindow(
                    self.conn, 
                    self.logged_in_user, 
                    self.user_role
                )

                # Pass current_user to child widgets for tracking
                self.statistiche_window.current_user = self.logged_in_user
                
                # Add to child windows list for management
                self.child_windows.append(self.statistiche_window)
                
                # Ensure proper window flags and positioning
                self.statistiche_window.setWindowFlags(Qt.Window | Qt.WindowTitleHint | Qt.WindowSystemMenuHint | Qt.WindowCloseButtonHint | Qt.WindowMinMaxButtonsHint)

                # Center the window
                self.statistiche_window.setGeometry(
                    self.x() + 50, 
                    self.y() + 50, 
                    1200, 
                    700
                )

                self.statistiche_window.show()
                self.statistiche_window.raise_()
                self.statistiche_window.activateWindow()
            else:
                # If window already exists, just bring it to front
                self.statistiche_window.raise_()
                self.statistiche_window.activateWindow()

        except Exception as e:
            QMessageBox.critical(
                self, 
                "Errore", 
                f"Errore nell'apertura della finestra Statistiche:\n{str(e)}"
            )
            print(f"Error opening Statistiche window: {e}")

    def redirect_to_aggiorna_dati(self, targa, stato=None):
        """
        Redirects to the 'Aggiorna Dati' tab in the InserimentoDati tab
        and searches for the specified targa.
        """
        # Check if the tab is open, if not reopen it
        if not self.tab_widget.is_tab_open("📝 Inserimento Dati"):
            self.tab_widget.reopen_tab("📝 Inserimento Dati")
        
        # Switch to the InserimentoDati tab
        self.tab_widget.setCurrentWidget(self.inserimento_dati_tab)
        
        # Switch to the 'Aggiorna Dati' sub-tab
        self.inserimento_dati_tab.sub_tab_widget.setCurrentIndex(1)  # Assuming Aggiorna Dati is the second tab
        
        # Set the targa in the search field
        self.inserimento_dati_tab.search_targa.setText(targa)
        
        # Trigger the search using the helper with the from_stato_lavorazioni flag
        self.inserimento_dati_tab.helper.search_record(from_stato_lavorazioni=True, stato=stato)

    def setup_file_operations_tab(self):
        from PyQt5.QtWidgets import (QVBoxLayout, QHBoxLayout, QGroupBox, QRadioButton, 
                                    QLineEdit, QCheckBox, QPushButton, QLabel, QFrame,
                                    QSizePolicy, QSpacerItem, QComboBox)
        from PyQt5.QtGui import QFont, QIcon, QPixmap
        from PyQt5.QtCore import Qt
        from datetime import datetime
        
        # Main layout
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Title
        title_label = QLabel("Esportazione ed Importazione Dati")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)
        
        # Separator line
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        main_layout.addWidget(line)
        
        # Export options group
        export_group = QGroupBox("Opzioni di Esportazione")
        export_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        export_layout = QVBoxLayout()
        export_layout.setSpacing(10)
        
        # Radio buttons with better styling - make them smaller
        radio_style = """
            QRadioButton {
                padding: 3px;
                font-size: 10pt;
                margin-bottom: 2px;
            }
            QRadioButton::indicator {
                width: 13px;
                height: 13px;
            }
            QRadioButton::indicator:checked {
                background-color: #4a90e2;
                border: 2px solid white;
                border-radius: 6px;
            }
            QRadioButton::indicator:unchecked {
                background-color: white;
                border: 2px solid #cccccc;
                border-radius: 6px;
            }
            /* Remove background highlight when selected */
            QRadioButton:checked {
                background-color: transparent;
            }
        """
        
        self.radio_export_all_data = QRadioButton("Estrapola Tutti Dati")
        self.radio_export_all_data.setStyleSheet(radio_style)
        
        self.radio_export_exclude_consegnata = QRadioButton("Estrapola Dati Senza Stato Consegnata")
        self.radio_export_exclude_consegnata.setStyleSheet(radio_style)
        
        self.radio_export_only_consegnata = QRadioButton("Estrapola Dati Solo Consegnata")
        self.radio_export_only_consegnata.setStyleSheet(radio_style)
        
        self.radio_export_by_flotta = QRadioButton("Estrapola Dati per Flotta - File da mandare ai clienti - format unico per tutti")
        self.radio_export_by_flotta.setStyleSheet(radio_style)
        
        self.radio_export_all_data.setChecked(True)
        
        export_layout.addWidget(self.radio_export_all_data)
        
        # Add date range selection for "Estrapola Tutti Dati"
        self.year_range_all_data_layout = QVBoxLayout()
        
        # From date row
        from_date_layout = QHBoxLayout()
        from_date_label = QLabel("Data da:")
        from_date_label.setFixedWidth(60)
        
        self.day_from_combo_all = QComboBox()
        self.day_from_combo_all.addItem("Tutto")
        for day in range(1, 32):
            self.day_from_combo_all.addItem(str(day).zfill(2))
        self.day_from_combo_all.setFixedWidth(60)
        
        self.month_from_combo_all = QComboBox()
        self.month_from_combo_all.addItem("Tutto")
        months = ["Gennaio", "Febbraio", "Marzo", "Aprile", "Maggio", "Giugno",
                 "Luglio", "Agosto", "Settembre", "Ottobre", "Novembre", "Dicembre"]
        for i, month in enumerate(months, 1):
            self.month_from_combo_all.addItem(f"{str(i).zfill(2)} - {month}")
        self.month_from_combo_all.setFixedWidth(120)
        
        self.year_from_combo_all = QComboBox()
        current_year = datetime.now().year
        for year in range(current_year - 10, current_year + 2):
            self.year_from_combo_all.addItem(str(year))
        self.year_from_combo_all.setCurrentText(str(current_year))
        self.year_from_combo_all.setFixedWidth(80)
        
        from_date_layout.addWidget(from_date_label)
        from_date_layout.addWidget(self.day_from_combo_all)
        from_date_layout.addWidget(self.month_from_combo_all)
        from_date_layout.addWidget(self.year_from_combo_all)
        from_date_layout.addStretch()
        
        # To date row
        to_date_layout = QHBoxLayout()
        to_date_label = QLabel("Data a:")
        to_date_label.setFixedWidth(60)
        
        self.day_to_combo_all = QComboBox()
        self.day_to_combo_all.addItem("Tutto")
        for day in range(1, 32):
            self.day_to_combo_all.addItem(str(day).zfill(2))
        self.day_to_combo_all.setFixedWidth(60)
        
        self.month_to_combo_all = QComboBox()
        self.month_to_combo_all.addItem("Tutto")
        for i, month in enumerate(months, 1):
            self.month_to_combo_all.addItem(f"{str(i).zfill(2)} - {month}")
        self.month_to_combo_all.setFixedWidth(120)
        
        self.year_to_combo_all = QComboBox()
        for year in range(current_year - 10, current_year + 2):
            self.year_to_combo_all.addItem(str(year))
        self.year_to_combo_all.setCurrentText(str(current_year))
        self.year_to_combo_all.setFixedWidth(80)
        
        to_date_layout.addWidget(to_date_label)
        to_date_layout.addWidget(self.day_to_combo_all)
        to_date_layout.addWidget(self.month_to_combo_all)
        to_date_layout.addWidget(self.year_to_combo_all)
        to_date_layout.addStretch()
        
        self.year_range_all_data_layout.addLayout(from_date_layout)
        self.year_range_all_data_layout.addLayout(to_date_layout)
        
        export_layout.addLayout(self.year_range_all_data_layout)
        
        export_layout.addWidget(self.radio_export_exclude_consegnata)
        export_layout.addWidget(self.radio_export_only_consegnata)
        export_layout.addWidget(self.radio_export_by_flotta)
        
        # Flotta input with label in a horizontal layout - make it smaller
        flotta_layout = QHBoxLayout()
        flotta_layout.setSpacing(5)
        flotta_label = QLabel("Flotta:")
        flotta_label.setFixedWidth(40)
        self.text_flotta_extrapolate = QLineEdit()
        self.text_flotta_extrapolate.setPlaceholderText("Inserisci nome della flotta")
        
        # Add date range selection for filtering by entrata date  
        year_range_layout = QVBoxLayout()
        year_range_layout.setSpacing(5)
        
        # From date row for flotta
        from_date_flotta_layout = QHBoxLayout()
        from_date_flotta_label = QLabel("Data da:")
        from_date_flotta_label.setFixedWidth(60)
        
        self.day_from_combo = QComboBox()
        self.day_from_combo.addItem("Tutto")
        for day in range(1, 32):
            self.day_from_combo.addItem(str(day).zfill(2))
        self.day_from_combo.setFixedWidth(60)
        
        self.month_from_combo = QComboBox()
        self.month_from_combo.addItem("Tutto")
        for i, month in enumerate(months, 1):
            self.month_from_combo.addItem(f"{str(i).zfill(2)} - {month}")
        self.month_from_combo.setFixedWidth(120)
        
        self.year_from_combo = QComboBox()
        for year in range(current_year - 10, current_year + 2):
            self.year_from_combo.addItem(str(year))
        self.year_from_combo.setCurrentText(str(current_year))
        self.year_from_combo.setFixedWidth(80)
        
        from_date_flotta_layout.addWidget(from_date_flotta_label)
        from_date_flotta_layout.addWidget(self.day_from_combo)
        from_date_flotta_layout.addWidget(self.month_from_combo)
        from_date_flotta_layout.addWidget(self.year_from_combo)
        from_date_flotta_layout.addStretch()
        
        # To date row for flotta
        to_date_flotta_layout = QHBoxLayout()
        to_date_flotta_label = QLabel("Data a:")
        to_date_flotta_label.setFixedWidth(60)
        
        self.day_to_combo = QComboBox()
        self.day_to_combo.addItem("Tutto")
        for day in range(1, 32):
            self.day_to_combo.addItem(str(day).zfill(2))
        self.day_to_combo.setFixedWidth(60)
        
        self.month_to_combo = QComboBox()
        self.month_to_combo.addItem("Tutto")
        for i, month in enumerate(months, 1):
            self.month_to_combo.addItem(f"{str(i).zfill(2)} - {month}")
        self.month_to_combo.setFixedWidth(120)
        
        self.year_to_combo = QComboBox()
        for year in range(current_year - 10, current_year + 2):
            self.year_to_combo.addItem(str(year))
        self.year_to_combo.setCurrentText(str(current_year))
        self.year_to_combo.setFixedWidth(80)
        
        to_date_flotta_layout.addWidget(to_date_flotta_label)
        to_date_flotta_layout.addWidget(self.day_to_combo)
        to_date_flotta_layout.addWidget(self.month_to_combo)
        to_date_flotta_layout.addWidget(self.year_to_combo)
        to_date_flotta_layout.addStretch()
        
        year_range_layout.addLayout(from_date_flotta_layout)
        year_range_layout.addLayout(to_date_flotta_layout)
        
        # Save reference to year_range_layout
        self.year_range_layout = year_range_layout
        
        # Initially hide the year range fields for flotta
        self.toggle_year_range_visibility(False)
        
        # Initially show the year range fields for all data
        self.toggle_year_range_all_data_visibility(True)
        
        # Connect radio button signals
        self.radio_export_by_flotta.toggled.connect(lambda checked: self.toggle_year_range_visibility(checked))
        self.radio_export_all_data.toggled.connect(lambda checked: self.toggle_year_range_all_data_visibility(checked))
        
        flotta_layout.addWidget(flotta_label)
        flotta_layout.addWidget(self.text_flotta_extrapolate)
        
        # Checkbox for "Solo Consegnata" - make it smaller
        self.checkbox_only_consegnata = QCheckBox("Solo Consegnata")
        self.checkbox_only_consegnata.setStyleSheet("QCheckBox { font-size: 10pt; }")
        
        export_layout.addLayout(flotta_layout)
        export_layout.addLayout(year_range_layout)
        export_layout.addWidget(self.checkbox_only_consegnata)
        
        export_group.setLayout(export_layout)
        main_layout.addWidget(export_group)
        
        # Buttons in a horizontal layout
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)
        
        # Export button with icon and better styling
        self.export_button = QPushButton("  Estrapola Dati")
        self.export_button.setIcon(QIcon("icons/export.png"))  # Add an icon if available
        self.export_button.setStyleSheet("""
            QPushButton {
                background-color: #4a90e2;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 10px 15px;
                font-size: 12pt;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #357abd;
            }
            QPushButton:pressed {
                background-color: #2a5885;
            }
        """)
        self.export_button.clicked.connect(self.handle_export)
        self.export_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.export_button.setMinimumHeight(40)
        
        # Import section with multiple options
        import_layout = QVBoxLayout()
        
        # Import group label
        import_label = QLabel("Importazione:")
        import_label.setStyleSheet("font-weight: bold; font-size: 10pt;")
        import_layout.addWidget(import_label)
        
        # Standard import button
        self.import_button = QPushButton("  Importa Dati Standard")
        self.import_button.setIcon(QIcon("icons/import.png"))
        self.import_button.setStyleSheet("""
            QPushButton {
                background-color: #5cb85c;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 12px;
                font-size: 10pt;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #449d44;
            }
            QPushButton:pressed {
                background-color: #398439;
            }
        """)
        self.import_button.clicked.connect(self.data_exporter_importer.import_data)
        self.import_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.import_button.setMinimumHeight(35)
        
        # Add access control: only 'alex' can see this button
        if self.logged_in_user.lower() != 'alex':
            self.import_button.hide()
            
        import_layout.addWidget(self.import_button)
        
        # Flotta Excel import button
        self.import_flotta_button = QPushButton("Importa da Excel per Flotta")
        self.import_flotta_button.setIcon(QIcon(resource_path('assets/excel_import_icon.png')))
        self.import_flotta_button.setToolTip("Importa dati da un file Excel per una specifica flotta.")
        self.import_flotta_button.clicked.connect(self.data_exporter_importer.import_flotta_excel)
        
        # Add access control: only 'alex' can see this button
        if self.logged_in_user.lower() != 'alex':
            self.import_flotta_button.hide()
            
        import_layout.addWidget(self.import_flotta_button)
        
        # Add the export button and import section to the button layout
        button_layout.addWidget(self.export_button)
        button_layout.addLayout(import_layout)
        
        main_layout.addLayout(button_layout)
        
        # Add some vertical space
        main_layout.addItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))
        
        # Update footer with import information
        footer_label = QLabel("Seleziona un'opzione di esportazione/importazione e clicca sul relativo pulsante.")
        footer_label.setStyleSheet("color: #666666; font-style: italic;")
        footer_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(footer_label)
        
        self.file_operations_tab.setLayout(main_layout)

    def load_data(self):
        """
        Load data from the database without displaying in a QTableWidget.
        """
        try:
            query = "SELECT * FROM records"
            df = pd.read_sql_query(query, engine)  # or however your engine is set up
            return df
        except Exception as e:
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Errore", f"Errore nel caricamento dei dati: {e}")
            return None

    def closeEvent(self, event):
        """Handle window close event"""
        # Save tab state before closing
        try:
            self.tab_manager.save_tab_state()
        except Exception as e:
            print(f"Error saving tab state: {e}")
            
        # Log the user logout first
        try:
            from config_tab import log_user_logout
            log_user_logout(self.conn, self.logged_in_user)
        except Exception as e:
            print(f"Error logging user logout: {e}")
            
        # Close all child windows first
        for window in self.child_windows:
            try:
                if window and hasattr(window, 'close') and callable(window.close):
                    window.close()
                    print(f"Closed child window: {type(window).__name__}")
            except Exception as e:
                print(f"Error closing child window: {e}")
        
        # Clear the child windows list
        self.child_windows.clear()
            
        # Stop the server if it's running
        if hasattr(self, 'server_control_tab') and hasattr(self.server_control_tab, 'server_running') and self.server_control_tab.server_running:
            self.server_control_tab.stop_server()
         
        # Stop the log thread if it's running
        if hasattr(self, 'server_control_tab') and hasattr(self.server_control_tab, 'log_thread'):
            self.server_control_tab.log_thread.stop()
            
        # Stop backup timer if it exists
        if hasattr(self, 'backup_tab') and hasattr(self.backup_tab, 'backup_timer'):
            try:
                self.backup_tab.backup_timer.stop()
                print("Backup timer stopped.")
            except Exception as e:
                print(f"Error stopping backup timer: {e}")
         
        # Ensure all tabs that might use the database are properly closed
        tabs_to_close = ['stato_lavorazioni_tab', 'stato_lavorazioni_2_tab', 'inserimento_dati_tab', 
                         'flotta_tab', 'ditta_tab', 'flotta_weekly_tab', 'production_tab', 'statistiche2_tab']
        
        for tab_name in tabs_to_close:
            if hasattr(self, tab_name):
                try:
                    tab = getattr(self, tab_name)
                    if hasattr(tab, 'closeEvent'):
                        tab.closeEvent(event)
                    elif hasattr(tab, 'close') and callable(tab.close):
                        tab.close()
                except Exception as e:
                    print(f"Error closing {tab_name}: {e}")
        
        # Close the database connection last, after ensuring all tabs and child windows are closed
        if hasattr(self, 'conn') and self.conn:
            try:
                # Check if connection is already closed
                if hasattr(self.conn, 'closed') and not self.conn.closed:
                    self.conn.close()
                    print("Database connection closed.")
            except Exception as e:
                print(f"Error closing database connection: {e}")
              
        event.accept()

    def toggle_year_range_visibility(self, checked):
        # Show/hide the year range fields based on whether "Estrapola Dati per Flotta" is selected
        for i in range(self.year_range_layout.count()):
            widget = self.year_range_layout.itemAt(i).widget()
            if widget:
                widget.setVisible(checked)

    def toggle_year_range_all_data_visibility(self, checked):
        # Show/hide the year range fields for "Estrapola Tutti Dati"
        for i in range(self.year_range_all_data_layout.count()):
            widget = self.year_range_all_data_layout.itemAt(i).widget()
            if widget:
                widget.setVisible(checked)

    def handle_export(self):
        """Handle the export button click by determining the export option and calling export_data"""
        # The export_data method now reads UI elements directly, so we just call it
        # without parameters
        try:
            print("Calling export_data() with no parameters as the method now reads UI elements directly")
            self.data_exporter_importer.export_data()
        except Exception as e:
            print(f"Error during export: {e}")
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(
                self,
                "Export Error",
                f"An error occurred during export: {str(e)}"
            )

    def init_update_system_tables(self):
        """Initialize database tables required for the update system"""
        try:
            with self.conn.cursor() as cursor:
                # Create application_versions table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS application_versions (
                        version_id SERIAL PRIMARY KEY,
                        version_number VARCHAR(20) NOT NULL UNIQUE,
                        description TEXT,
                        release_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        created_by VARCHAR(100) NOT NULL,
                        is_active BOOLEAN NOT NULL DEFAULT TRUE
                    );
                    
                    CREATE INDEX IF NOT EXISTS idx_application_versions_version_number
                    ON application_versions(version_number);
                """)
                
                # Create application_files table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS application_files (
                        file_id SERIAL PRIMARY KEY,
                        version_id INTEGER NOT NULL REFERENCES application_versions(version_id) ON DELETE CASCADE,
                        file_path VARCHAR(255) NOT NULL,
                        file_content BYTEA NOT NULL,
                        file_size INTEGER NOT NULL,
                        checksum VARCHAR(64) NOT NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(version_id, file_path)
                    );
                    
                    CREATE INDEX IF NOT EXISTS idx_application_files_version_id
                    ON application_files(version_id);
                """)
                
                # Create client_update_status table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS client_update_status (
                        client_id VARCHAR(64) PRIMARY KEY,
                        current_version VARCHAR(20) NOT NULL,
                        status VARCHAR(20) NOT NULL,
                        last_check TIMESTAMP NOT NULL,
                        last_update TIMESTAMP
                    );
                """)
                
                self.conn.commit()
                print("Update system database tables initialized successfully")
        except Exception as e:
            self.conn.rollback()
            print(f"Error initializing update system tables: {e}")

    def setup_file_operations_tab_for_widget(self, widget):
        """Setup file operations tab content for a given widget"""
        self.file_operations_tab = widget
        self.setup_file_operations_tab()
        return widget
    
    def test_database_connection(self):
        """Test if database connection can be established"""
        try:
            import configparser
            import psycopg2
            
            # Load configuration
            config = configparser.ConfigParser()
            config_path = resource_path('config.ini')
            config.read(config_path)
            
            # Extract database connection parameters
            db_name = config['database']['name']
            db_user = config['database']['user']
            db_password = config['database']['password']
            db_host = config['database']['host']
            db_port = config['database']['port']
            
            # Test connection
            test_conn = psycopg2.connect(
                dbname=db_name,
                user=db_user,
                password=db_password,
                host=db_host,
                port=db_port,
                connect_timeout=5  # 5 second timeout
            )
            test_conn.close()
            return True
        except Exception as e:
            print(f"Database connection test failed: {e}")
            return False
    
    def handle_connection_lost(self):
        """Handle database connection loss by showing reconnection dialog"""
        # Prevent multiple connection dialogs from appearing
        if self._connection_dialog_shown:
            return
        
        # Use a timer to prevent rapid-fire connection errors from multiple tabs
        from PyQt5.QtCore import QTimer
        if self._connection_error_timer and self._connection_error_timer.isActive():
            return
        
        self._connection_dialog_shown = True
        
        # Create timer to reset the connection dialog state after 5 seconds if no dialog is shown
        self._connection_error_timer = QTimer()
        self._connection_error_timer.setSingleShot(True)
        self._connection_error_timer.timeout.connect(lambda: setattr(self, '_connection_dialog_shown', False))
        self._connection_error_timer.start(5000)
        
        from PyQt5.QtWidgets import QMessageBox, QPushButton
        
        msg = QMessageBox(self)
        msg.setWindowTitle("Connessione Database Persa")
        msg.setText("La connessione al database è stata persa.")
        msg.setInformativeText("È necessario riconnettersi per continuare.")
        msg.setIcon(QMessageBox.Warning)
        
        # Add custom buttons for reconnection
        reconnect_btn = msg.addButton("Riconnetti", QMessageBox.ActionRole)
        close_btn = msg.addButton("Chiudi", QMessageBox.RejectRole)
        
        # Ensure dialog stays on top
        msg.setModal(True)
        msg.raise_()
        msg.activateWindow()
        
        result = msg.exec_()
        
        if msg.clickedButton() == reconnect_btn:
            # Test if database is available before showing login dialog
            if self.test_database_connection():
                # Database is available, show login dialog for reconnection
                from login_dialog import LoginDialog
                try:
                    login_dialog = LoginDialog()
                    if login_dialog.exec_() == login_dialog.Accepted:
                        # User successfully logged in - this will create a new main window
                        self.close()
                    else:
                        # User canceled login - exit application
                        import sys
                        sys.exit(0)
                except Exception as e:
                    print(f"Error creating login dialog: {e}")
                    # Show administrator contact message if login dialog fails
                    admin_msg = QMessageBox(self)
                    admin_msg.setWindowTitle("Errore Connessione")
                    admin_msg.setText("Non è possibile stabilire la connessione al database.")
                    admin_msg.setInformativeText("Contatta l'amministratore di sistema.")
                    admin_msg.setIcon(QMessageBox.Critical)
                    admin_msg.exec_()
                    import sys
                    sys.exit(0)
            else:
                # Database is not available, show administrator contact message
                admin_msg = QMessageBox(self)
                admin_msg.setWindowTitle("Database Non Disponibile")
                admin_msg.setText("Il database non è attualmente disponibile.")
                admin_msg.setInformativeText("Contatta l'amministratore di sistema.")
                admin_msg.setIcon(QMessageBox.Critical)
                admin_msg.exec_()
                import sys
                sys.exit(0)
        else:
            # User chose to close - exit application
            import sys
            sys.exit(0)

