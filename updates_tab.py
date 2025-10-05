from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, 
    QLabel, QPushButton, QProgressBar, QMessageBox,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QTextEdit, QFileDialog
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QUrl
from PyQt5.QtGui import QFont
from PyQt5.QtNetwork import QNetworkAccessManager, QNetworkRequest, QNetworkReply
import os
import sys
import json
import shutil
import zipfile
import tempfile
import subprocess
from datetime import datetime
import platform
import configparser

# Import the new GitHub version checker
from github_update_checker import GitHubVersionChecker

# Define the application version
APP_VERSION = "1.2.7"  # You should store this in a central config file

# Note: Old VersionChecker class removed - now using GitHubVersionChecker

class UpdateDownloader(QThread):
    """Thread for downloading updates"""
    download_progress = pyqtSignal(int)
    download_complete = pyqtSignal(bool, str)
    
    def __init__(self, download_url, parent=None):
        super().__init__(parent)
        self.download_url = download_url
        self.network_manager = QNetworkAccessManager()
        self.temp_file = None
        
    def run(self):
        try:
            # Create a temporary file to store the download
            self.temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.zip')
            self.temp_file.close()
            
            # Create a network request
            request = QNetworkRequest(QUrl(self.download_url))
            reply = self.network_manager.get(request)
            
            # Connect signals
            reply.downloadProgress.connect(self.update_progress)
            reply.finished.connect(lambda: self.handle_finished(reply))
            
            # Create a temporary event loop
            self.exec_()
        except Exception as e:
            self.download_complete.emit(False, str(e))
    
    def update_progress(self, bytes_received, bytes_total):
        if bytes_total > 0:
            percent = int(bytes_received * 100 / bytes_total)
            self.download_progress.emit(percent)
    
    def handle_finished(self, reply):
        if reply.error() == QNetworkReply.NoError:
            try:
                # Write the data to the temporary file
                with open(self.temp_file.name, 'wb') as f:
                    f.write(reply.readAll().data())
                
                self.download_complete.emit(True, self.temp_file.name)
            except Exception as e:
                self.download_complete.emit(False, f"Error saving download: {str(e)}")
        else:
            self.download_complete.emit(False, f"Download error: {reply.errorString()}")
        
        # Exit the event loop
        self.quit()

