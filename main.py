import sys
import os
import json
import configparser
import psycopg2
import tempfile
import shutil
from datetime import datetime
from database_config import init_database_config, get_db_config

def check_version():
    """Check if the current version is up to date"""
    try:
        # Try multiple locations for version.json
        version_paths = [
            'version.json',
            os.path.join(os.path.dirname(sys.executable), 'version.json') if getattr(sys, 'frozen', False) else 'version.json'
        ]
        
        version_data = None
        for version_path in version_paths:
            if os.path.exists(version_path):
                print(f"Found version.json at: {version_path}")
                with open(version_path, 'r') as f:
                    version_data = json.load(f)
                    current_version = version_data.get('version', '1.0.0')
                break
        
        if not version_data:
            print("Warning: version.json not found")
            return
        
        # Try multiple locations for config.ini
        config_paths = [
            'config.ini',
            os.path.join(os.path.dirname(sys.executable), 'config.ini') if getattr(sys, 'frozen', False) else 'config.ini'
        ]
        
        config = configparser.ConfigParser()
        config_found = False
        for config_path in config_paths:
            if os.path.exists(config_path):
                print(f"Found config.ini at: {config_path}")
                config.read(config_path)
                config_found = True
                break
        
        if not config_found:
            print("Warning: config.ini not found")
            return
        
        # If auto_update is disabled, skip version check
        if 'updates' in config and config['updates'].get('auto_update', 'True').lower() == 'false':
            return
        
        print(f"Application version: {current_version}")
        return
    except Exception as e:
        print(f"Error checking version: {e}")

def connect_db():
    """Establish database connection using config.ini"""
    try:
        # Try multiple locations for config.ini
        config_paths = [
            'config.ini',
            os.path.join(os.path.dirname(sys.executable), 'config.ini') if getattr(sys, 'frozen', False) else 'config.ini'
        ]
        
        config = configparser.ConfigParser()
        config_found = False
        for config_path in config_paths:
            if os.path.exists(config_path):
                print(f"Using config.ini at: {config_path}")
                config.read(config_path)
                config_found = True
                break
        
        if not config_found:
            raise FileNotFoundError("config.ini not found in any expected location")
        
        # Get database configuration
        db_host = config['database']['host']
        db_port = config['database']['port']
        db_name = config['database']['name']
        db_user = config['database']['user']
        db_password = config['database']['password']
        
        print(f"Connecting to database {db_name} at {db_host}:{db_port}")
        
        # Connect to database
        conn = psycopg2.connect(
            host=db_host,
            port=db_port,
            database=db_name,
            user=db_user,
            password=db_password
        )
        
        print("Database connection successful")
        return conn
    except Exception as e:
        print(f"Database connection error: {e}")
        return None

