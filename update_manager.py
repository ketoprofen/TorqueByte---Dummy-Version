#!/usr/bin/env python3
"""
TorqueByte Update Manager
GUI interface for auto-update functionality
"""

import os
import sys
import json
import threading
from datetime import datetime
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel, 
    QPushButton, QProgressBar, QMessageBox, QTextEdit,
    QCheckBox, QSpinBox, QComboBox, QFrame
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QIcon

try:
    from auto_updater import AutoUpdater, check_and_update
except ImportError:
    AutoUpdater = None
    check_and_update = None

class UpdateWorker(QThread):
    """Worker thread for update operations"""
    progress_updated = pyqtSignal(int, str)
    update_completed = pyqtSignal(bool, str)
    
    def __init__(self, operation, *args):
        super().__init__()
        self.operation = operation
        self.args = args
        
    def run(self):
        try:
            if self.operation == 'check':
                self.check_for_updates()
            elif self.operation == 'download_install':
                self.download_and_install()
        except Exception as e:
            self.update_completed.emit(False, str(e))
    
    def check_for_updates(self):
        """Check for available updates"""
        if not AutoUpdater:
            self.update_completed.emit(False, "Auto-updater not available")
            return
        
        updater = AutoUpdater()
        self.progress_updated.emit(10, "Checking for updates...")
        
        version_data = updater.check_for_updates()
        if version_data:
            current_version = updater.get_current_version()
            new_version = version_data.get('version')
            size = version_data.get('size_mb', 0)
            
            message = f"Update available!\n\nCurrent: {current_version}\nNew: {new_version}\nSize: {size} MB"
            self.update_completed.emit(True, message)
        else:
            self.update_completed.emit(True, "No updates available")
    
    def download_and_install(self):
        """Download and install updates"""
        if not check_and_update:
            self.update_completed.emit(False, "Auto-updater not available")
            return
        
        def progress_callback(percent, message=""):
            self.progress_updated.emit(percent, message)
        
        def completion_callback(success, message):
            self.update_completed.emit(success, message)
        
        # This will handle the full update process
        check_and_update(
            silent=False,
            progress_callback=progress_callback,
            completion_callback=completion_callback
        )

