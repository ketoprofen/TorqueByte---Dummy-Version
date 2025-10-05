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


class StatisticheWindow(QMainWindow):
    """Statistiche window with Statistiche and Statistiche 2 tabs"""
    
    def __init__(self, db_conn, current_user, current_role):
        super().__init__()
        self.conn = db_conn
        self.current_user = current_user
        self.current_role = current_role
        
        # Window setup
        self.setWindowTitle("📊 Statistiche - TorqueByte")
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
        
        self.init_ui()
    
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
        self.create_statistiche_tab()
        self.create_statistiche2_tab()
        
        main_layout.addWidget(self.tab_widget)
        
        # Status bar
        self.statusBar().showMessage(f"Statistiche - Connesso come {self.current_user} ({self.current_role})")
    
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
        title_label = QLabel("📊 Statistiche e Analisi Dati")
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
        subtitle_label = QLabel("Analisi Dati e Reportistica Avanzata")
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
    
    def create_statistiche_tab(self):
        """Create the first statistiche tab"""
        statistiche_tab = QWidget()
        layout = QVBoxLayout(statistiche_tab)
        layout.setSpacing(10)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Import and create the statistiche tab
        try:
            from statistiche import StatisticheTab
            self.statistiche_control = StatisticheTab(self.conn)
            layout.addWidget(self.statistiche_control)
        except Exception as e:
            error_label = QLabel(f"Errore nel caricamento Statistiche: {str(e)}")
            error_label.setStyleSheet("color: red; font-size: 12pt; padding: 20px;")
            error_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(error_label)
        
        self.tab_widget.addTab(statistiche_tab, "📊 Statistiche")
    
    def create_statistiche2_tab(self):
        """Create the second statistiche tab"""
        statistiche2_tab = QWidget()
        layout = QVBoxLayout(statistiche2_tab)
        layout.setSpacing(10)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Import and create the statistiche2 tab
        try:
            from statistiche2 import Statistiche2Tab
            self.statistiche2_control = Statistiche2Tab(self.conn)
            layout.addWidget(self.statistiche2_control)
        except Exception as e:
            error_label = QLabel(f"Errore nel caricamento Statistiche 2: {str(e)}")
            error_label.setStyleSheet("color: red; font-size: 12pt; padding: 20px;")
            error_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(error_label)
        
        self.tab_widget.addTab(statistiche2_tab, "📈 Statistiche 2")
            
    def closeEvent(self, event):
        """Handle window close event"""
        event.accept()


if __name__ == "__main__":
    # This is for testing purposes
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    
    # Mock database connection for testing
    window = StatisticheWindow(None, "test_user", "admin")
    window.show()
    
    sys.exit(app.exec_())