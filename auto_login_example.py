# Example of how to integrate auto-login functionality in your main application
# This should be added to your main application startup code

import sys
from Aggiornamenti import Aggiornamenti

def main():
    """Main application entry point with auto-login support"""
    
    # Check if auto-login was requested after update
    if Aggiornamenti.is_auto_login_requested():
        print("Auto-login requested after update...")
        
        # Get auto-login information
        auto_login_info = Aggiornamenti.check_auto_login()
        
        if auto_login_info:
            username = auto_login_info.get('username')
            user_role = auto_login_info.get('user_role')
            
            print(f"Auto-logging in user: {username} with role: {user_role}")
            
            # Skip login screen and proceed directly to main application
            # Replace this with your actual main application initialization
            start_main_application(username, user_role, auto_login=True)
            return
        else:
            print("Auto-login information not found or expired, showing login screen")
    
    # Normal startup - show login screen
    show_login_screen()

def show_login_screen():
    """Show the normal login screen"""
    print("Showing login screen...")
    # Your existing login screen code goes here
    pass

def start_main_application(username, user_role, auto_login=False):
    """Start the main application with user already logged in"""
    print(f"Starting main application for user: {username}")
    
    if auto_login:
        print("✅ User automatically logged in after update")
        # You might want to show a brief notification that auto-login occurred
        # show_auto_login_notification()
    
    # Your existing main application initialization code goes here
    # Initialize database connection, UI, etc. with the logged-in user
    pass

def show_auto_login_notification():
    """Optional: Show a brief notification that auto-login occurred"""
    from PyQt5.QtWidgets import QMessageBox
    
    msg = QMessageBox()
    msg.setIcon(QMessageBox.Information)
    msg.setWindowTitle("Aggiornamento Completato")
    msg.setText("✅ Aggiornamento completato con successo!\nAccesso automatico effettuato.")
    msg.setStandardButtons(QMessageBox.Ok)
    msg.exec_()

if __name__ == "__main__":
    main()

# Alternative implementation using a class-based approach:

class MainApplication:
    def __init__(self):
        self.username = None
        self.user_role = None
        self.auto_login_mode = False
    
    def startup(self):
        """Application startup with auto-login support"""
        
        # Check for auto-login
        if Aggiornamenti.is_auto_login_requested():
            auto_login_info = Aggiornamenti.check_auto_login()
            
            if auto_login_info:
                self.username = auto_login_info.get('username')
                self.user_role = auto_login_info.get('user_role')
                self.auto_login_mode = True
                
                self.initialize_application()
                self.show_main_window()
                
                # Optional: Show notification
                self.show_auto_login_notification()
                return
        
        # Normal startup
        self.show_login_dialog()
    
    def show_login_dialog(self):
        """Show login dialog"""
        # Your login dialog code
        pass
    
    def initialize_application(self):
        """Initialize application components"""
        # Database connection, settings, etc.
        pass
    
    def show_main_window(self):
        """Show the main application window"""
        pass
    
    def show_auto_login_notification(self):
        """Show auto-login notification"""
        # Optional notification that auto-login occurred
        pass 