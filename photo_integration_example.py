"""
Photo Integration Example
Shows how to integrate the photo widget into the existing TorqueByte application
"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, 
    QLabel, QLineEdit, QPushButton, QTextEdit, QApplication,
    QSplitter, QFrame
)
from PyQt5.QtCore import Qt
import sys
from photo_widget import PhotoWidget

class EnhancedRecordTab(QWidget):
    """
    Example of how to enhance an existing tab with photo functionality
    This demonstrates integration with the current vehicle record system
    """
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_record_id = None
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the enhanced tab UI"""
        main_layout = QHBoxLayout(self)
        
        # Create splitter for resizable panels
        splitter = QSplitter(Qt.Horizontal)
        
        # Left panel - existing vehicle form
        left_panel = self.create_vehicle_form()
        left_panel.setMinimumWidth(400)
        
        # Right panel - photo widget
        right_panel = self.create_photo_panel()
        right_panel.setMinimumWidth(300)
        
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        
        # Set initial splitter sizes (60% for form, 40% for photos)
        splitter.setSizes([600, 400])
        
        main_layout.addWidget(splitter)
    
    def create_vehicle_form(self):
        """Create the vehicle information form (existing functionality)"""
        form_widget = QFrame()
        form_widget.setFrameStyle(QFrame.StyledPanel)
        
        layout = QVBoxLayout(form_widget)
        
        # Title
        title_label = QLabel("Vehicle Information")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold; padding: 10px;")
        layout.addWidget(title_label)
        
        # Sample form fields (replace with your actual form)
        fields = [
            ("Targa:", "targa_edit"),
            ("Flotta:", "flotta_edit"),
            ("Marca:", "marca_edit"),
            ("Modello:", "modello_edit"),
            ("Telaio:", "telaio_edit"),
        ]
        
        self.form_fields = {}
        for label_text, field_name in fields:
            field_layout = QHBoxLayout()
            
            label = QLabel(label_text)
            label.setMinimumWidth(80)
            
            edit = QLineEdit()
            edit.textChanged.connect(self.on_form_data_changed)
            self.form_fields[field_name] = edit
            
            field_layout.addWidget(label)
            field_layout.addWidget(edit)
            layout.addLayout(field_layout)
        
        # Notes field
        notes_label = QLabel("Note:")
        self.notes_edit = QTextEdit()
        self.notes_edit.setMaximumHeight(100)
        self.notes_edit.textChanged.connect(self.on_form_data_changed)
        
        layout.addWidget(notes_label)
        layout.addWidget(self.notes_edit)
        
        # Action buttons
        button_layout = QHBoxLayout()
        
        self.save_btn = QPushButton("Save Vehicle")
        self.save_btn.clicked.connect(self.save_vehicle)
        self.save_btn.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; padding: 8px; }")
        
        self.load_btn = QPushButton("Load Vehicle")
        self.load_btn.clicked.connect(self.load_vehicle)
        
        button_layout.addWidget(self.save_btn)
        button_layout.addWidget(self.load_btn)
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        layout.addStretch()
        
        return form_widget
    
    def create_photo_panel(self):
        """Create the photo management panel"""
        photo_panel = QFrame()
        photo_panel.setFrameStyle(QFrame.StyledPanel)
        
        layout = QVBoxLayout(photo_panel)
        
        # Title
        title_label = QLabel("Vehicle Photos")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold; padding: 10px;")
        layout.addWidget(title_label)
        
        # Photo widget
        self.photo_widget = PhotoWidget()
        layout.addWidget(self.photo_widget)
        
        return photo_panel
    
    def on_form_data_changed(self):
        """Handle form data changes"""
        # This could trigger auto-save or validation
        pass
    
    def save_vehicle(self):
        """Save vehicle information (integrate with your existing save logic)"""
        # This is where you would integrate with your existing database save logic
        # For demonstration, we'll simulate saving and getting a record ID
        
        targa = self.form_fields['targa_edit'].text().strip()
        if not targa:
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Validation Error", "Targa is required.")
            return
        
        # Simulate saving to database and getting record ID
        # In your real implementation, this would be your actual database save logic
        self.current_record_id = hash(targa) % 10000  # Simulated record ID
        
        # Update photo widget with the record ID
        self.photo_widget.set_record_id(self.current_record_id)
        
        from PyQt5.QtWidgets import QMessageBox
        QMessageBox.information(self, "Success", f"Vehicle saved with ID: {self.current_record_id}")
    
    def load_vehicle(self):
        """Load vehicle information (integrate with your existing load logic)"""
        # This is where you would integrate with your existing database load logic
        # For demonstration, we'll simulate loading a record
        
        from PyQt5.QtWidgets import QInputDialog
        record_id, ok = QInputDialog.getInt(self, "Load Vehicle", "Enter Record ID:", 1, 1, 99999)
        
        if ok:
            # Simulate loading data
            self.current_record_id = record_id
            
            # Update form fields (in real implementation, load from database)
            self.form_fields['targa_edit'].setText(f"TEST{record_id}")
            self.form_fields['flotta_edit'].setText("FLOTTA_TEST")
            self.form_fields['marca_edit'].setText("FIAT")
            self.form_fields['modello_edit'].setText("PUNTO")
            
            # Update photo widget
            self.photo_widget.set_record_id(self.current_record_id)

