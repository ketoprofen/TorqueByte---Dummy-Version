import sys
import os
import configparser
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QFormLayout, 
                           QLineEdit, QPushButton, QMessageBox, QVBoxLayout)

class ConfigManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TorqueByte Configuration Manager")
        self.setGeometry(100, 100, 400, 250)
        
        # Create central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        
        # Create form layout for inputs
        form_layout = QFormLayout()
        
        # Create input fields
        self.db_name = QLineEdit()
        self.db_user = QLineEdit()
        self.db_password = QLineEdit()
        self.db_host = QLineEdit()
        self.db_port = QLineEdit()
        self.master_password = QLineEdit()
        
        # Add fields to form layout
        form_layout.addRow("Database Name:", self.db_name)
        form_layout.addRow("Database User:", self.db_user)
        form_layout.addRow("Database Password:", self.db_password)
        form_layout.addRow("Server Host:", self.db_host)
        form_layout.addRow("Server Port:", self.db_port)
        form_layout.addRow("Master Password:", self.master_password)
        
        # Add form layout to main layout
        layout.addLayout(form_layout)
        
        # Create save button
        save_button = QPushButton("Save Configuration")
        save_button.clicked.connect(self.save_config)
        layout.addWidget(save_button)
        
        # Load existing configuration if it exists
        self.load_config()
    
    def load_config(self):
        """Load existing configuration if available"""
        config = configparser.ConfigParser()
        
        # Try to find config.ini in the same directory as the executable
        if getattr(sys, 'frozen', False):
            # Running as compiled executable
            config_path = os.path.join(os.path.dirname(sys.executable), 'config.ini')
        else:
            # Running as script
            config_path = 'config.ini'
        
        if os.path.exists(config_path):
            config.read(config_path)
            if 'database' in config:
                self.db_name.setText(config['database'].get('name', ''))
                self.db_user.setText(config['database'].get('user', ''))
                self.db_password.setText(config['database'].get('password', ''))
                self.db_host.setText(config['database'].get('host', ''))
                self.db_port.setText(config['database'].get('port', ''))
            if 'security' in config:
                self.master_password.setText(config['security'].get('master_password', ''))
    
    def save_config(self):
        """Save configuration to config.ini"""
        config = configparser.ConfigParser()
        
        # Database section
        config['database'] = {
            'name': self.db_name.text(),
            'user': self.db_user.text(),
            'password': self.db_password.text(),
            'host': self.db_host.text(),
            'port': self.db_port.text()
        }
        
        # Security section
        config['security'] = {
            'master_password': self.master_password.text()
        }
        
        try:
            # Save in the same directory as the executable when compiled
            if getattr(sys, 'frozen', False):
                config_path = os.path.join(os.path.dirname(sys.executable), 'config.ini')
            else:
                config_path = 'config.ini'
            
            with open(config_path, 'w') as configfile:
                config.write(configfile)
            
            QMessageBox.information(self, "Success", 
                                  "Configuration saved successfully!\nPlease restart TorqueByte for changes to take effect.")
        except Exception as e:
            QMessageBox.critical(self, "Error", 
                               f"Failed to save configuration:\n{str(e)}")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = ConfigManager()
    window.show()
    sys.exit(app.exec_()) 