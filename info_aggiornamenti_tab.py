#!/usr/bin/env python3
"""
Info e Aggiornamenti Tab for TorqueByte
Italian-language interface for application information and updates
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, 
    QLabel, QPushButton, QProgressBar, QMessageBox,
    QTextEdit, QFrame, QSpacerItem, QSizePolicy,
    QScrollArea, QGridLayout
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QPixmap, QIcon
import os
import sys
import json
import configparser
from datetime import datetime, timedelta
import platform
import subprocess

# Import our GitHub version checker
from github_update_checker import GitHubVersionChecker

class InfoAggiornamenti(QWidget):
    """Tab for application information and updates"""
    
    # Signals
    update_check_completed = pyqtSignal(bool, str, str, str)  # has_update, version, url, notes
    
    def __init__(self, db_conn=None, current_user=None, current_role=None):
        super().__init__()
        self.db_conn = db_conn
        self.current_user = current_user
        self.current_role = current_role
        
        # Update-related variables
        self.version_checker = None
        self.latest_version = None
        self.download_url = None
        self.release_notes = None
        self.update_available = False
        
        # Load configuration
        self.load_config()
        
        # Set up the UI
        self.init_ui()
        
        # Check for updates automatically on startup (after 3 seconds)
        QTimer.singleShot(3000, self.auto_check_updates)
    
    def load_config(self):
        """Load configuration from config.ini"""
        try:
            config = configparser.ConfigParser()
            config.read('config.ini')
            
            # Application info
            self.app_name = "TorqueByte"
            self.current_version = "1.2.7"
            self.build_date = config.get('application', 'build_date', fallback='2024-01-01')
            
            # Update settings
            self.github_repo = config.get('updates', 'github_repo', fallback='ketoprofen/Torquebyte-releases')
            self.auto_check = config.getboolean('updates', 'auto_update', fallback=True)
            self.check_interval_minutes = config.getint('updates', 'check_interval_minutes', fallback=30)
            self.include_prereleases = config.getboolean('updates', 'include_prereleases', fallback=True)
            
            # Last check time
            self.last_check = config.getint('updates', 'last_check', fallback=0)
            
        except Exception as e:
            print(f"Errore nel caricamento della configurazione: {e}")
            # Set defaults
            self.app_name = "TorqueByte"
            self.current_version = "1.2.7"
            self.build_date = "2024-01-01"
            self.github_repo = "ketoprofen/Torquebyte-releases"
            self.auto_check = True
            self.check_interval_minutes = 30
            self.include_prereleases = True
            self.last_check = 0
    
    def save_config(self):
        """Save configuration back to config.ini"""
        try:
            config = configparser.ConfigParser()
            config.read('config.ini')
            
            # Update the last check time
            if 'updates' not in config:
                config['updates'] = {}
            
            config['updates']['last_check'] = str(self.last_check)
            
            with open('config.ini', 'w') as f:
                config.write(f)
                
        except Exception as e:
            print(f"Errore nel salvataggio della configurazione: {e}")
    
    def init_ui(self):
        """Initialize the user interface"""
        # Main layout with scroll area
        main_layout = QVBoxLayout()
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        # Create scroll area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setStyleSheet("background-color: #f5f5f5;")
        
        # Main content widget
        content_widget = QWidget()
        content_layout = QVBoxLayout()
        content_layout.setSpacing(20)
        content_layout.setContentsMargins(20, 20, 20, 20)
        
        # Application Info Section
        info_group = self.create_info_section()
        content_layout.addWidget(info_group)
        
        # Changelog Section
        changelog_group = self.create_changelog_section()
        content_layout.addWidget(changelog_group)
        
        # Updates Section
        updates_group = self.create_updates_section()
        content_layout.addWidget(updates_group)
        
        # System Info Section
        system_group = self.create_system_section()
        content_layout.addWidget(system_group)
        
        # Add stretch at the bottom
        content_layout.addStretch()
        
        content_widget.setLayout(content_layout)
        scroll_area.setWidget(content_widget)
        
        main_layout.addWidget(scroll_area)
        self.setLayout(main_layout)
    
    def create_info_section(self):
        """Create the application information section"""
        group = QGroupBox("Informazioni Applicazione")
        group.setStyleSheet(self.get_group_style())
        
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # App title and version
        title_layout = QHBoxLayout()
        
        # App icon (if available)
        try:
            if os.path.exists('logo_2.ico'):
                icon_label = QLabel()
                pixmap = QPixmap('logo_2.ico')
                if not pixmap.isNull():
                    icon_label.setPixmap(pixmap.scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                    title_layout.addWidget(icon_label)
        except:
            pass
        
        # App name and version
        app_info_layout = QVBoxLayout()
        
        app_name_label = QLabel(self.app_name)
        app_name_label.setStyleSheet("font-size: 24px; font-weight: bold; color: #2c3e50;")
        
        version_label = QLabel(f"Versione {self.current_version}")
        version_label.setStyleSheet("font-size: 16px; color: #7f8c8d; margin-bottom: 10px;")
        
        app_info_layout.addWidget(app_name_label)
        app_info_layout.addWidget(version_label)
        
        title_layout.addLayout(app_info_layout)
        title_layout.addStretch()
        
        layout.addLayout(title_layout)
        
        # Separator line
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color: #bdc3c7;")
        layout.addWidget(line)
        
        # Additional info grid
        info_grid = QGridLayout()
        info_grid.setSpacing(10)
        
        # Build date
        info_grid.addWidget(QLabel("Data Build:"), 0, 0)
        build_date_label = QLabel(self.build_date)
        build_date_label.setStyleSheet("font-weight: bold;")
        info_grid.addWidget(build_date_label, 0, 1)
        
        # Repository
        info_grid.addWidget(QLabel("Repository:"), 1, 0)
        repo_label = QLabel(self.github_repo)
        repo_label.setStyleSheet("font-weight: bold; color: #3498db;")
        info_grid.addWidget(repo_label, 1, 1)
        
        # Last update check
        info_grid.addWidget(QLabel("Ultimo Controllo:"), 2, 0)
        self.last_check_label = QLabel(self.format_last_check_time())
        self.last_check_label.setStyleSheet("font-weight: bold;")
        info_grid.addWidget(self.last_check_label, 2, 1)
        
        layout.addLayout(info_grid)
        
        group.setLayout(layout)
        return group
    
    def create_changelog_section(self):
        """Create the changelog section"""
        group = QGroupBox("Changelog")
        group.setStyleSheet(self.get_group_style())
        
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # Changelog text
        changelog_text = QTextEdit()
        changelog_text.setReadOnly(True)
        changelog_text.setMaximumHeight(200)
        changelog_text.setStyleSheet("""
            QTextEdit {
                border: none;
                background-color: #f8f9fa;
                color: #2c3e50;
                font-family: Arial, sans-serif;
                border-radius: 4px;
                padding: 8px;
            }
        """)
        
        # Load changelog from file
        try:
            with open('changelog.txt', 'r', encoding='utf-8') as f:
                changelog_content = f.read()
                changelog_text.setPlainText(changelog_content)
        except FileNotFoundError:
            changelog_text.setPlainText("Nessun changelog disponibile.")
        except Exception as e:
            changelog_text.setPlainText(f"Errore nel caricamento del changelog: {e}")
        
        layout.addWidget(changelog_text)
        
        group.setLayout(layout)
        return group
    
    def create_updates_section(self):
        """Create the updates section"""
        group = QGroupBox("Aggiornamenti")
        group.setStyleSheet(self.get_group_style())
        
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # Status area
        self.status_frame = QFrame()
        self.status_frame.setStyleSheet("""
            QFrame {
                background-color: #ecf0f1;
                border: 1px solid #bdc3c7;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        
        status_layout = QVBoxLayout()
        
        # Status icon and text
        status_header_layout = QHBoxLayout()
        
        self.status_icon = QLabel("ℹ️")
        self.status_icon.setStyleSheet("font-size: 24px;")
        
        self.status_text = QLabel("Pronto per controllare gli aggiornamenti")
        self.status_text.setStyleSheet("font-size: 16px; font-weight: bold; color: #2c3e50;")
        
        status_header_layout.addWidget(self.status_icon)
        status_header_layout.addWidget(self.status_text)
        status_header_layout.addStretch()
        
        status_layout.addLayout(status_header_layout)
        
        # Status details
        self.status_details = QLabel("Clicca 'Controlla Aggiornamenti' per verificare se sono disponibili nuove versioni.")
        self.status_details.setStyleSheet("color: #7f8c8d; margin-top: 5px;")
        self.status_details.setWordWrap(True)
        
        status_layout.addWidget(self.status_details)
        
        self.status_frame.setLayout(status_layout)
        layout.addWidget(self.status_frame)
        
        # Progress bar (hidden initially)
        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                background-color: #ecf0f1;
                text-align: center;
                height: 25px;
            }
            QProgressBar::chunk {
                background-color: #3498db;
                border-radius: 3px;
            }
        """)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Release notes area (hidden initially)
        self.release_notes_frame = QFrame()
        self.release_notes_frame.setStyleSheet("""
            QFrame {
                background-color: #ffffff;
                border: 1px solid #3498db;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        
        notes_layout = QVBoxLayout()
        
        notes_title = QLabel("Note di Rilascio:")
        notes_title.setStyleSheet("font-weight: bold; color: #2c3e50; margin-bottom: 10px;")
        notes_layout.addWidget(notes_title)
        
        self.release_notes_text = QTextEdit()
        self.release_notes_text.setReadOnly(True)
        self.release_notes_text.setMaximumHeight(150)
        self.release_notes_text.setStyleSheet("""
            QTextEdit {
                border: none;
                background-color: #f8f9fa;
                color: #2c3e50;
                font-family: Arial, sans-serif;
                border-radius: 4px;
                padding: 8px;
            }
        """)
        notes_layout.addWidget(self.release_notes_text)
        
        self.release_notes_frame.setLayout(notes_layout)
        self.release_notes_frame.setVisible(False)
        layout.addWidget(self.release_notes_frame)
        
        # Buttons
        buttons_layout = QHBoxLayout()
        
        # Check for updates button
        self.check_button = QPushButton("🔍 Controlla Aggiornamenti")
        self.check_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 12px 20px;
                font-size: 14px;
                font-weight: bold;
                min-width: 180px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:pressed {
                background-color: #21618c;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
            }
        """)
        self.check_button.clicked.connect(self.check_for_updates)
        
        # Update actions (hidden initially)
        self.accept_button = QPushButton("✅ Installa Aggiornamento")
        self.accept_button.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 12px 20px;
                font-size: 14px;
                font-weight: bold;
                min-width: 180px;
            }
            QPushButton:hover {
                background-color: #229954;
            }
            QPushButton:pressed {
                background-color: #1e8449;
            }
        """)
        self.accept_button.clicked.connect(self.accept_update)
        self.accept_button.setVisible(False)
        
        self.postpone_button = QPushButton("⏰ Rimanda")
        self.postpone_button.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 12px 20px;
                font-size: 14px;
                font-weight: bold;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #e67e22;
            }
            QPushButton:pressed {
                background-color: #d35400;
            }
        """)
        self.postpone_button.clicked.connect(self.postpone_update)
        self.postpone_button.setVisible(False)
        
        buttons_layout.addWidget(self.check_button)
        buttons_layout.addWidget(self.accept_button)
        buttons_layout.addWidget(self.postpone_button)
        buttons_layout.addStretch()
        
        layout.addLayout(buttons_layout)
        
        group.setLayout(layout)
        return group
    
    def create_system_section(self):
        """Create the system information section"""
        group = QGroupBox("Informazioni Sistema")
        group.setStyleSheet(self.get_group_style())
        
        layout = QGridLayout()
        layout.setSpacing(10)
        
        # System info
        system_info = [
            ("Sistema Operativo:", f"{platform.system()} {platform.release()}"),
            ("Architettura:", platform.machine()),
            ("Processore:", platform.processor() or "Non disponibile"),
            ("Python:", f"{platform.python_version()}"),
        ]
        
        for i, (label, value) in enumerate(system_info):
            label_widget = QLabel(label)
            label_widget.setStyleSheet("font-weight: bold; color: #2c3e50;")
            
            value_widget = QLabel(value)
            value_widget.setStyleSheet("color: #7f8c8d;")
            
            layout.addWidget(label_widget, i, 0)
            layout.addWidget(value_widget, i, 1)
        
        group.setLayout(layout)
        return group
    
    def get_group_style(self):
        """Get the standard group box style"""
        return """
            QGroupBox {
                font-weight: bold;
                font-size: 14px;
                color: #2c3e50;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                margin-top: 12px;
                padding: 15px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 8px;
                background-color: white;
            }
        """
    
    def format_last_check_time(self):
        """Format the last check time for display"""
        if self.last_check == 0:
            return "Mai"
        
        try:
            last_check_dt = datetime.fromtimestamp(self.last_check)
            now = datetime.now()
            
            # Calculate time difference
            diff = now - last_check_dt
            
            if diff.total_seconds() < 60:
                return "Adesso"
            elif diff.total_seconds() < 3600:
                minutes = int(diff.total_seconds() / 60)
                return f"{minutes} minuti fa"
            elif diff.total_seconds() < 86400:
                hours = int(diff.total_seconds() / 3600)
                return f"{hours} ore fa"
            else:
                days = int(diff.total_seconds() / 86400)
                return f"{days} giorni fa"
                
        except:
            return "Sconosciuto"
    
    def auto_check_updates(self):
        """Automatically check for updates if enabled and enough time has passed"""
        if not self.auto_check:
            return
        
        # Check if enough time has passed since last check
        if self.last_check > 0:
            last_check_dt = datetime.fromtimestamp(self.last_check)
            now = datetime.now()
            time_diff = now - last_check_dt
            
            # Convert minutes to seconds for comparison
            interval_seconds = self.check_interval_minutes * 60
            
            if time_diff.total_seconds() < interval_seconds:
                # Not enough time has passed
                return
        
        # Perform automatic check
        self.check_for_updates(automatic=True)
    
    def check_for_updates(self, automatic=False):
        """Check for updates"""
        if not automatic:
            self.status_icon.setText("🔍")
            self.status_text.setText("Controllo aggiornamenti in corso...")
            self.status_details.setText("Connessione al repository GitHub...")
        
        self.check_button.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        
        # Hide update buttons if visible
        self.accept_button.setVisible(False)
        self.postpone_button.setVisible(False)
        self.release_notes_frame.setVisible(False)
        
        # Create version checker with database config
        from database_config import get_db_config
        db_config = get_db_config()
        self.version_checker = GitHubVersionChecker(db_config, self.current_version)
        self.version_checker.version_checked.connect(self.on_update_check_completed)
        self.version_checker.start()
        
        # Update last check time
        self.last_check = int(datetime.now().timestamp())
        self.save_config()
        self.last_check_label.setText(self.format_last_check_time())
    
    def on_update_check_completed(self, has_update, latest_version, download_url, release_notes):
        """Handle update check completion"""
        self.check_button.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        self.update_available = has_update
        self.latest_version = latest_version
        self.download_url = download_url
        self.release_notes = release_notes
        
        if has_update:
            # Update available
            self.status_icon.setText("🆕")
            self.status_text.setText(f"Aggiornamento disponibile: v{latest_version}")
            self.status_details.setText("È disponibile una nuova versione dell'applicazione. Vuoi installarla ora?")
            
            # Change status frame style to highlight update
            self.status_frame.setStyleSheet("""
                QFrame {
                    background-color: #d5f4e6;
                    border: 2px solid #27ae60;
                    border-radius: 8px;
                    padding: 15px;
                }
            """)
            
            # Show release notes
            self.release_notes_text.setPlainText(release_notes)
            self.release_notes_frame.setVisible(True)
            
            # Show update action buttons
            self.accept_button.setVisible(True)
            self.postpone_button.setVisible(True)
            
        else:
            # No update available
            self.status_icon.setText("✅")
            self.status_text.setText("L'applicazione è aggiornata")
            self.status_details.setText(f"Stai utilizzando la versione più recente (v{self.current_version}).")
            
            # Reset status frame style
            self.status_frame.setStyleSheet("""
                QFrame {
                    background-color: #ecf0f1;
                    border: 1px solid #bdc3c7;
                    border-radius: 8px;
                    padding: 15px;
                }
            """)
        
        # Update last check time display
        self.last_check_label.setText(self.format_last_check_time())
        
        # Emit signal for other components
        self.update_check_completed.emit(has_update, latest_version, download_url, release_notes)
    
    def accept_update(self):
        """User accepted the update"""
        reply = QMessageBox.question(
            self,
            'Conferma Aggiornamento',
            f'Vuoi davvero aggiornare alla versione {self.latest_version}?\n\n'
            'L\'applicazione verrà chiusa e riaperta dopo l\'aggiornamento.',
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        
        if reply == QMessageBox.Yes:
            self.start_update_process()
    
    def postpone_update(self):
        """User postponed the update"""
        # Reset UI to normal state
        self.status_icon.setText("⏰")
        self.status_text.setText("Aggiornamento rimandato")
        self.status_details.setText("L'aggiornamento è stato rimandato. Puoi controllare nuovamente in seguito.")
        
        # Reset status frame style
        self.status_frame.setStyleSheet("""
            QFrame {
                background-color: #ecf0f1;
                border: 1px solid #bdc3c7;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        
        # Hide update buttons and release notes
        self.accept_button.setVisible(False)
        self.postpone_button.setVisible(False)
        self.release_notes_frame.setVisible(False)
        
        # Show notification
        QMessageBox.information(
            self,
            'Aggiornamento Rimandato',
            'L\'aggiornamento è stato rimandato.\n\n'
            'Puoi controllare nuovamente gli aggiornamenti in qualsiasi momento.'
        )
    
    def start_update_process(self):
        """Start the update download and installation process"""
        # This would integrate with the existing UpdateDownloader and UpdateInstaller
        # For now, we'll show a placeholder message
        
        self.status_icon.setText("⬇️")
        self.status_text.setText("Download in corso...")
        self.status_details.setText(f"Scaricamento della versione {self.latest_version} da GitHub...")
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        
        # Hide update buttons
        self.accept_button.setVisible(False)
        self.postpone_button.setVisible(False)
        
        # Here you would integrate with the UpdateDownloader from updates_tab.py
        # For demonstration, we'll simulate the process
        QMessageBox.information(
            self,
            'Aggiornamento',
            f'Il download della versione {self.latest_version} inizierà ora.\n\n'
            f'URL: {self.download_url}\n\n'
            'Questa funzione verrà completata nell\'integrazione finale.'
        )
        
        # Reset UI
        self.progress_bar.setVisible(False)
        self.postpone_update()  # Reset to postponed state for now 