def main():
    try:
        # FIRST: Suppress PyInstaller warnings before doing anything else
        if getattr(sys, 'frozen', False):
            # Running as compiled executable - suppress PyInstaller temp directory warnings
            import warnings
            warnings.filterwarnings("ignore", category=UserWarning)
            warnings.filterwarnings("ignore", message=".*Failed to remove temporary directory.*")
            warnings.filterwarnings("ignore", message=".*_MEI.*")
            warnings.filterwarnings("ignore", message=".*Could not remove temporary directory.*")
            warnings.filterwarnings("ignore", message=".*Error deleting temporary directory.*")
            
            # Suppress specific PyInstaller/Windows warnings
            if os.name == 'nt':  # Windows
                try:
                    import ctypes
                    from ctypes import wintypes
                    
                    # Suppress Windows error mode dialogs and console errors
                    # SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX | SEM_NOOPENFILEERRORBOX
                    ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002 | 0x8000)
                    
                    # Try to suppress stderr temporarily during startup
                    original_stderr = sys.stderr
                    
                    # Create a custom stderr that filters PyInstaller messages
                    class FilteredStderr:
                        def __init__(self, original):
                            self.original = original if original is not None else sys.__stderr__
                        
                        def write(self, msg):
                            # Filter out PyInstaller temp directory messages
                            if self.original is None:
                                return  # Don't write if no original stream
                            
                            if any(keyword in str(msg).lower() for keyword in [
                                '_meipass',
                                'pyinstaller',
                                'bootstrap',
                                'base_lib'
                            ]):
                                return  # Don't write PyInstaller temp messages
                            
                            try:
                                self.original.write(msg)
                            except (AttributeError, OSError):
                                pass  # Ignore write errors in compiled mode
                        
                        def flush(self):
                            if self.original is not None and hasattr(self.original, 'flush'):
                                try:
                                    self.original.flush()
                                except (AttributeError, OSError):
                                    pass  # Ignore flush errors in compiled mode
                        
                        def __getattr__(self, name):
                            if self.original is not None:
                                return getattr(self.original, name)
                            else:
                                # Return a dummy function for any missing attributes
                                return lambda *args, **kwargs: None
                    
                    # Install the filtered stderr
                    sys.stderr = FilteredStderr(original_stderr)
                    
                    # Restore original stderr after a delay (to let PyInstaller finish cleanup)
                    import threading
                    def restore_stderr():
                        import time
                        time.sleep(3.0)  # Wait even longer for PyInstaller cleanup
                        sys.stderr = original_stderr
                    
                    threading.Thread(target=restore_stderr, daemon=True).start()
                    
                except Exception:
                    pass  # If any of this fails, continue normally
        
        # Clean up any old update markers/staging directories from previous version
        old_staging_dir = os.path.join(tempfile.gettempdir(), 'TorqueByte_update')
        old_restart_marker = os.path.join(tempfile.gettempdir(), 'TorqueByte_restart_pending.txt')
        
        if os.path.exists(old_staging_dir):
            try:
                shutil.rmtree(old_staging_dir)
                print("Cleaned up old staging directory")
            except:
                pass
        
        if os.path.exists(old_restart_marker):
            try:
                os.remove(old_restart_marker)
                print("Cleaned up old restart marker")
            except:
                pass
        
        # Continue with normal application startup
        print(f"Starting application from directory: {os.getcwd()}")
        print(f"Python executable: {sys.executable}")
        print(f"Command line args: {sys.argv}")
        print(f"Frozen state: {getattr(sys, 'frozen', False)}")
        
        # Determine the base directory for the application
        if getattr(sys, 'frozen', False):
            # Running as compiled executable
            base_dir = os.path.dirname(sys.executable)
            print(f"Running as executable, base directory: {base_dir}")
        else:
            # Running as script
            base_dir = os.path.dirname(os.path.abspath(__file__))
            print(f"Running as script, base directory: {base_dir}")
        
        # Change to the base directory to ensure relative paths work
        os.chdir(base_dir)
        print(f"Changed working directory to: {os.getcwd()}")
        
        # Check if critical files exist in multiple locations
        critical_files = ['config.ini', 'version.json']
        for file in critical_files:
            locations_to_check = [
                os.path.join(base_dir, file),
                file,
                os.path.join(os.getcwd(), file)
            ]
            
            found = False
            for location in locations_to_check:
                if os.path.exists(location):
                    print(f"OK Found {file} at: {location}")
                    found = True
                    break
            
            if not found:
                print(f"X Missing {file} - checked locations:")
                for location in locations_to_check:
                    print(f"    {location}")
                
                # For critical files, try to continue but warn
                print(f"WARNING: {file} not found, application may not work correctly")
        
        # Check version and auto-update on startup
        try:
            check_version()
            
            # Check for auto-updates - DISABLED: Using GitHub update checker instead
            # The auto-updater expects a custom update server with version.json
            # Since we're using GitHub releases, we skip this and use the GitHub checker in the UI
            print("Auto-update check disabled - using GitHub update checker in UI")
                
        except Exception as e:
            print(f"Version check failed: {e}")
        
        # Import necessary modules
        try:
            from PyQt5.QtWidgets import QApplication, QMessageBox
            from PyQt5.QtCore import Qt
            from login_dialog import LoginDialog
            from main_window import MainWindow
            print("All modules imported successfully")
        except ImportError as e:
            print(f"Import error: {e}")
            raise
        
        app = QApplication(sys.argv)
        
        # Initialize database for production to prevent transaction errors
        try:
            print("🔧 Initializing database for production environment...")
            from db_connection import init_production_database
            if init_production_database():
                print("✅ Database production initialization completed")
            else:
                print("⚠️  Database initialization had issues, but continuing startup")
        except Exception as e:
            print(f"⚠️  Database initialization failed: {e}, continuing startup")
        
        # Normal startup - show login dialog
        print("Normal startup - showing login dialog")
        
        # Create and show login dialog (it handles its own database connection)
        login_dialog = LoginDialog()
        login_dialog.show()
        
        return app.exec_()
    except Exception as e:
        # Log the error with full details
        print(f"CRITICAL ERROR during startup: {str(e)}")
        print(f"Error type: {type(e).__name__}")
        print("Full traceback:")
        import traceback
        traceback.print_exc()
        
        # Print system information for debugging
        print("\nSystem Information:")
        print(f"  Current working directory: {os.getcwd()}")
        print(f"  Python executable: {sys.executable}")
        print(f"  Python version: {sys.version}")
        print(f"  Frozen: {getattr(sys, 'frozen', False)}")
        print(f"  Platform: {sys.platform}")
        
        # Try to show error dialog if possible
        try:
            if 'app' not in locals():
                from PyQt5.QtWidgets import QApplication, QMessageBox
                app = QApplication(sys.argv)
            
            error_dialog = QMessageBox()
            error_dialog.setIcon(QMessageBox.Critical)
            error_dialog.setWindowTitle("Startup Error")
            error_dialog.setText(f"An error occurred during startup:\n\n{str(e)}")
            error_dialog.setDetailedText(
                f"Error Type: {type(e).__name__}\n"
                f"Working Directory: {os.getcwd()}\n"
                f"Python Executable: {sys.executable}\n"
                f"Frozen: {getattr(sys, 'frozen', False)}\n\n"
                f"Full Traceback:\n{traceback.format_exc()}"
            )
            error_dialog.exec_()
        except Exception as dialog_error:
            # If we can't even show a dialog, just print to console
            print(f"Could not show error dialog: {dialog_error}")
        
        return 1

if __name__ == '__main__':
    sys.exit(main())

