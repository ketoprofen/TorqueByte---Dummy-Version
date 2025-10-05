"""
Photo Management Widget
GUI widget for managing photos stored in the database
"""

import os
import sys
from typing import Optional, List, Dict, Any
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, 
    QScrollArea, QFrame, QGridLayout, QFileDialog, QMessageBox,
    QDialog, QTextEdit, QApplication, QSizePolicy, QMenu
)
from PyQt5.QtCore import Qt, QSize, pyqtSignal, QThread, pyqtSlot
from PyQt5.QtGui import QPixmap, QIcon, QFont
import io
from PIL import Image, ImageQt
from photo_storage import PhotoStorage

class PhotoThumbnail(QFrame):
    """Widget to display a photo thumbnail with controls"""
    
    photo_deleted = pyqtSignal(int)  # Emitted when photo is deleted
    photo_clicked = pyqtSignal(int)  # Emitted when photo is clicked
    
    def __init__(self, photo_info: Dict[str, Any], parent=None):
        super().__init__(parent)
        self.photo_info = photo_info
        self.storage = PhotoStorage()
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the thumbnail UI"""
        self.setFrameStyle(QFrame.Box)
        self.setLineWidth(1)
        self.setMaximumSize(200, 250)
        self.setMinimumSize(180, 230)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(5)
        
        # Photo label
        self.photo_label = QLabel()
        self.photo_label.setFixedSize(160, 120)
        self.photo_label.setAlignment(Qt.AlignCenter)
        self.photo_label.setStyleSheet("border: 1px solid gray;")
        self.photo_label.setCursor(Qt.PointingHandCursor)
        self.photo_label.mousePressEvent = self.on_photo_clicked
        
        # Load thumbnail
        self.load_thumbnail()
        
        # Filename label
        filename = self.photo_info['filename']
        if len(filename) > 20:
            filename = filename[:17] + "..."
        
        filename_label = QLabel(filename)
        filename_label.setAlignment(Qt.AlignCenter)
        filename_label.setWordWrap(True)
        
        # File info
        size_mb = round(self.photo_info['file_size'] / 1024 / 1024, 2)
        info_text = f"{size_mb} MB"
        if self.photo_info['upload_date']:
            date_str = self.photo_info['upload_date'].strftime("%d/%m/%Y")
            info_text += f"\n{date_str}"
        
        info_label = QLabel(info_text)
        info_label.setAlignment(Qt.AlignCenter)
        info_label.setFont(QFont("Arial", 8))
        info_label.setStyleSheet("color: gray;")
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.setSpacing(5)
        
        view_btn = QPushButton("View")
        view_btn.setMaximumWidth(70)
        view_btn.clicked.connect(self.view_photo)
        
        delete_btn = QPushButton("Delete")
        delete_btn.setMaximumWidth(70)
        delete_btn.setStyleSheet("QPushButton { background-color: #ff6b6b; color: white; }")
        delete_btn.clicked.connect(self.delete_photo)
        
        button_layout.addWidget(view_btn)
        button_layout.addWidget(delete_btn)
        
        # Add widgets to layout
        layout.addWidget(self.photo_label)
        layout.addWidget(filename_label)
        layout.addWidget(info_label)
        layout.addLayout(button_layout)
    
    def load_thumbnail(self):
        """Load and display photo thumbnail"""
        try:
            photo = self.storage.get_photo(self.photo_info['id'])
            if photo and photo['photo_data']:
                # Create thumbnail
                image = Image.open(io.BytesIO(photo['photo_data']))
                image.thumbnail((160, 120), Image.Resampling.LANCZOS)
                
                # Convert to Qt pixmap
                qt_image = ImageQt.ImageQt(image)
                pixmap = QPixmap.fromImage(qt_image)
                self.photo_label.setPixmap(pixmap)
            else:
                self.photo_label.setText("No Image")
                
        except Exception as e:
            print(f"Error loading thumbnail: {e}")
            self.photo_label.setText("Error\nLoading\nImage")
    
    def on_photo_clicked(self, event):
        """Handle photo click"""
        self.photo_clicked.emit(self.photo_info['id'])
    
    def view_photo(self):
        """View full-size photo"""
        self.photo_clicked.emit(self.photo_info['id'])
    
    def delete_photo(self):
        """Delete the photo after confirmation"""
        reply = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete '{self.photo_info['filename']}'?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if self.storage.delete_photo(self.photo_info['id']):
                self.photo_deleted.emit(self.photo_info['id'])
                QMessageBox.information(self, "Success", "Photo deleted successfully.")
            else:
                QMessageBox.critical(self, "Error", "Failed to delete photo.")

class PhotoViewer(QDialog):
    """Dialog to view full-size photos"""
    
    def __init__(self, photo_info: Dict[str, Any], parent=None):
        super().__init__(parent)
        self.photo_info = photo_info
        self.storage = PhotoStorage()
        self.setup_ui()
        self.load_photo()
    
    def setup_ui(self):
        """Set up the photo viewer UI"""
        self.setWindowTitle(f"Photo Viewer - {self.photo_info['filename']}")
        self.setMinimumSize(800, 600)
        
        layout = QVBoxLayout(self)
        
        # Scroll area for photo
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setAlignment(Qt.AlignCenter)
        
        self.photo_label = QLabel()
        self.photo_label.setAlignment(Qt.AlignCenter)
        self.photo_label.setMinimumSize(400, 300)
        
        scroll_area.setWidget(self.photo_label)
        
        # Info panel
        info_text = f"""
        <b>Filename:</b> {self.photo_info['filename']}<br>
        <b>Size:</b> {round(self.photo_info['file_size'] / 1024 / 1024, 2)} MB<br>
        <b>Type:</b> {self.photo_info['mime_type']}<br>
        <b>Upload Date:</b> {self.photo_info['upload_date'].strftime('%d/%m/%Y %H:%M') if self.photo_info['upload_date'] else 'Unknown'}
        """
        
        info_label = QLabel(info_text)
        info_label.setMaximumHeight(100)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        save_btn = QPushButton("Save As...")
        save_btn.clicked.connect(self.save_photo)
        
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        
        button_layout.addWidget(save_btn)
        button_layout.addStretch()
        button_layout.addWidget(close_btn)
        
        layout.addWidget(scroll_area)
        layout.addWidget(info_label)
        layout.addLayout(button_layout)
    
    def load_photo(self):
        """Load and display the full-size photo"""
        try:
            photo = self.storage.get_photo(self.photo_info['id'])
            if photo and photo['photo_data']:
                image = Image.open(io.BytesIO(photo['photo_data']))
                
                # Limit size for display
                max_size = 1200
                if image.width > max_size or image.height > max_size:
                    image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
                
                qt_image = ImageQt.ImageQt(image)
                pixmap = QPixmap.fromImage(qt_image)
                self.photo_label.setPixmap(pixmap)
                
                # Resize dialog to fit image
                image_size = pixmap.size()
                dialog_width = min(image_size.width() + 50, 1400)
                dialog_height = min(image_size.height() + 200, 1000)
                self.resize(dialog_width, dialog_height)
            else:
                self.photo_label.setText("Could not load photo")
                
        except Exception as e:
            print(f"Error loading photo: {e}")
            self.photo_label.setText(f"Error loading photo:\n{str(e)}")
    
    def save_photo(self):
        """Save photo to file"""
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Save Photo",
            self.photo_info['filename'],
            "Image Files (*.jpg *.jpeg *.png *.gif *.bmp);;All Files (*)"
        )
        
        if filename:
            if self.storage.save_photo_to_file(self.photo_info['id'], filename):
                QMessageBox.information(self, "Success", f"Photo saved to:\n{filename}")
            else:
                QMessageBox.critical(self, "Error", "Failed to save photo.")

class PhotoUploadThread(QThread):
    """Thread for uploading photos without blocking UI"""
    
    upload_finished = pyqtSignal(bool, str)  # success, message
    
    def __init__(self, record_id: int, file_paths: List[str], parent=None):
        super().__init__(parent)
        self.record_id = record_id
        self.file_paths = file_paths
        self.storage = PhotoStorage()
    
    def run(self):
        """Upload photos in background thread"""
        try:
            uploaded_count = 0
            total_count = len(self.file_paths)
            
            for file_path in self.file_paths:
                photo_id = self.storage.upload_photo(self.record_id, file_path)
                if photo_id:
                    uploaded_count += 1
            
            if uploaded_count == total_count:
                self.upload_finished.emit(True, f"Successfully uploaded {uploaded_count} photos.")
            elif uploaded_count > 0:
                self.upload_finished.emit(True, f"Uploaded {uploaded_count} of {total_count} photos. Some files may have failed.")
            else:
                self.upload_finished.emit(False, "Failed to upload any photos.")
                
        except Exception as e:
            self.upload_finished.emit(False, f"Upload error: {str(e)}")

class PhotoWidget(QWidget):
    """Main photo management widget"""
    
    def __init__(self, record_id: Optional[int] = None, parent=None):
        super().__init__(parent)
        self.record_id = record_id
        self.storage = PhotoStorage()
        self.setup_ui()
        self.refresh_photos()
    
    def setup_ui(self):
        """Set up the main UI"""
        layout = QVBoxLayout(self)
        
        # Header
        header_layout = QHBoxLayout()
        
        title_label = QLabel("Photos")
        title_label.setFont(QFont("Arial", 12, QFont.Bold))
        
        self.upload_btn = QPushButton("Upload Photos")
        self.upload_btn.clicked.connect(self.upload_photos)
        self.upload_btn.setEnabled(self.record_id is not None)
        
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh_photos)
        
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.upload_btn)
        header_layout.addWidget(self.refresh_btn)
        
        # Photo grid in scroll area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setMinimumHeight(300)
        
        self.photo_container = QWidget()
        self.photo_layout = QGridLayout(self.photo_container)
        self.photo_layout.setSpacing(10)
        
        self.scroll_area.setWidget(self.photo_container)
        
        # Status label
        self.status_label = QLabel("No photos")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: gray; font-style: italic;")
        
        layout.addLayout(header_layout)
        layout.addWidget(self.scroll_area)
        layout.addWidget(self.status_label)
    
    def set_record_id(self, record_id: int):
        """Set the record ID and refresh photos"""
        self.record_id = record_id
        self.upload_btn.setEnabled(record_id is not None)
        self.refresh_photos()
    
    def refresh_photos(self):
        """Refresh the photo display"""
        # Clear existing thumbnails
        for i in reversed(range(self.photo_layout.count())):
            self.photo_layout.itemAt(i).widget().setParent(None)
        
        if not self.record_id:
            self.status_label.setText("No record selected")
            return
        
        # Get photos for the current record
        photos = self.storage.get_photos_for_record(self.record_id)
        
        if not photos:
            self.status_label.setText("No photos for this record")
            return
        
        # Display thumbnails
        cols = 4  # Number of columns
        for i, photo in enumerate(photos):
            row = i // cols
            col = i % cols
            
            thumbnail = PhotoThumbnail(photo)
            thumbnail.photo_deleted.connect(self.on_photo_deleted)
            thumbnail.photo_clicked.connect(self.view_photo)
            
            self.photo_layout.addWidget(thumbnail, row, col)
        
        self.status_label.setText(f"{len(photos)} photo(s)")
    
    def upload_photos(self):
        """Upload new photos"""
        if not self.record_id:
            QMessageBox.warning(self, "Warning", "No record selected.")
            return
        
        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Select Photos",
            "",
            "Image Files (*.jpg *.jpeg *.png *.gif *.bmp);;All Files (*)"
        )
        
        if file_paths:
            # Upload in background thread
            self.upload_thread = PhotoUploadThread(self.record_id, file_paths)
            self.upload_thread.upload_finished.connect(self.on_upload_finished)
            self.upload_thread.start()
            
            # Disable upload button during upload
            self.upload_btn.setEnabled(False)
            self.upload_btn.setText("Uploading...")
    
    @pyqtSlot(bool, str)
    def on_upload_finished(self, success: bool, message: str):
        """Handle upload completion"""
        self.upload_btn.setEnabled(True)
        self.upload_btn.setText("Upload Photos")
        
        if success:
            QMessageBox.information(self, "Upload Complete", message)
            self.refresh_photos()
        else:
            QMessageBox.critical(self, "Upload Error", message)
    
    def on_photo_deleted(self, photo_id: int):
        """Handle photo deletion"""
        self.refresh_photos()
    
    def view_photo(self, photo_id: int):
        """View a photo in full size"""
        photo = self.storage.get_photo(photo_id)
        if photo:
            viewer = PhotoViewer(photo, self)
            viewer.exec_()

# Example usage and testing
if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Create test widget
    widget = PhotoWidget(record_id=1)
    widget.show()
    
    sys.exit(app.exec_())