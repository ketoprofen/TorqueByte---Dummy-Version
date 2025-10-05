import sys
import os
import configparser
import psycopg2
import bcrypt
import keyring
from logger import AppLogger

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QLabel, QLineEdit,
    QPushButton, QVBoxLayout, QWidget, QMessageBox,
    QCheckBox
)
from PyQt5.QtGui import QPixmap, QIcon, QFont
from PyQt5.QtCore import Qt

from create_user_dialog import CreateUserDialog
from main_window import MainWindow  # Must expect (db_conn, logged_in_user)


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


class ModernLineEdit(QLineEdit):
    def __init__(self, placeholder="", parent=None):
        super().__init__(parent)
        self.setMinimumHeight(40)
        self.setFont(QFont("Inter", 10))
        self.setPlaceholderText(placeholder)
        self.setStyleSheet("""
            QLineEdit {
                border: 2px solid #2c2c2c;
                border-radius: 8px;
                padding: 8px 15px;
                background-color: #1a1a1a;
                color: #ffffff;
                selection-background-color: #404040;
            }
            QLineEdit:focus {
                border: 2px solid #4d9fff;
                background-color: #222222;
            }
            QLineEdit::placeholder {
                color: #666666;
            }
        """)


class ModernButton(QPushButton):
    def __init__(self, text, is_primary=True, parent=None):
        super().__init__(text, parent)
        self.setMinimumHeight(40)
        self.setFont(QFont("Inter", 10))
        
        if is_primary:
            self.setStyleSheet("""
                QPushButton {
                    background-color: #4d9fff;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 8px 15px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #3d8fee;
                }
                QPushButton:pressed {
                    background-color: #2d7fdd;
                }
            """)
        else:
            self.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #4d9fff;
                    border: none;
                    padding: 8px 15px;
                    font-weight: 500;
                    text-decoration: underline;
                }
                QPushButton:hover {
                    color: #3d8fee;
                }
                QPushButton:pressed {
                    color: #2d7fdd;
                }
            """)


class LoginDialog(QMainWindow):
    instance = None  # Static variable to hold the single instance

    def __init__(self):
        super().__init__()
        
        if LoginDialog.instance is not None:
            raise RuntimeError("Only one instance of LoginDialog is allowed")
        
        # Assign this instance to the static variable
        LoginDialog.instance = self
        
        # Initialize logger
        self.logger = AppLogger(__name__)
        
        self.setWindowTitle("TorqueByte Database")
        logo_path = resource_path('logo_2.png')
        self.setWindowIcon(QIcon(logo_path))
        self.resize(400, 600)  # More compact size

        # Dark theme for the entire window
        self.setStyleSheet("""
            QMainWindow {
                background-color: #141414;
            }
            QLabel {
                color: #ffffff;
            }
            QCheckBox {
                color: #888888;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border: 2px solid #2c2c2c;
                border-radius: 4px;
                background-color: #1a1a1a;
            }
            QCheckBox::indicator:checked {
                background-color: #4d9fff;
                border: 2px solid #4d9fff;
            }
            QCheckBox::indicator:hover {
                border: 2px solid #4d9fff;
            }
        """)

        # Load configuration
        self.config = configparser.ConfigParser()
        config_path = resource_path('config.ini')
        self.config.read(config_path)
        
        # Verify config has required sections without modifying the file
        self._validate_config()

        # Main widget and layout
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(15)

        # Logo
        self.label_logo = QLabel()
        pixmap = QPixmap(logo_path)
        scaled_pixmap = pixmap.scaled(
            100, 100, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self.label_logo.setPixmap(scaled_pixmap)
        self.label_logo.setAlignment(Qt.AlignCenter)

        # Welcome text
        welcome_label = QLabel("TorqueByte Database")
        welcome_label.setFont(QFont("Inter", 24, QFont.Bold))
        welcome_label.setAlignment(Qt.AlignCenter)

        subtitle_label = QLabel("Please sign in to continue")
        subtitle_label.setFont(QFont("Inter", 11))
        subtitle_label.setStyleSheet("color: #888888;")
        subtitle_label.setAlignment(Qt.AlignCenter)

        # Input fields
        self.input_user = ModernLineEdit(placeholder="Username")
        self.input_password = ModernLineEdit(placeholder="Password")
        self.input_password.setEchoMode(QLineEdit.Password)

        # Remember me checkbox
        self.remember_checkbox = QCheckBox("Remember me")
        self.remember_checkbox.setFont(QFont("Inter", 10))

        # Buttons
        self.button_login = ModernButton("Sign in", True)

        # Add widgets to main layout
        main_layout.addWidget(self.label_logo)
        main_layout.addSpacing(10)
        main_layout.addWidget(welcome_label)
        main_layout.addWidget(subtitle_label)
        main_layout.addSpacing(20)
        main_layout.addWidget(self.input_user)
        main_layout.addWidget(self.input_password)
        main_layout.addWidget(self.remember_checkbox)
        main_layout.addSpacing(20)
        main_layout.addWidget(self.button_login)
        main_layout.addStretch()

        self.setCentralWidget(main_widget)

        # Connect signals
        self.button_login.clicked.connect(self.handle_login)
        self.input_password.returnPressed.connect(self.handle_login)

        # Load saved credentials if they exist
        self.load_saved_credentials()

        # Center the window
        self.center_on_screen()

        # Ensure users table exists
        self.create_users_table()

    def closeEvent(self, event):
        """Reset the static instance variable when the dialog is closed."""
        LoginDialog.instance = None
        super().closeEvent(event)

    def center_on_screen(self):
        screen = QApplication.desktop().screenGeometry()
        window = self.geometry()
        x = (screen.width() - window.width()) // 2
        y = (screen.height() - window.height()) // 2
        self.move(x, y)

    def show_error_message(self, title, message):
        error_box = QMessageBox(self)
        error_box.setStyleSheet("""
            QMessageBox {
                background-color: #1a1a1a;
                color: #ffffff;
            }
            QMessageBox QLabel {
                color: #ffffff;
                font-size: 13px;
            }
            QPushButton {
                background-color: #4d9fff;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 6px 12px;
                min-width: 60px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3d8fee;
            }
        """)
        error_box.setWindowTitle(title)
        error_box.setText(message)
        error_box.setIcon(QMessageBox.Critical)
        error_box.exec_()

    def connect_db(self):
        try:
            db_name = self.config['database']['name']
            db_user = self.config['database']['user']
            db_password = self.config['database']['password']
            db_host = self.config['database']['host']
            db_port = self.config['database']['port']

            print(f"Attempting to connect to database {db_name} on {db_host}:{db_port}")
            conn = psycopg2.connect(
                dbname=db_name,
                user=db_user,
                password=db_password,
                host=db_host,
                port=db_port
            )
            print("Database connection successful")
            # Store the connection as an instance variable
            self.connection = conn
            return conn
        except psycopg2.OperationalError as e:
            error_msg = f"Could not connect to database: {e}"
            print(error_msg)
            QMessageBox.critical(
                self, "Database Connection Error",
                error_msg + "\nPlease check your database settings in config.ini"
            )
            self.connection = None
            return None
        except KeyError as e:
            error_msg = f"Missing database configuration: {e}"
            print(error_msg)
            QMessageBox.critical(
                self, "Configuration Error",
                error_msg + "\nPlease check your config.ini file"
            )
            self.connection = None
            return None
        except Exception as e:
            error_msg = f"Unexpected error connecting to database: {e}"
            print(error_msg)
            QMessageBox.critical(
                self, "Error",
                error_msg
            )
            self.connection = None
            return None

    def create_users_table(self):
        conn = self.connect_db()
        if not conn:
            return

        cursor = conn.cursor()
        try:
            # First check if the users table exists with the correct structure
            cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'users';
            """)
            existing_columns = [row[0] for row in cursor.fetchall()]
            required_columns = {'id', 'username', 'password_hash', 'role', 'created_by', 'created_at'}
            
            table_exists = bool(existing_columns)
            recreate_table = False
            
            # If table exists but doesn't have all required columns, drop it
            if existing_columns and not required_columns.issubset(set(existing_columns)):
                print("Users table exists but has wrong structure. Dropping and recreating...")
                recreate_table = True
            
            # Check if the role constraint includes piazzalista
            if table_exists and not recreate_table:
                cursor.execute("""
                    SELECT pg_get_constraintdef(oid) as constraint_def
                    FROM pg_constraint 
                    WHERE conname = 'users_role_check';
                """)
                constraint_result = cursor.fetchone()
                
                if constraint_result:
                    constraint_def = constraint_result[0]
                    if 'piazzalista' not in constraint_def:
                        print("Users table exists but role constraint is outdated. Updating constraint...")
                        # Update the constraint instead of dropping the whole table
                        cursor.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_check;")
                        cursor.execute("""
                            ALTER TABLE users 
                            ADD CONSTRAINT users_role_check 
                            CHECK (role IN ('admin', 'consulente_tecnico', 'direzione', 'cliente', 'piazzalista'));
                        """)
                        print("Updated role constraint to include 'piazzalista'")
                    else:
                        print("Role constraint already includes 'piazzalista'")
                else:
                    print("Role constraint missing. Adding constraint...")
                    cursor.execute("""
                        ALTER TABLE users 
                        ADD CONSTRAINT users_role_check 
                        CHECK (role IN ('admin', 'consulente_tecnico', 'direzione', 'cliente', 'piazzalista'));
                    """)
                    print("Added role constraint including 'piazzalista'")
            
            # Drop table if recreation is needed
            if recreate_table:
                cursor.execute("DROP TABLE users;")
                table_exists = False

            if not table_exists:
                # Create the users table with all required columns
                cursor.execute("""
                    CREATE TABLE users (
                        id SERIAL PRIMARY KEY,
                        username VARCHAR(50) UNIQUE NOT NULL,
                        password_hash TEXT NOT NULL,
                        role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'consulente_tecnico', 'direzione', 'cliente', 'piazzalista')),
                        created_by VARCHAR(50),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                print("Created users table successfully")

            # Check if admin user exists
            cursor.execute("SELECT COUNT(*) FROM users WHERE username = 'alex'")
            admin_exists = cursor.fetchone()[0] > 0
            
            if not admin_exists:
                # Create admin user with the correct password
                admin_password = '2580v'  # Using the correct password
                hashed_password = bcrypt.hashpw(admin_password.encode('utf-8'), bcrypt.gensalt())
                cursor.execute("""
                    INSERT INTO users (username, password_hash, role, created_by)
                    VALUES (%s, %s, %s, %s)
                """, ('alex', hashed_password.decode('utf-8'), 'admin', 'system'))
                print("Created admin user 'alex' successfully")
            else:
                # Update existing alex user's password if needed
                admin_password = '2580v'
                hashed_password = bcrypt.hashpw(admin_password.encode('utf-8'), bcrypt.gensalt())
                cursor.execute("""
                    UPDATE users 
                    SET password_hash = %s, role = 'admin'
                    WHERE username = 'alex'
                """, (hashed_password.decode('utf-8'),))
                print("Updated admin user 'alex' password")
            
            conn.commit()
            print("Database initialization completed successfully")
            
        except psycopg2.Error as e:
            print(f"Database error: {e}")
            QMessageBox.critical(
                self, "Database Error",
                f"Error initializing database: {e}"
            )
            conn.rollback()
        except Exception as e:
            print(f"Unexpected error: {e}")
            QMessageBox.critical(
                self, "Error",
                f"An unexpected error occurred: {e}"
            )
            conn.rollback()
        finally:
            cursor.close()
            conn.close()

    def load_saved_credentials(self):
        """Load saved credentials from keyring if they exist"""
        try:
            username = keyring.get_password("RctopcarDB", "username")
            if username:
                password = keyring.get_password("RctopcarDB", username)
                if password:
                    self.input_user.setText(username)
                    self.input_password.setText(password)
                    self.remember_checkbox.setChecked(True)
        except Exception as e:
            self.logger.error(f"Error loading saved credentials: {str(e)}")

    def save_credentials(self, username, password):
        """Save credentials to keyring"""
        try:
            keyring.set_password("RctopcarDB", "username", username)
            keyring.set_password("RctopcarDB", username, password)
        except Exception as e:
            self.logger.error(f"Error saving credentials: {str(e)}")

    def clear_saved_credentials(self):
        """Clear saved credentials from keyring"""
        try:
            username = keyring.get_password("RctopcarDB", "username")
            if username:
                keyring.delete_password("RctopcarDB", "username")
                keyring.delete_password("RctopcarDB", username)
        except Exception as e:
            self.logger.error(f"Error clearing saved credentials: {str(e)}")

    def handle_login(self):
        username = self.input_user.text()
        password = self.input_password.text()

        conn = self.connect_db()
        if not conn:
            return

        cursor = conn.cursor()
        cursor.execute("SELECT password_hash, role, COALESCE(user_group, 'B2B') as user_group FROM users WHERE username = %s", (username,))
        result = cursor.fetchone()

        if result:
            stored_hash, role, user_group = result
            if bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
                # Handle remember me
                if self.remember_checkbox.isChecked():
                    self.save_credentials(username, password)
                else:
                    self.clear_saved_credentials()

                # Log the successful login
                try:
                    from config_tab import log_user_login
                    log_user_login(conn, username, role)
                    self.logger.info(f"User {username} logged in successfully with role {role}")
                except Exception as e:
                    self.logger.error(f"Failed to log login activity: {str(e)}")

                # We have a valid login. Hide this dialog.
                self.hide()

                try:
                    # Initialize database-based configuration system
                    from database_config import init_database_config
                    db_config = init_database_config(conn)
                    print("✅ Database configuration system initialized")
                    
                    # Pass username, role, and user_group to MainWindow
                    self.main_window = MainWindow(conn, username, role, user_group)
                    self.main_window.show()
                    cursor.close()
                except Exception as e:
                    # Show detailed error if main window fails to open
                    import traceback
                    error_details = traceback.format_exc()
                    print(f"Error opening main window: {e}")
                    print(error_details)
                    
                    QMessageBox.critical(
                        self, 
                        "Error Opening Application", 
                        f"An error occurred while opening the main window:\n\n{str(e)}\n\nSee console for details."
                    )
                    # Reopen login window
                    cursor.close()
                    conn.close()
                    self.show()
            else:
                QMessageBox.warning(self, "Login Failed", "Invalid password.")
                cursor.close()
                conn.close()
        else:
            QMessageBox.warning(self, "Login Failed", "User does not exist.")
            cursor.close()
            conn.close()

    def open_create_user_dialog(self):
        create_user_dialog = CreateUserDialog(self)
        create_user_dialog.exec_()

    def _validate_config(self):
        """Validate the config has all required sections"""
        # Check if database section exists
        if 'database' not in self.config:
            print("Warning: 'database' section missing from config.ini")
            self.config['database'] = {
                'name': 'RctopcarDB1',
                'user': 'AlexDB',
                'password': '2580v',
                'host': '192.168.1.10', 
                'port': '5433'
            }
        
        # Check if security section exists
        if 'security' not in self.config:
            print("Warning: 'security' section missing from config.ini")
            self.config['security'] = {
                'master_password': '2510'  
            }


if __name__ == '__main__':
    app = QApplication(sys.argv)
    login_dialog = LoginDialog()
    login_dialog.show()
    sys.exit(app.exec_())