class PhotoIntegrationDemo(QWidget):
    """
    Complete demo application showing photo integration
    """
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TorqueByte - Photo Integration Demo")
        self.setGeometry(100, 100, 1200, 800)
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the demo UI"""
        layout = QVBoxLayout(self)
        
        # Tab widget to demonstrate different integration approaches
        tab_widget = QTabWidget()
        
        # Tab 1: Enhanced record tab with integrated photos
        enhanced_tab = EnhancedRecordTab()
        tab_widget.addTab(enhanced_tab, "Vehicle + Photos")
        
        # Tab 2: Standalone photo manager
        standalone_photo_tab = PhotoWidget()
        tab_widget.addTab(standalone_photo_tab, "Photo Manager")
        
        layout.addWidget(tab_widget)

def integration_instructions():
    """Print integration instructions"""
    print("=== Photo Integration Instructions ===")
    print()
    print("To integrate photo storage into your existing TorqueByte application:")
    print()
    print("1. DATABASE SETUP:")
    print("   Run the migration script to update your database:")
    print("   > psql -d your_database -f photo_storage_migration.sql")
    print()
    print("2. IMPORT MODULES:")
    print("   Add these imports to your existing tab files:")
    print("   from photo_widget import PhotoWidget")
    print("   from photo_storage import PhotoStorage")
    print()
    print("3. INTEGRATION EXAMPLES:")
    print()
    print("   A) Add to existing tab (e.g., insert_tab.py):")
    print("      # In your tab's __init__ method:")
    print("      self.photo_widget = PhotoWidget()")
    print("      your_layout.addWidget(self.photo_widget)")
    print()
    print("      # When saving a record:")
    print("      record_id = your_save_logic()  # Your existing save")
    print("      self.photo_widget.set_record_id(record_id)")
    print()
    print("   B) Add as a new tab in main_window.py:")
    print("      photo_tab = PhotoWidget()")
    print("      self.tab_widget.addTab(photo_tab, 'Photos')")
    print()
    print("   C) Add to existing record view/edit forms:")
    print("      # Create a splitter or add below existing fields")
    print("      photo_section = PhotoWidget(record_id=self.current_record_id)")
    print("      your_form_layout.addWidget(photo_section)")
    print()
    print("4. SPECIFIC FILES TO MODIFY:")
    print("   - insert_tab.py: Add photo upload when inserting new vehicles")
    print("   - aggiorna_dati_god.py: Add photo viewing when updating records")
    print("   - main_window.py: Add photo tab or integrate into existing tabs")
    print()
    print("5. EXAMPLE INTEGRATION CODE:")
    print("   See photo_integration_example.py for complete examples")

if __name__ == "__main__":
    # Show integration instructions
    integration_instructions()
    print("\n" + "="*60)
    print("Starting Photo Integration Demo...")
    print("="*60 + "\n")
    
    # Start demo application
    app = QApplication(sys.argv)
    
    demo = PhotoIntegrationDemo()
    demo.show()
    
    sys.exit(app.exec_())