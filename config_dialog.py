#!/usr/bin/env python3
"""
Database Configuration Dialog
Standalone utility to configure TorqueByte settings
"""

import sys
import configparser
import os
from PyQt5.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox, QGroupBox, QSpinBox
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QPixmap

class DatabaseConfigDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TorqueByte Configuration")
        self.setFixedSize(500, 400)
        self.setWindowFlags(Qt.Dialog | Qt.WindowCloseButtonHint)
        
        # Try to load existing config
        self.config_file = self.find_config_file()
        self.config = configparser.ConfigParser()
        self.load_existing_config()
        
        self.setup_ui()
        
    def find_config_file(self):
        """Find the config.ini file in various locations"""
        possible_paths = [
            'config.ini',
            os.path.join(os.path.dirname(sys.executable), 'config.ini'),
            os.path.join(os.getcwd(), 'config.ini'),
            os.path.join('C:', 'Program Files', 'TorqueByte', 'config.ini'),
            os.path.join('C:', 'Program Files (x86)', 'TorqueByte', 'config.ini')
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        
        # If not found, use default location
        return 'config.ini'
    
    def load_existing_config(self):
        """Load existing configuration if available"""
        if os.path.exists(self.config_file):
            try:
                self.config.read(self.config_file)
            except Exception as e:
                print(f"Error reading config: {e}")
    
    def setup_ui(self):
        """Setup the user interface"""
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("TorqueByte Configuration")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # Database settings group
        db_group = QGroupBox("Database Connection")
        db_layout = QFormLayout()
        
        # Database host
        self.db_host = QLineEdit()
        self.db_host.setText(self.config.get('database', 'host', fallback='192.168.1.10'))
        db_layout.addRow("Database Host:", self.db_host)
        
        # Database port
        self.db_port = QSpinBox()
        self.db_port.setRange(1, 65535)
        self.db_port.setValue(int(self.config.get('database', 'port', fallback='5433')))
        db_layout.addRow("Database Port:", self.db_port)
        
        # Database name
        self.db_name = QLineEdit()
        self.db_name.setText(self.config.get('database', 'name', fallback='RctopcarDB1'))
        db_layout.addRow("Database Name:", self.db_name)
        
        # Database user
        self.db_user = QLineEdit()
        self.db_user.setText(self.config.get('database', 'user', fallback='AlexDB'))
        db_layout.addRow("Database User:", self.db_user)
        
        # Database password
        self.db_password = QLineEdit()
        self.db_password.setEchoMode(QLineEdit.Password)
        self.db_password.setText(self.config.get('database', 'password', fallback=''))
        db_layout.addRow("Database Password:", self.db_password)
        
        db_group.setLayout(db_layout)
        layout.addWidget(db_group)
        
        # Update settings group
        update_group = QGroupBox("Update Server")
        update_layout = QFormLayout()
        
        # Update server
        self.update_server = QLineEdit()
        self.update_server.setText(self.config.get('updates', 'update_server', fallback='192.168.1.10'))
        update_layout.addRow("Update Server:", self.update_server)
        
        update_group.setLayout(update_layout)
        layout.addWidget(update_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        test_button = QPushButton("Test Connection")
        test_button.clicked.connect(self.test_connection)
        button_layout.addWidget(test_button)
        
        button_layout.addStretch()
        
        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)
        button_layout.addWidget(cancel_button)
        
        save_button = QPushButton("Save Configuration")
        save_button.clicked.connect(self.save_config)
        save_button.setDefault(True)
        button_layout.addWidget(save_button)
        
        layout.addLayout(button_layout)
        
        # Instructions
        instructions = QLabel(
            "Configure your database connection settings. "
            "Contact your system administrator if you're unsure about these values."
        )
        instructions.setWordWrap(True)
        instructions.setStyleSheet("color: #666; font-size: 11px; margin: 10px;")
        layout.addWidget(instructions)
        
        self.setLayout(layout)
    
    def test_connection(self):
        """Test the database connection"""
        try:
            import psycopg2
            
            # Get values from form
            host = self.db_host.text().strip()
            port = self.db_port.value()
            name = self.db_name.text().strip()
            user = self.db_user.text().strip()
            password = self.db_password.text()
            
            if not all([host, name, user]):
                QMessageBox.warning(self, "Invalid Input", 
                                  "Please fill in all required fields (host, name, user)")
                return
            
            # Test connection
            conn = psycopg2.connect(
                host=host,
                port=port,
                database=name,
                user=user,
                password=password,
                connect_timeout=5
            )
            conn.close()
            
            QMessageBox.information(self, "Connection Test", 
                                  "Database connection successful!")
            
        except ImportError:
            QMessageBox.warning(self, "Missing Dependency", 
                              "psycopg2 not available. Cannot test connection.")
        except Exception as e:
            QMessageBox.critical(self, "Connection Failed", 
                               f"Database connection failed:\n{str(e)}")
    
    def save_config(self):
        """Save the configuration to file"""
        try:
            # Create new config
            new_config = configparser.ConfigParser()
            
            # Database section
            new_config.add_section('database')
            new_config.set('database', 'name', self.db_name.text().strip())
            new_config.set('database', 'user', self.db_user.text().strip())
            new_config.set('database', 'password', self.db_password.text())
            new_config.set('database', 'host', self.db_host.text().strip())
            new_config.set('database', 'port', str(self.db_port.value()))
            
            # Security section
            new_config.add_section('security')
            new_config.set('security', 'master_password', 
                          self.config.get('security', 'master_password', fallback='2510'))
            
            # Application section
            new_config.add_section('application')
            new_config.set('application', 'version', 
                          self.config.get('application', 'version', fallback='1.2.7'))
            new_config.set('application', 'build_date', 
                          self.config.get('application', 'build_date', fallback='2025-07-03'))
            
            # Updates section
            new_config.add_section('updates')
            new_config.set('updates', 'check_interval_minutes', 
                          self.config.get('updates', 'check_interval_minutes', fallback='30'))
            new_config.set('updates', 'auto_update', 
                          self.config.get('updates', 'auto_update', fallback='True'))
            new_config.set('updates', 'update_server', self.update_server.text().strip())
            new_config.set('updates', 'backup_dir', 
                          self.config.get('updates', 'backup_dir', fallback='backups'))
            
            # TabState section (preserve existing)
            if self.config.has_section('TabState'):
                new_config.add_section('TabState')
                for key, value in self.config.items('TabState'):
                    new_config.set('TabState', key, value)
            
            # Write to file
            with open(self.config_file, 'w') as f:
                new_config.write(f)
            
            QMessageBox.information(self, "Configuration Saved", 
                                  f"Configuration saved successfully to:\n{self.config_file}")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Save Failed", 
                               f"Failed to save configuration:\n{str(e)}")

def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # Modern look
    
    dialog = DatabaseConfigDialog()
    
    if dialog.exec_() == QDialog.Accepted:
        print("Configuration saved successfully")
    else:
        print("Configuration cancelled")
    
    return 0

if __name__ == '__main__':
    sys.exit(main()) 