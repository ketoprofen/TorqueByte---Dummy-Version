import logging
import os
from datetime import datetime
import sys

class AppLogger:
    def __init__(self, name):
        """Initialize a logger with the given name."""
        self.logger = logging.getLogger(name)
        
        # Only set up handlers if they haven't been set up already
        if not self.logger.handlers:
            self.logger.setLevel(logging.INFO)
            
            # Determine the appropriate logs directory based on the environment
            logs_dir = self._get_logs_directory()
            
            # Create logs directory if it doesn't exist
            if not os.path.exists(logs_dir):
                try:
                    os.makedirs(logs_dir)
                except OSError as e:
                    # If we can't create the directory, fall back to temp directory
                    print(f"Warning: Could not create logs directory {logs_dir}: {e}")
                    logs_dir = os.path.join(os.environ.get('TEMP', '/tmp'), 'TorqueByte_logs')
                    if not os.path.exists(logs_dir):
                        os.makedirs(logs_dir)
            
            # File handler - logs everything to a file
            log_file = os.path.join(logs_dir, f'app_{datetime.now().strftime("%Y%m%d")}.log')
            try:
                file_handler = logging.FileHandler(log_file)
                file_handler.setLevel(logging.INFO)
                
                # Create formatters and add them to the handlers
                formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
                file_handler.setFormatter(formatter)
                
                # Add the file handler to the logger
                self.logger.addHandler(file_handler)
                print(f"Logging to: {log_file}")
            except Exception as e:
                print(f"Warning: Could not create file handler for logging: {e}")
            
            # Console handler - also logs everything to console
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            console_handler.setFormatter(formatter)
            
            # Add the console handler to the logger
            self.logger.addHandler(console_handler)
    
    def _get_logs_directory(self):
        """Get the appropriate directory for logs based on the environment"""
        # If running as a compiled executable (PyInstaller)
        if getattr(sys, 'frozen', False):
            # Use AppData directory on Windows
            if os.name == 'nt':  # Windows
                appdata = os.environ.get('APPDATA')
                if appdata:
                    return os.path.join(appdata, 'TorqueByte', 'logs')
            
            # Use home directory on other systems
            home = os.path.expanduser('~')
            return os.path.join(home, '.databaseb2b', 'logs')
        else:
            # Development mode - use current directory
            return 'logs'
    
    def info(self, message):
        """Log an info message."""
        self.logger.info(message)
    
    def warning(self, message):
        """Log a warning message."""
        self.logger.warning(message)
    
    def error(self, message):
        """Log an error message."""
        self.logger.error(message)
    
    def critical(self, message):
        """Log a critical message."""
        self.logger.critical(message)
    
    def debug(self, message):
        """Log a debug message."""
        self.logger.debug(message)
    
    def exception(self, message):
        """Log an exception message with traceback."""
        self.logger.exception(message) 