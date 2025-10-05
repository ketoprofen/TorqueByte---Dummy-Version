import configparser
from PyQt5.QtWidgets import (
    QDialog, QLabel, QLineEdit, QPushButton, QVBoxLayout, 
    QMessageBox, QComboBox, QHBoxLayout
)
from PyQt5.QtGui import QFont
import bcrypt
import psycopg2

class CreateUserDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Crea Utente")
        self.setStyleSheet("""
            QDialog {
                background-color: #141414;
            }
            QLabel {
                color: #ffffff;
            }
            QComboBox {
                border: 2px solid #2c2c2c;
                border-radius: 8px;
                padding: 8px 15px;
                background-color: #1a1a1a;
                color: #ffffff;
                selection-background-color: #404040;
            }
            QComboBox:hover {
                border: 2px solid #4d9fff;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                image: url(down_arrow.png);
                width: 12px;
                height: 12px;
            }
        """)

        # Load the master password from the config.ini file
        config = configparser.ConfigParser()
        config.read('config.ini')
        self.master_password = config['security']['master_password']

        # Create widgets for user creation
        self.label_master_password = QLabel("Password Master:", self)
        self.label_master_password.setFont(QFont("Inter", 10))
        self.input_master_password = QLineEdit(self)
        self.input_master_password.setEchoMode(QLineEdit.Password)
        self.input_master_password.setFont(QFont("Inter", 10))
        self.input_master_password.setStyleSheet("""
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

        self.label_new_user = QLabel("Nome Utente:", self)
        self.label_new_user.setFont(QFont("Inter", 10))
        self.input_new_user = QLineEdit(self)
        self.input_new_user.setFont(QFont("Inter", 10))
        self.input_new_user.setStyleSheet("""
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

        self.label_new_password = QLabel("Password:", self)
        self.label_new_password.setFont(QFont("Inter", 10))
        self.input_new_password = QLineEdit(self)
        self.input_new_password.setEchoMode(QLineEdit.Password)
        self.input_new_password.setFont(QFont("Inter", 10))
        self.input_new_password.setStyleSheet("""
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

        # Add role selection
        self.label_role = QLabel("Ruolo Utente:", self)
        self.label_role.setFont(QFont("Inter", 10))
        self.role_combo = QComboBox(self)
        self.role_combo.setFont(QFont("Inter", 10))
        
        # Add group selection
        self.label_group = QLabel("Gruppo:", self)
        self.label_group.setFont(QFont("Inter", 10))
        self.group_combo = QComboBox(self)
        self.group_combo.setFont(QFont("Inter", 10))
        self.group_combo.setStyleSheet("""
            QComboBox {
                border: 2px solid #2c2c2c;
                border-radius: 8px;
                padding: 8px 15px;
                background-color: #1a1a1a;
                color: #ffffff;
                selection-background-color: #404040;
            }
            QComboBox:hover {
                border: 2px solid #4d9fff;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                image: url(down_arrow.png);
                width: 12px;
                height: 12px;
            }
        """)
        
        # Add group options
        self.group_combo.addItem('B2B')
        self.group_combo.addItem('B2C') 
        self.group_combo.addItem('MAGAZZINO')
        self.group_combo.addItem('PIAZZALE')
        
        # Get the current user's role and username
        self.current_user = self.parent().current_user if hasattr(self.parent(), 'current_user') else None
        self.current_role = self.parent().current_role if hasattr(self.parent(), 'current_role') else None
        
        # Add roles based on permissions
        if self.current_role == 'admin' and self.current_user == 'alex':
            # Super admin can create all roles including admin
            self.role_combo.addItem('consulente_tecnico')
            self.role_combo.addItem('admin')
            self.role_combo.addItem('direzione')
            self.role_combo.addItem('piazzalista')
            self.role_combo.addItem('cliente')
        elif self.current_role == 'admin':
            # Other admins can create all roles except admin
            self.role_combo.addItem('consulente_tecnico')
            self.role_combo.addItem('direzione')
            self.role_combo.addItem('piazzalista')
            self.role_combo.addItem('cliente')
        else:
            # Non-admins can only create basic roles
            self.role_combo.addItem('consulente_tecnico')
            self.role_combo.addItem('piazzalista')
            self.role_combo.addItem('cliente')

        self.button_create = QPushButton("Crea Utente", self)
        self.button_create.setFont(QFont("Inter", 10))
        self.button_create.setStyleSheet("""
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
        self.button_create.clicked.connect(self.create_user)

        # Create layout
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        layout.addWidget(self.label_master_password)
        layout.addWidget(self.input_master_password)
        layout.addWidget(self.label_new_user)
        layout.addWidget(self.input_new_user)
        layout.addWidget(self.label_new_password)
        layout.addWidget(self.input_new_password)
        layout.addWidget(self.label_role)
        layout.addWidget(self.role_combo)
        layout.addWidget(self.label_group)
        layout.addWidget(self.group_combo)
        layout.addWidget(self.button_create)

        self.setLayout(layout)

    def create_user(self):
        # Check if master password is correct
        master_password_input = self.input_master_password.text()
        new_username = self.input_new_user.text().strip()  # Remove whitespace
        new_password = self.input_new_password.text()
        selected_role = self.role_combo.currentText()
        selected_group = self.group_combo.currentText()

        if master_password_input != self.master_password:
            QMessageBox.warning(self, "Autorizzazione Fallita", "Password master non valida. Non sei autorizzato a creare utenti.")
            return

        if not new_username or not new_password:
            QMessageBox.warning(self, "Errore Input", "Nome utente e password sono obbligatori.")
            return

        # Validate username
        if len(new_username) < 3:
            QMessageBox.warning(self, "Errore Input", "Il nome utente deve essere di almeno 3 caratteri.")
            return

        if not new_username.isalnum():
            QMessageBox.warning(self, "Errore Input", "Il nome utente deve contenere solo lettere e numeri.")
            return

        # Check if the current user has permission to create users with the selected role
        if selected_role == 'admin' and (self.current_role != 'admin' or self.current_user != 'alex'):
            QMessageBox.warning(self, "Permesso Negato", "Solo l'admin Alex può creare altri amministratori.")
            return

        # Hash the password
        hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())

        # Insert the new user into the database
        conn = self.parent().connect_db()
        if not conn:
            return  # Stop if connection fails

        cursor = conn.cursor()

        try:
            # First check if username exists
            cursor.execute("SELECT username FROM users WHERE username = %s", (new_username,))
            if cursor.fetchone():
                QMessageBox.warning(self, "Errore", f"Nome utente '{new_username}' già esistente. Scegli un nome diverso.")
                return

            # Get the current user's username for created_by field
            current_user = self.current_user if self.current_user else 'system'
            
            cursor.execute("""
                INSERT INTO users (username, password_hash, role, user_group, created_by)
                VALUES (%s, %s, %s, %s, %s)
            """, (new_username, hashed_password.decode('utf-8'), selected_role, selected_group, current_user))
            
            conn.commit()
            QMessageBox.information(self, "Successo", f"Utente '{new_username}' creato con successo con ruolo '{selected_role}' e gruppo '{selected_group}'!")
            self.close()
        except psycopg2.Error as e:
            conn.rollback()
            error_msg = str(e)
            if "duplicate key" in error_msg.lower():
                QMessageBox.warning(self, "Errore", f"Nome utente '{new_username}' già esistente. Scegli un nome diverso.")
            else:
                QMessageBox.critical(self, "Errore Database", f"Errore nella creazione dell'utente: {e}")
        finally:
            cursor.close()
            conn.close()