class UpdateInstaller(QThread):
    """Thread for installing updates"""
    install_progress = pyqtSignal(int, str)
    install_complete = pyqtSignal(bool, str)
    
    def __init__(self, update_file, app_dir, parent=None):
        super().__init__(parent)
        self.update_file = update_file
        self.app_dir = app_dir
        
    def run(self):
        try:
            # Create a temporary directory for extraction
            temp_dir = tempfile.mkdtemp()
            self.install_progress.emit(10, "Extracting update...")
            
            # Extract the ZIP file
            with zipfile.ZipFile(self.update_file, 'r') as zip_ref:
                zip_ref.extractall(temp_dir)
            
            self.install_progress.emit(30, "Backing up current version...")
            
            # Create a backup of the current version (optional)
            backup_dir = os.path.join(tempfile.gettempdir(), f"app_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            os.makedirs(backup_dir, exist_ok=True)
            
            # Copy important files to backup
            self.copy_directory(self.app_dir, backup_dir, exclude=['.git', '__pycache__', 'database_backups'])
            
            self.install_progress.emit(50, "Installing update...")
            
            # Copy the new files over the existing ones
            self.copy_directory(temp_dir, self.app_dir)
            
            self.install_progress.emit(80, "Cleaning up...")
            
            # Clean up
            os.unlink(self.update_file)
            shutil.rmtree(temp_dir)
            
            self.install_progress.emit(100, "Update completed!")
            self.install_complete.emit(True, backup_dir)
            
        except Exception as e:
            self.install_complete.emit(False, str(e))
    
    def copy_directory(self, src, dst, exclude=None):
        """Copy directory contents recursively, excluding specified directories"""
        if exclude is None:
            exclude = []
            
        for item in os.listdir(src):
            s = os.path.join(src, item)
            d = os.path.join(dst, item)
            
            # Skip excluded directories
            if item in exclude:
                continue
                
            if os.path.isdir(s):
                os.makedirs(d, exist_ok=True)
                self.copy_directory(s, d, exclude)
            else:
                try:
                    shutil.copy2(s, d)
                except Exception as e:
                    print(f"Error copying {s} to {d}: {e}")

class UpdatesTab(QWidget):
    """Tab for checking for and installing updates"""
    def __init__(self, db_conn, current_user, current_role):
        super().__init__()
        self.conn = db_conn
        self.current_user = current_user
        self.current_role = current_role
        
        # Load update configuration
        self.load_config()
        
        # Initialize UI
        self.init_ui()
        
        # Check for updates on startup if enabled
        if self.auto_check:
            self.check_for_updates()
    
    def load_config(self):
        """Load update configuration from the main config file"""
        try:
            config = configparser.ConfigParser()
            
            # Read main config.ini file
            if not os.path.exists('config.ini'):
                # Create basic config if it doesn't exist
                config['updates'] = {
                    'update_server': 'https://api.github.com/repos/ketoprofen/Torquebyte-releases/releases',
                    'github_repo': 'ketoprofen/Torquebyte-releases',
                    'include_prereleases': 'true',
                    'auto_update': 'true',
                    'check_interval_minutes': '30',
                    'backup_before_update': 'true',
                    'backup_dir': 'backups',
                    'last_check': '0'
                }
                with open('config.ini', 'w') as f:
                    config.write(f)
            else:
                config.read('config.ini')
            
            # Load GitHub-specific settings
            self.update_server = config.get('updates', 'update_server', fallback='https://api.github.com/repos/ketoprofen/Torquebyte-releases/releases')
            self.github_repo = config.get('updates', 'github_repo', fallback='ketoprofen/Torquebyte-releases')
            self.include_prereleases = config.getboolean('updates', 'include_prereleases', fallback=True)
            self.auto_check = config.getboolean('updates', 'auto_update', fallback=True)
            self.check_interval = config.getint('updates', 'check_interval_minutes', fallback=30)
            self.backup_before_update = config.getboolean('updates', 'backup_before_update', fallback=True)
            self.backup_dir = config.get('updates', 'backup_dir', fallback='backups')
            self.last_check = config.getint('updates', 'last_check', fallback=0)
            
            # Get current version from application section
            self.current_version = config.get('application', 'version', fallback=APP_VERSION)
            
            # Get the application directory
            if getattr(sys, 'frozen', False):
                # We are running in a bundle
                self.app_dir = os.path.dirname(sys.executable)
            else:
                # We are running in a normal Python environment
                self.app_dir = os.path.dirname(os.path.abspath(__file__))
                
        except Exception as e:
            print(f"Error loading update configuration: {e}")
            # Set defaults
            self.update_server = 'https://api.github.com/repos/ketoprofen/Torquebyte-releases/releases'
            self.github_repo = 'ketoprofen/Torquebyte-releases'
            self.include_prereleases = True
            self.auto_check = True
            self.check_interval = 30
            self.backup_before_update = True
            self.backup_dir = 'backups'
            self.last_check = 0
            self.current_version = APP_VERSION
            self.app_dir = os.path.dirname(os.path.abspath(__file__))
    
    def save_config(self):
        """Save update configuration to the main config file"""
        try:
            config = configparser.ConfigParser()
            config.read('config.ini')
            
            # Update the updates section
            if 'updates' not in config:
                config['updates'] = {}
            
            config['updates']['update_server'] = self.update_server
            config['updates']['github_repo'] = self.github_repo
            config['updates']['include_prereleases'] = str(self.include_prereleases).lower()
            config['updates']['auto_update'] = str(self.auto_check).lower()
            config['updates']['check_interval_minutes'] = str(self.check_interval)
            config['updates']['backup_before_update'] = str(self.backup_before_update).lower()
            config['updates']['backup_dir'] = self.backup_dir
            config['updates']['last_check'] = str(int(datetime.now().timestamp()))
            
            # Update the application version
            if 'application' not in config:
                config['application'] = {}
            config['application']['version'] = self.current_version
            
            with open('config.ini', 'w') as f:
                config.write(f)
        except Exception as e:
            print(f"Error saving update configuration: {e}")
    
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(20)
        
        # Version Information Group
        version_group = QGroupBox("Current Version")
        version_group.setStyleSheet("""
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
        
        version_layout = QVBoxLayout()
        
        # Version info
        version_info_layout = QHBoxLayout()
        version_label = QLabel("Installed Version:")
        version_label.setStyleSheet("font-weight: bold; color: #333333;")
        self.version_value = QLabel(self.current_version)
        self.version_value.setStyleSheet("color: #333333;")
        
        system_label = QLabel("System:")
        system_label.setStyleSheet("font-weight: bold; color: #333333;")
        system_value = QLabel(f"{platform.system()} {platform.release()}")
        system_value.setStyleSheet("color: #333333;")
        
        version_info_layout.addWidget(version_label)
        version_info_layout.addWidget(self.version_value)
        version_info_layout.addStretch()
        version_info_layout.addWidget(system_label)
        version_info_layout.addWidget(system_value)
        
        # Check for updates button
        check_updates_layout = QHBoxLayout()
        self.check_updates_button = QPushButton("Check for Updates")
        self.check_updates_button.setStyleSheet("""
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
        self.check_updates_button.clicked.connect(self.check_for_updates)
        check_updates_layout.addWidget(self.check_updates_button)
        check_updates_layout.addStretch()
        
        # Update status
        self.update_status = QLabel("No updates found")
        self.update_status.setStyleSheet("color: #666666; font-style: italic;")
        
        version_layout.addLayout(version_info_layout)
        version_layout.addLayout(check_updates_layout)
        version_layout.addWidget(self.update_status)
        version_group.setLayout(version_layout)
        
        # Update Details Group
        update_details_group = QGroupBox("Update Details")
        update_details_group.setStyleSheet("""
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
        
        update_details_layout = QVBoxLayout()
        
        # Version info for the latest update
        latest_version_layout = QHBoxLayout()
        latest_version_label = QLabel("Latest Version:")
        latest_version_label.setStyleSheet("font-weight: bold; color: #333333;")
        self.latest_version_value = QLabel("Unknown")
        self.latest_version_value.setStyleSheet("color: #333333;")
        
        latest_version_layout.addWidget(latest_version_label)
        latest_version_layout.addWidget(self.latest_version_value)
        latest_version_layout.addStretch()
        
        # Release notes
        release_notes_label = QLabel("Release Notes:")
        release_notes_label.setStyleSheet("font-weight: bold; color: #333333;")
        
        self.release_notes_text = QTextEdit()
        self.release_notes_text.setReadOnly(True)
        self.release_notes_text.setStyleSheet("""
            QTextEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                background-color: #f9f9f9;
                color: #333333;
                font-family: Arial, sans-serif;
            }
        """)
        self.release_notes_text.setMaximumHeight(150)
        
        # Install update button
        self.install_button = QPushButton("Download and Install Update")
        self.install_button.setStyleSheet("""
            QPushButton {
                background-color: #5cb85c;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 15px;
                font-weight: bold;
                min-width: 200px;
            }
            QPushButton:hover {
                background-color: #4cae4c;
            }
            QPushButton:pressed {
                background-color: #3d8b3d;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.install_button.clicked.connect(self.download_update)
        self.install_button.setEnabled(False)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(False)
        
        # Progress label
        self.progress_label = QLabel("")
        self.progress_label.setVisible(False)
        
        update_details_layout.addLayout(latest_version_layout)
        update_details_layout.addWidget(release_notes_label)
        update_details_layout.addWidget(self.release_notes_text)
        update_details_layout.addWidget(self.install_button)
        update_details_layout.addWidget(self.progress_bar)
        update_details_layout.addWidget(self.progress_label)
        update_details_group.setLayout(update_details_layout)
        
        # Update History Group
        history_group = QGroupBox("Update History")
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
        
        # Update history table
        self.history_table = QTableWidget()
        self.history_table.setStyleSheet("""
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
        self.history_table.setColumnCount(3)
        self.history_table.setHorizontalHeaderLabels(['Date', 'Version', 'Notes'])
        self.history_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.history_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        
        # Populate with dummy data (this would be loaded from a real update history)
        self.history_table.setRowCount(1)
        self.history_table.setItem(0, 0, QTableWidgetItem(datetime.now().strftime('%Y-%m-%d')))
        self.history_table.setItem(0, 1, QTableWidgetItem(self.current_version))
        self.history_table.setItem(0, 2, QTableWidgetItem("Initial version"))
        
        history_layout.addWidget(self.history_table)
        history_group.setLayout(history_layout)
        
        # Add all groups to main layout
        layout.addWidget(version_group)
        layout.addWidget(update_details_group)
        layout.addWidget(history_group)
        
        # Set main layout
        self.setLayout(layout)
        
        # Store important variables
        self.latest_version = None
        self.download_url = None
        self.update_file_path = None
    
    def check_for_updates(self):
        """Check for updates using GitHub API"""
        self.update_status.setText("Checking for updates...")
        self.check_updates_button.setEnabled(False)
        
        # Create a GitHub version checker thread
        self.version_checker = GitHubVersionChecker('config.ini', self.current_version)
        self.version_checker.version_checked.connect(self.handle_version_check)
        self.version_checker.start()
        
        # Update last check time
        self.save_config()
    
    def handle_version_check(self, has_update, latest_version, download_url, release_notes):
        """Handle version check result"""
        self.check_updates_button.setEnabled(True)
        
        if has_update:
            self.update_status.setText(f"Update available: version {latest_version}")
            self.update_status.setStyleSheet("color: #5cb85c; font-weight: bold;")
            self.latest_version_value.setText(latest_version)
            self.release_notes_text.setText(release_notes)
            self.install_button.setEnabled(True)
            
            # Store important variables
            self.latest_version = latest_version
            self.download_url = download_url
            
            # Add to update history
            try:
                from config_tab import add_log_entry
                add_log_entry(
                    self.conn, 
                    self.current_user, 
                    "Update Check", 
                    f"Update found: version {latest_version}"
                )
            except Exception as e:
                print(f"Error logging update check: {e}")
        else:
            if latest_version:  # Success but no updates
                self.update_status.setText("Your application is up to date.")
                self.update_status.setStyleSheet("color: #666666; font-style: italic;")
                self.latest_version_value.setText(self.current_version)
                self.release_notes_text.clear()
                self.install_button.setEnabled(False)
            else:  # Error
                self.update_status.setText(f"Error checking for updates: {release_notes}")
                self.update_status.setStyleSheet("color: #ff4d4d; font-weight: bold;")
                self.latest_version_value.setText("Unknown")
                self.release_notes_text.clear()
                self.install_button.setEnabled(False)
    
    def download_update(self):
        """Download the update"""
        if not self.download_url:
            QMessageBox.warning(self, "Download Error", "No download URL available.")
            return
        
        # Show progress bar
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self.progress_label.setText("Downloading update...")
        self.progress_label.setVisible(True)
        self.install_button.setEnabled(False)
        
        # Create a download thread
        self.downloader = UpdateDownloader(self.download_url)
        self.downloader.download_progress.connect(self.progress_bar.setValue)
        self.downloader.download_complete.connect(self.handle_download_complete)
        self.downloader.start()
    
    def handle_download_complete(self, success, file_path):
        """Handle download completion"""
        if success:
            self.progress_label.setText("Download complete. Installing update...")
            self.update_file_path = file_path
            
            # Start the installation
            self.install_update()
        else:
            self.progress_bar.setVisible(False)
            self.progress_label.setVisible(False)
            self.install_button.setEnabled(True)
            QMessageBox.warning(self, "Download Error", f"Failed to download update: {file_path}")
    
    def install_update(self):
        """Install the update"""
        if not self.update_file_path:
            QMessageBox.warning(self, "Installation Error", "No update file available.")
            return
        
        # Create an installer thread
        self.installer = UpdateInstaller(self.update_file_path, self.app_dir)
        self.installer.install_progress.connect(self.handle_install_progress)
        self.installer.install_complete.connect(self.handle_install_complete)
        self.installer.start()
    
    def handle_install_progress(self, progress, message):
        """Handle installation progress"""
        self.progress_bar.setValue(progress)
        self.progress_label.setText(message)
    
    def handle_install_complete(self, success, message):
        """Handle installation completion"""
        self.progress_bar.setVisible(False)
        self.progress_label.setVisible(False)
        
        if success:
            # Update was successful
            # Update the current version
            self.current_version = self.latest_version
            self.version_value.setText(self.current_version)
            
            # Update the configuration
            self.save_config()
            
            # Log the update
            try:
                from config_tab import add_log_entry
                add_log_entry(
                    self.conn, 
                    self.current_user, 
                    "Update Installed", 
                    f"Updated to version {self.current_version}"
                )
            except Exception as e:
                print(f"Error logging update installation: {e}")
            
            # Add to update history
            row_position = self.history_table.rowCount()
            self.history_table.insertRow(row_position)
            self.history_table.setItem(row_position, 0, QTableWidgetItem(datetime.now().strftime('%Y-%m-%d')))
            self.history_table.setItem(row_position, 1, QTableWidgetItem(self.current_version))
            self.history_table.setItem(row_position, 2, QTableWidgetItem(self.release_notes_text.toPlainText()))
            
            # Ask to restart
            reply = QMessageBox.question(
                self, 
                'Update Complete',
                'The update has been installed successfully. You need to restart the application for the changes to take effect. Restart now?',
                QMessageBox.Yes | QMessageBox.No, 
                QMessageBox.Yes
            )
            
            if reply == QMessageBox.Yes:
                # Restart the application
                self.restart_application()
        else:
            # Update failed
            QMessageBox.critical(self, "Installation Error", f"Failed to install update: {message}")
            self.install_button.setEnabled(True)
    
    def restart_application(self):
        """Restart the application"""
        try:
            # Get the current executable path
            if getattr(sys, 'frozen', False):
                # We are running in a bundle
                executable = sys.executable
            else:
                # We are running in a normal Python environment
                executable = sys.executable
                script = os.path.abspath(sys.argv[0])
                
            # Restart the application
            if getattr(sys, 'frozen', False):
                # Frozen app restart
                subprocess.Popen([executable])
            else:
                # Script restart
                subprocess.Popen([executable, script])
                
            # Exit the current instance
            sys.exit(0)
        except Exception as e:
            QMessageBox.warning(self, "Restart Error", f"Failed to restart application: {str(e)}") 