class UpdateSettingsWidget(QWidget):
    """Widget for update settings configuration"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.init_ui()
        self.load_settings()
    
    def init_ui(self):
        """Initialize the UI"""
        layout = QVBoxLayout()
        
        # Auto-update settings group
        settings_group = QGroupBox("Auto-Update Settings")
        settings_layout = QVBoxLayout()
        
        # Enable auto-updates checkbox
        self.auto_update_checkbox = QCheckBox("Enable automatic updates")
        self.auto_update_checkbox.setToolTip("Check for and install updates automatically")
        settings_layout.addWidget(self.auto_update_checkbox)
        
        # Check interval
        interval_layout = QHBoxLayout()
        interval_layout.addWidget(QLabel("Check for updates every:"))
        self.interval_spinbox = QSpinBox()
        self.interval_spinbox.setRange(5, 1440)  # 5 minutes to 24 hours
        self.interval_spinbox.setValue(30)
        self.interval_spinbox.setSuffix(" minutes")
        interval_layout.addWidget(self.interval_spinbox)
        interval_layout.addStretch()
        settings_layout.addLayout(interval_layout)
        
        # Update server
        server_layout = QHBoxLayout()
        server_layout.addWidget(QLabel("Update server:"))
        self.server_combo = QComboBox()
        self.server_combo.setEditable(True)
        self.server_combo.addItems([
            "http://localhost:8000",
            "http://192.168.1.10:8000",
            "https://updates.yourcompany.com"
        ])
        server_layout.addWidget(self.server_combo)
        settings_layout.addLayout(server_layout)
        
        # Backup settings
        backup_layout = QHBoxLayout()
        backup_layout.addWidget(QLabel("Keep backups:"))
        self.backup_spinbox = QSpinBox()
        self.backup_spinbox.setRange(1, 10)
        self.backup_spinbox.setValue(3)
        self.backup_spinbox.setSuffix(" versions")
        backup_layout.addWidget(self.backup_spinbox)
        backup_layout.addStretch()
        settings_layout.addLayout(backup_layout)
        
        # Save settings button
        save_button = QPushButton("Save Settings")
        save_button.clicked.connect(self.save_settings)
        settings_layout.addWidget(save_button)
        
        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)
        
        self.setLayout(layout)
    
    def load_settings(self):
        """Load settings from config"""
        try:
            if AutoUpdater:
                updater = AutoUpdater()
                config = updater.config
                
                self.auto_update_checkbox.setChecked(
                    config.getboolean('updates', 'auto_update', fallback=True)
                )
                self.interval_spinbox.setValue(
                    config.getint('updates', 'check_interval_minutes', fallback=30)
                )
                self.server_combo.setCurrentText(
                    config.get('updates', 'update_server', fallback='http://localhost:8000')
                )
                self.backup_spinbox.setValue(
                    config.getint('updates', 'backup_count', fallback=3)
                )
        except Exception as e:
            print(f"Error loading update settings: {e}")
    
    def save_settings(self):
        """Save settings to config"""
        try:
            if AutoUpdater:
                updater = AutoUpdater()
                config = updater.config
                
                # Ensure updates section exists
                if 'updates' not in config:
                    config['updates'] = {}
                
                config.set('updates', 'auto_update', str(self.auto_update_checkbox.isChecked()))
                config.set('updates', 'check_interval_minutes', str(self.interval_spinbox.value()))
                config.set('updates', 'update_server', self.server_combo.currentText())
                config.set('updates', 'backup_count', str(self.backup_spinbox.value()))
                
                updater.save_config()
                
                QMessageBox.information(self, "Settings Saved", "Update settings have been saved successfully!")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save settings: {e}")

class UpdateManagerWidget(QWidget):
    """Main update manager widget"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.worker = None
        self.init_ui()
        
        # Timer for periodic update checks
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.auto_check_updates)
        self.start_auto_check_timer()
    
    def init_ui(self):
        """Initialize the UI"""
        layout = QVBoxLayout()
        layout.setSpacing(15)
        
        # Current version info
        version_group = QGroupBox("Current Version")
        version_layout = QVBoxLayout()
        
        self.version_label = QLabel("Loading version info...")
        self.version_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        version_layout.addWidget(self.version_label)
        
        self.build_info_label = QLabel("")
        self.build_info_label.setStyleSheet("color: #666;")
        version_layout.addWidget(self.build_info_label)
        
        version_group.setLayout(version_layout)
        layout.addWidget(version_group)
        
        # Update status
        status_group = QGroupBox("Update Status")
        status_layout = QVBoxLayout()
        
        self.status_label = QLabel("Ready to check for updates")
        status_layout.addWidget(self.status_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        status_layout.addWidget(self.progress_bar)
        
        # Buttons
        buttons_layout = QHBoxLayout()
        self.check_button = QPushButton("Check for Updates")
        self.check_button.clicked.connect(self.check_for_updates)
        buttons_layout.addWidget(self.check_button)
        
        self.update_button = QPushButton("Download & Install")
        self.update_button.clicked.connect(self.download_and_install)
        self.update_button.setEnabled(False)
        buttons_layout.addWidget(self.update_button)
        
        buttons_layout.addStretch()
        status_layout.addLayout(buttons_layout)
        
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)
        
        # Settings
        self.settings_widget = UpdateSettingsWidget(self)
        layout.addWidget(self.settings_widget)
        
        # Log output
        log_group = QGroupBox("Update Log")
        log_layout = QVBoxLayout()
        
        self.log_text = QTextEdit()
        self.log_text.setMaximumHeight(150)
        self.log_text.setReadOnly(True)
        log_layout.addWidget(self.log_text)
        
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        layout.addStretch()
        self.setLayout(layout)
        
        # Load current version info
        self.load_version_info()
    
    def load_version_info(self):
        """Load and display current version information"""
        try:
            version_file = "version.json"
            if os.path.exists(version_file):
                with open(version_file, 'r') as f:
                    version_data = json.load(f)
                
                version = version_data.get('version', 'Unknown')
                build_date = version_data.get('build_date', 'Unknown')
                platform = version_data.get('build_platform', 'Unknown')
                
                self.version_label.setText(f"Version {version}")
                self.build_info_label.setText(f"Built on {build_date} for {platform}")
            else:
                self.version_label.setText("Version information not available")
        except Exception as e:
            self.version_label.setText(f"Error loading version: {e}")
    
    def log_message(self, message):
        """Add message to log"""
        timestamp = datetime.now().strftime('%H:%M:%S')
        self.log_text.append(f"[{timestamp}] {message}")
    
    def start_auto_check_timer(self):
        """Start the automatic update check timer"""
        try:
            if AutoUpdater:
                updater = AutoUpdater()
                if updater.config.getboolean('updates', 'auto_update', fallback=True):
                    interval_minutes = updater.config.getint('updates', 'check_interval_minutes', fallback=30)
                    # Convert to milliseconds and start timer
                    self.update_timer.start(interval_minutes * 60 * 1000)
                    self.log_message(f"Auto-update timer started (every {interval_minutes} minutes)")
        except Exception as e:
            self.log_message(f"Failed to start auto-update timer: {e}")
    
    def auto_check_updates(self):
        """Automatic update check triggered by timer"""
        self.log_message("Performing automatic update check...")
        self.check_for_updates(silent=True)
    
    def check_for_updates(self, silent=False):
        """Check for available updates"""
        if not AutoUpdater:
            self.log_message("Auto-updater not available")
            return
        
        if self.worker and self.worker.isRunning():
            self.log_message("Update check already in progress")
            return
        
        self.log_message("Checking for updates...")
        self.check_button.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        
        self.worker = UpdateWorker('check')
        self.worker.progress_updated.connect(self.update_progress)
        self.worker.update_completed.connect(lambda success, msg: self.check_completed(success, msg, silent))
        self.worker.start()
    
    def download_and_install(self):
        """Download and install updates"""
        reply = QMessageBox.question(
            self, 
            "Install Update",
            "This will download and install the update, then restart the application.\n\nContinue?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.log_message("Starting update download and installation...")
            self.check_button.setEnabled(False)
            self.update_button.setEnabled(False)
            self.progress_bar.setVisible(True)
            self.progress_bar.setRange(0, 100)
            
            self.worker = UpdateWorker('download_install')
            self.worker.progress_updated.connect(self.update_progress)
            self.worker.update_completed.connect(self.install_completed)
            self.worker.start()
    
    def update_progress(self, percent, message):
        """Update progress bar and status"""
        self.status_label.setText(message)
        if percent >= 0:
            self.progress_bar.setValue(percent)
    
    def check_completed(self, success, message, silent=False):
        """Handle update check completion"""
        self.check_button.setEnabled(True)
        self.progress_bar.setVisible(False)
        
        if success:
            if "Update available" in message:
                self.status_label.setText("Update available!")
                self.update_button.setEnabled(True)
                if not silent:
                    QMessageBox.information(self, "Update Available", message)
            else:
                self.status_label.setText("No updates available")
                self.update_button.setEnabled(False)
                if not silent:
                    QMessageBox.information(self, "No Updates", message)
        else:
            self.status_label.setText("Update check failed")
            self.update_button.setEnabled(False)
            if not silent:
                QMessageBox.warning(self, "Update Check Failed", message)
        
        self.log_message(f"Update check completed: {message}")
    
    def install_completed(self, success, message):
        """Handle update installation completion"""
        self.check_button.setEnabled(True)
        self.update_button.setEnabled(False)
        self.progress_bar.setVisible(False)
        
        if success:
            self.status_label.setText("Update completed!")
            QMessageBox.information(self, "Update Successful", f"{message}\n\nThe application will restart now.")
            self.log_message("Update completed successfully")
        else:
            self.status_label.setText("Update failed")
            QMessageBox.critical(self, "Update Failed", message)
            self.log_message(f"Update failed: {message}")

# Integration function for existing updates tab
def create_update_manager_widget(parent=None):
    """Create and return an update manager widget"""
    return UpdateManagerWidget(parent) 