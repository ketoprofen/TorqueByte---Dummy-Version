import configparser
import os
import sys
import psycopg2
from psycopg2 import OperationalError
import time
from PyQt5.QtWidgets import QMessageBox, QInputDialog, QLineEdit, QDialog, QFormLayout, QDialogButtonBox

# Global connection variable to maintain a single connection
global_connection = None

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller."""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def get_db_config():
    """Load database configuration from config.ini"""
    config = configparser.ConfigParser()
    config_path = resource_path('config.ini')
    config.read(config_path)
    
    if 'database' not in config:
        raise KeyError("The configuration file does not contain a 'database' section.")
    
    return config['database']

def initialize_connection(config=None):
    """
    Initialize a global database connection to be shared across the application
    
    Args:
        config: ConfigParser object with database configuration
        
    Returns:
        Connection object or None if connection failed
    """
    global global_connection
    
    # If we already have a connection, return it
    if global_connection:
        try:
            # Test if the connection is still alive
            cursor = global_connection.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
            return global_connection
        except Exception:
            # Connection is dead, create a new one
            try:
                global_connection.close()
            except:
                pass
            global_connection = None
    
    # Create a new connection
    try:
        if config is None:
            # Load config from file if not provided
            config_parser = configparser.ConfigParser()
            config_parser.read('config.ini')
            db_section = config_parser['database']
        else:
            # Use provided config
            db_section = config['database'] if 'database' in config else config
        
        # Connect to the database
        global_connection = psycopg2.connect(
            dbname=db_section.get('name', 'database'),
            user=db_section.get('user', 'postgres'),
            password=db_section.get('password', ''),
            host=db_section.get('host', 'localhost'),
            port=db_section.get('port', '5432'),
            connect_timeout=10
        )
        global_connection.autocommit = True
        print("Database connection initialized successfully")
        return global_connection
    except Exception as e:
        print(f"Error initializing database connection: {e}")
        return None

def connect_to_db(max_retries=3, retry_delay=2, parent_widget=None, use_fallback=False):
    """
    Connect to the database with retry mechanism
    
    Args:
        max_retries: Maximum number of connection attempts
        retry_delay: Delay between retries in seconds
        parent_widget: Parent widget for showing error messages
        use_fallback: Whether to use fallback configuration
        
    Returns:
        Connection object or None if connection failed
    """
    # Check if we already have a global connection
    global global_connection
    if global_connection:
        try:
            # Test if the connection is still alive
            cursor = global_connection.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
            return global_connection
        except Exception:
            # Connection is dead, create a new one
            try:
                global_connection.close()
            except:
                pass
            global_connection = None
    
    retries = 0
    last_error = None
    db_config = get_db_config()
    
    # If using fallback and fallback config is available
    if use_fallback and 'fallback_host' in db_config and db_config['fallback_host'].strip():
        host = db_config['fallback_host']
        port = db_config.get('fallback_port', '5432')
    else:
        host = db_config['host']
        port = db_config['port']
    
    while retries < max_retries:
        try:
            conn = psycopg2.connect(
                dbname=db_config['name'],
                user=db_config['user'],
                password=db_config['password'],
                host=host,
                port=port,
                connect_timeout=10  # Add connection timeout
            )
            conn.autocommit = True  # Enable autocommit mode
            global_connection = conn  # Store in global variable
            return conn
        except (OperationalError, KeyError) as e:
            last_error = str(e)
            retries += 1
            if retries < max_retries:
                time.sleep(retry_delay)
    
    # All retries failed
    if parent_widget:
        # If primary connection failed, try fallback if not already using it
        if not use_fallback and 'fallback_host' in db_config and db_config['fallback_host'].strip():
            fallback_response = QMessageBox.question(
                parent_widget,
                "Connection Failed",
                f"Unable to connect to primary database server ({db_config['host']}).\n"
                f"Would you like to try the fallback server ({db_config['fallback_host']})?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )
            
            if fallback_response == QMessageBox.Yes:
                return connect_to_db(max_retries, retry_delay, parent_widget, True)
        
        # Ask for manual server configuration
        manual_config_response = QMessageBox.question(
            parent_widget,
            "Connection Failed",
            f"Unable to connect to the database server.\n"
            f"Error: {last_error}\n\n"
            f"Would you like to modify the database configuration?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        
        if manual_config_response == QMessageBox.Yes:
            # Create a dialog for configuration
            dialog = QDialog(parent_widget)
            dialog.setWindowTitle("Database Configuration")
            dialog.setModal(True)
            layout = QFormLayout(dialog)
            
            # Create input fields
            host_input = QLineEdit(host)
            port_input = QLineEdit(port)
            name_input = QLineEdit(db_config['name'])
            user_input = QLineEdit(db_config['user'])
            password_input = QLineEdit(db_config['password'])
            password_input.setEchoMode(QLineEdit.Password)
            
            # Add fields to layout
            layout.addRow("Server Host:", host_input)
            layout.addRow("Server Port:", port_input)
            layout.addRow("Database Name:", name_input)
            layout.addRow("Database User:", user_input)
            layout.addRow("Database Password:", password_input)
            
            # Add buttons
            button_box = QDialogButtonBox(
                QDialogButtonBox.Ok | QDialogButtonBox.Cancel
            )
            button_box.accepted.connect(dialog.accept)
            button_box.rejected.connect(dialog.reject)
            layout.addRow(button_box)
            
            if dialog.exec_() == QDialog.Accepted:
                # Get the new values
                new_host = host_input.text()
                new_port = port_input.text()
                new_name = name_input.text()
                new_user = user_input.text()
                new_password = password_input.text()
                
                # Save the new configuration
                config = configparser.ConfigParser()
                config_path = resource_path('config.ini')
                config.read(config_path)
                
                if 'database' in config:
                    config['database'].update({
                        'host': new_host,
                        'port': new_port,
                        'name': new_name,
                        'user': new_user,
                        'password': new_password
                    })
                    
                    try:
                        with open(config_path, 'w') as configfile:
                            config.write(configfile)
                        
                        # Try connecting with the new configuration
                        try:
                            conn = psycopg2.connect(
                                dbname=new_name,
                                user=new_user,
                                password=new_password,
                                host=new_host,
                                port=new_port,
                                connect_timeout=10
                            )
                            conn.autocommit = True
                            global_connection = conn
                            QMessageBox.information(
                                parent_widget,
                                "Success",
                                "Database configuration updated and connection established successfully!"
                            )
                            return conn
                        except Exception as e:
                            QMessageBox.critical(
                                parent_widget,
                                "Connection Error",
                                f"Failed to connect with new configuration:\n{str(e)}"
                            )
                    except Exception as e:
                        QMessageBox.critical(
                            parent_widget,
                            "Configuration Error",
                            f"Failed to save configuration:\n{str(e)}"
                        )
        else:
            QMessageBox.critical(
                parent_widget,
                "Database Connection Error",
                f"Unable to connect to the database after {max_retries} attempts.\n"
                f"Error: {last_error}\n\n"
                f"Please check:\n"
                f"1. Database server is running\n"
                f"2. Network connection is active\n"
                f"3. Database configuration in config.ini is correct"
            )
    
    return None

def test_connection(parent_widget=None):
    """Test database connection and show result message"""
    conn = connect_to_db(parent_widget=parent_widget)
    if conn:
        conn.close()
        if parent_widget:
            QMessageBox.information(
                parent_widget,
                "Connection Test",
                "Successfully connected to the database!"
            )
        return True
    return False

def init_production_database():
    """Initialize database for production environment to prevent transaction errors"""
    try:
        conn = connect_to_db()
        if not conn:
            print("❌ Could not connect to database for production initialization")
            return False
        
        print("🔧 Initializing database for production...")
        
        cursor = conn.cursor()
        
        # Ensure photos table exists with proper structure
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'photos'
            )
        """)
        
        table_exists = cursor.fetchone()[0]
        
        if not table_exists:
            print("  Creating photos table...")
            cursor.execute("""
                CREATE TABLE photos (
                    id SERIAL PRIMARY KEY,
                    record_id INTEGER,
                    photo_data BYTEA,
                    filename TEXT DEFAULT 'unknown.jpg',
                    file_size INTEGER DEFAULT 0,
                    mime_type TEXT DEFAULT 'image/jpeg',
                    upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    photo_path TEXT
                );
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_photos_record_id ON photos(record_id);
            """)
        else:
            # Fix any existing NULL constraint issues
            print("  Fixing existing photos table constraints...")
            
            # Add missing columns if they don't exist
            required_columns = [
                ('filename', 'TEXT DEFAULT \'unknown.jpg\''),
                ('file_size', 'INTEGER DEFAULT 0'),
                ('mime_type', 'TEXT DEFAULT \'image/jpeg\''),
                ('upload_date', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP')
            ]
            
            for column_name, column_type in required_columns:
                cursor.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.columns 
                        WHERE table_name = 'photos' AND column_name = %s
                    )
                """, (column_name,))
                
                if not cursor.fetchone()[0]:
                    cursor.execute(f"ALTER TABLE photos ADD COLUMN IF NOT EXISTS {column_name} {column_type}")
            
            # Update NULL values
            cursor.execute("""
                UPDATE photos 
                SET filename = COALESCE(filename, 'unknown_' || id || '.jpg'),
                    file_size = COALESCE(file_size, 0),
                    mime_type = COALESCE(mime_type, 'image/jpeg'),
                    upload_date = COALESCE(upload_date, CURRENT_TIMESTAMP)
                WHERE filename IS NULL OR file_size IS NULL OR mime_type IS NULL OR upload_date IS NULL
            """)
        
        # Remove NOT NULL constraint from photo_path if it exists
        try:
            cursor.execute("ALTER TABLE photos ALTER COLUMN photo_path DROP NOT NULL")
        except:
            pass  # Constraint might not exist
        
        conn.commit()
        print("✅ Database initialized for production successfully")
        return True
        
    except Exception as e:
        print(f"❌ Error initializing production database: {e}")
        if conn:
            conn.rollback()
        return False
    finally:
        if conn:
            conn.close() 