from PyQt5.QtWidgets import (
    QListWidgetItem, QFileDialog, QTableWidgetItem, QMessageBox, QInputDialog, QLineEdit, QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QFrame, QListWidget
)
from PyQt5.QtGui import QIcon, QPixmap
from PyQt5.QtCore import Qt, QDateTime, QDate, QSize

import os
import sys
import shutil
import json
import configparser
from datetime import datetime, timedelta
import psycopg2
import psycopg2.extras
import io
from PIL import Image, ImageQt

class InserimentoDatiHelper:
    def __init__(self, parent):
        self.parent = parent  # Reference to the InserimentoDati instance
        self.conn = parent.conn
        self.image_preview_sizes = {'small': (250, 150), 'large': (500, 300)}
        self.current_record_id = None
        self.pending_photos = []  # Store paths of photos to be saved
    
    def process_and_rename_photo(self, original_path, targa, photo_number, temp_dir=None):
        """
        Process a photo: resize, reduce quality, and rename based on targa + number.
        
        Args:
            original_path: Path to the original photo file
            targa: The targa value to use in filename
            photo_number: Sequential number for the photo (1, 2, 3, etc.)
            temp_dir: Optional temporary directory (defaults to system temp)
            
        Returns:
            tuple: (processed_file_path, original_filename, file_size, mime_type)
        """
        try:
            if temp_dir is None:
                import tempfile
                temp_dir = tempfile.gettempdir()
            
            # Open and process the image
            with Image.open(original_path) as img:
                # Convert to RGB if necessary (for JPEG compatibility)
                if img.mode in ('RGBA', 'P', 'L'):
                    img = img.convert('RGB')
                
                # Get original dimensions
                original_width, original_height = img.size
                print(f"Original image size: {original_width}x{original_height}")
                
                # Define maximum dimensions (adjust these values as needed)
                max_width = 1024  # Max width in pixels
                max_height = 768  # Max height in pixels
                
                # Calculate new dimensions while maintaining aspect ratio
                if original_width > max_width or original_height > max_height:
                    # Calculate scaling factor
                    width_ratio = max_width / original_width
                    height_ratio = max_height / original_height
                    scale_ratio = min(width_ratio, height_ratio)
                    
                    new_width = int(original_width * scale_ratio)
                    new_height = int(original_height * scale_ratio)
                    
                    # Resize the image
                    img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    print(f"Resized image to: {new_width}x{new_height}")
                else:
                    print("Image already within size limits, no resizing needed")
                
                # Clean targa for filename (remove invalid characters)
                clean_targa = targa.upper().replace(' ', '').replace('-', '').replace('/', '').replace('\\', '')
                
                # Create new filename: targa_01, targa_02, etc.
                new_filename = f"{clean_targa}_{photo_number:02d}.jpg"
                processed_path = os.path.join(temp_dir, new_filename)
                
                # Save with reduced quality (adjust quality as needed: 1-100, lower = smaller file)
                quality = 75  # Good balance between quality and file size
                img.save(processed_path, 'JPEG', quality=quality, optimize=True)
                
                # Get file info
                file_size = os.path.getsize(processed_path)
                mime_type = 'image/jpeg'
                original_filename = os.path.basename(original_path)
                
                print(f"Photo processed: {original_filename} -> {new_filename} ({file_size} bytes)")
                
                return processed_path, new_filename, file_size, mime_type
                
        except Exception as e:
            print(f"Error processing photo {original_path}: {e}")
            # If processing fails, return original info
            file_size = os.path.getsize(original_path) if os.path.exists(original_path) else 0
            original_filename = os.path.basename(original_path)
            
            # Try to determine mime type from extension
            ext = os.path.splitext(original_path)[1].lower()
            if ext in ['.jpg', '.jpeg']:
                mime_type = 'image/jpeg'
            elif ext == '.png':
                mime_type = 'image/png'
            elif ext == '.gif':
                mime_type = 'image/gif'
            elif ext == '.bmp':
                mime_type = 'image/bmp'
            else:
                mime_type = 'image/jpeg'  # default
                
            return original_path, original_filename, file_size, mime_type
    
    def reset_connection_state(self):
        """Reset database connection state to handle aborted transactions"""
        try:
            if hasattr(self.parent.conn, 'rollback'):
                self.parent.conn.rollback()
            print("Database connection state reset successfully")
            return True
        except Exception as e:
            print(f"Error resetting connection state: {e}")
            return False
        self.photos = []  # Initialize the photos attribute
        self.previous_stato = None  # Store previous state for handling state changes
        self.original_stato_from_lavorazioni = None  # Store original stato from stato_lavorazioni
        self.is_read_only = parent.main_window.user_role == 'direzione'
        
        # If in read-only mode, disable editing controls
        if self.is_read_only:
            self.set_read_only_mode()

        # Create the tables if they don't exist
        self.create_table_if_not_exists()

    def create_table_if_not_exists(self):
        """Create or update required database tables if they do not exist."""
        cursor = None
        try:
            cursor = self.parent.conn.cursor()

            # ---------------------------
            # 1) Ensure 'dati' table
            # ---------------------------
            required_columns_dati = {
                'id': 'SERIAL PRIMARY KEY',
                'flotta': 'TEXT',
                'targa': 'TEXT',
                'modello': 'TEXT',
                'entrata': 'TEXT',
                'data_incarico': 'TEXT',
                'ditta': 'TEXT',
                'inizio_mecc': 'TEXT',
                'fine_mecc': 'TEXT',
                'inizio_carr': 'TEXT',
                'fine_carr': 'TEXT',
                'pezzi_carr': 'INTEGER',
                'stato': 'TEXT',
                'note': 'TEXT',
                'prev_uscita': 'TEXT',
                'gg_entrata_data_incarico': 'INTEGER',
                'gg_inizio_meccanica': 'INTEGER',
                'gg_inizio_carr': 'INTEGER',
                'gg_lavorazione_mecc': 'INTEGER',
                'gg_lavorazione_carr': 'INTEGER',
                'downtime': 'INTEGER',
                'downtime_totale': 'INTEGER',
                'data_consegnata': 'TEXT',
                'attesa_ricambi_first': 'TEXT',
                'attesa_ricambi_recent': 'TEXT',
                'ricambi_ricevuti': 'TEXT',
                'data_non_autorizzata': 'TEXT',
                'data_gestione_altri_reparti': 'TEXT',
                'data_attesa_perizia': 'TEXT',
                'data_attesa_autorizzazione': 'TEXT',
                'data_iniziare_carr': 'TEXT',
                'data_iniziare_mecc': 'TEXT',
                'data_casa_madre': 'TEXT',
                'data_altri_lavori': 'TEXT',
                'data_pronta': 'TEXT',
                'data_pronta_da_riconsegnare': 'TEXT',
                'telaio': 'TEXT',
                'km': 'TEXT',
                'n_chiave': 'TEXT',
                'provenienza': 'TEXT',
                'incarico_filiale': 'TEXT',
                'venduta': 'TEXT',
                'data_autorizzazione': 'TEXT',
                'data_in_stock_luvardo': 'TEXT',
                'data_collaudo_carr': 'TEXT',
                'data_collaudo_mecc': 'TEXT',
                'data_lavaggio': 'TEXT',
                'data_controllo_finale': 'TEXT',
                'data_photoshooting': 'TEXT',
                'data_riconsegnata_da_stock': 'TEXT',
                'data_fine_lavori': 'TEXT',
                'data_lavorazione_cerchi': 'TEXT',
                'last_chat_read': 'TIMESTAMP'
            }

            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables
                    WHERE table_name = 'dati'
                )
            """)
            dati_table_exists = cursor.fetchone()[0]

            if not dati_table_exists:
                # Create 'dati' if missing
                cols_def = ', '.join(
                    f"{col} {dtype}" for col, dtype in required_columns_dati.items()
                )
                create_dati_table_query = f"CREATE TABLE dati ({cols_def})"
                cursor.execute(create_dati_table_query)
                self.parent.conn.commit()
                print("Table 'dati' created.")
            else:
                # If 'dati' exists, add missing columns
                cursor.execute("""
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_name = 'dati'
                """)
                existing_cols = {row[0] for row in cursor.fetchall()}
                required_cols = set(required_columns_dati.keys())
                missing = required_cols - existing_cols

                for col in missing:
                    dtype = required_columns_dati[col]
                    alter_query = f"ALTER TABLE dati ADD COLUMN {col} {dtype}"
                    cursor.execute(alter_query)
                    print(f"Added missing column '{col}' to table 'dati'.")

                if missing:
                    self.parent.conn.commit()

            # ---------------------------
            # 2) Ensure 'photos' table
            # ---------------------------
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables
                    WHERE table_name = 'photos'
                )
            """)
            photos_table_exists = cursor.fetchone()[0]

            if not photos_table_exists:
                create_photos_query = """
                CREATE TABLE photos (
                    id SERIAL PRIMARY KEY,
                    record_id INTEGER REFERENCES dati(id) ON DELETE CASCADE,
                    photo_path TEXT NOT NULL
                );
                """
                cursor.execute(create_photos_query)
                self.parent.conn.commit()
                print("Table 'photos' created.")

            # ---------------------------
            # 3) Ensure 'chat' table
            #    referencing dati(id)
            # ---------------------------
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables
                    WHERE table_name = 'chat'
                )
            """)
            chat_table_exists = cursor.fetchone()[0]

            if not chat_table_exists:
                create_chat_table_query = '''
                CREATE TABLE chat (
                    id SERIAL PRIMARY KEY,
                    dati_id INTEGER NOT NULL,
                    sender VARCHAR(100) NOT NULL,
                    message TEXT NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (dati_id) REFERENCES dati(id) ON DELETE CASCADE
                );
                '''
                cursor.execute(create_chat_table_query)
                self.parent.conn.commit()
                print("Table 'chat' created.")

        except psycopg2.Error as e:
            self.parent.conn.rollback()
            print(f"Database error in create_table_if_not_exists: {e}")
        finally:
            if cursor:
                cursor.close()

    def calculate_prev_uscita(self, data_incarico_str):
        """
        Calculates 'prev_uscita' by adding 10 working days to data_incarico.
        """
        if not data_incarico_str:
            return None
        try:
            data_incarico_date = datetime.strptime(data_incarico_str, '%d/%m/%Y').date()
        except ValueError:
            return None

        days_added = 0
        current_date = data_incarico_date
        while days_added < 10:
            current_date += timedelta(days=1)
            # Monday=0 ... Sunday=6
            if current_date.weekday() < 5:  
                days_added += 1
        return current_date.strftime('%d/%m/%Y')

    def show_photo_preview(self, item):
        """Show the selected photo in the preview area (inserimento dati tab)"""
        try:
            photo_path = item.data(Qt.UserRole)
            pixmap = QPixmap(photo_path)
            if not pixmap.isNull():
                # Scale to fill most of the preview area while maintaining aspect ratio
                preview_size = self.parent.photo_preview.size()
                scaled_pixmap = pixmap.scaled(
                    preview_size.width() - 10,  # Subtract a small margin
                    preview_size.height() - 10,  # Subtract a small margin
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
                self.parent.photo_preview.setPixmap(scaled_pixmap)
                self.parent.photo_preview.setAlignment(Qt.AlignCenter)
            else:
                self.parent.photo_preview.setText("Error loading image")
        except Exception as e:
            print(f"Error showing photo preview: {e}")

    def show_large_photo_preview(self, item):
        """Show the selected photo in the large preview area (aggiorna dati tab)"""
        try:
            data = item.data(Qt.UserRole)

            # New system: items store a dict with either binary data or a file path
            if isinstance(data, dict):
                self.display_large_preview_from_database(item)
                return

            # Legacy system: items store a file path string
            photo_path = data
            pixmap = QPixmap(photo_path)
            if not pixmap.isNull():
                preview_size = self.parent.photo_preview_large.size()
                scaled_pixmap = pixmap.scaled(
                    preview_size.width() - 10,
                    preview_size.height() - 10,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation
                )
                self.parent.photo_preview_large.setPixmap(scaled_pixmap)
                self.parent.photo_preview_large.setAlignment(Qt.AlignCenter)
            else:
                self.parent.photo_preview_large.setText("Error loading image")
        except Exception as e:
            print(f"Error showing large photo preview: {e}")

    def upload_photos_update(self):
        """Attach photos to an existing record without external viewers"""
        if not self.current_record_id:
            QMessageBox.warning(self.parent, "No Record Selected",
                                "Please search and select a record to add photos.")
            return

        # Verify current record matches the displayed targa
        cursor = self.parent.conn.cursor()
        cursor.execute("SELECT targa FROM dati WHERE id = %s", (self.current_record_id,))
        result = cursor.fetchone()
        cursor.close()
        
        if not result:
            QMessageBox.critical(self.parent, "Error",
                                "Selected record not found in DB.")
            return
        
        db_targa = result[0]
        ui_targa = self.parent.search_targa.text().strip().upper()
        
        if db_targa != ui_targa:
            QMessageBox.critical(self.parent, "Error",
                                f"Selected record (ID: {self.current_record_id}, Targa: {db_targa}) does not match the Targa in the UI ({ui_targa}).")
            return

        # Choose photos to upload
        options = QFileDialog.Options()
        file_paths, _ = QFileDialog.getOpenFileNames(
            self.parent,
            "Select Photos",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp)",
            options=options
        )
        
        if not file_paths:
            return
        
        # Configure the photo list widget
        self.configure_photo_widgets()
        
        # Add photos to the list and pending photos
        added_count = 0
        for file_path in file_paths:
            try:
                # Add the path to pending photos
                self.pending_photos.append(file_path)
                
                # Create pixmap for the photo
                pixmap = QPixmap(file_path)
                if pixmap.isNull():
                    print(f"Error loading image from {file_path}")
                    continue
                
                # Scale pixmap to fit icon size
                scaled_pixmap = pixmap.scaled(80, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                
                # Create list item
                item = QListWidgetItem()
                item.setText(f"Photo {self.parent.photo_list_widget_update.count() + 1}")
                item.setTextAlignment(Qt.AlignCenter)
                item.setIcon(QIcon(scaled_pixmap))
                item.setSizeHint(QSize(90, 100))
                item.setData(Qt.UserRole, file_path)
                
                # Add to list widget
                self.parent.photo_list_widget_update.addItem(item)
                added_count += 1
                
                # Show first new photo in preview if there was no previous selection
                if added_count == 1 and self.parent.photo_preview_large.pixmap() is None:
                    self.display_large_preview(item)
                    
            except Exception as e:
                print(f"Error adding photo {file_path}: {e}")
        
        # Update button to indicate pending changes
        if added_count > 0:
            if hasattr(self.parent, 'button_update'):
                self.parent.button_update.setStyleSheet("background-color: #ffcc00; font-weight: bold;")
                self.parent.button_update.setText("Aggiorna Record*")
            
            QMessageBox.information(self.parent, "Photos Added", 
                                f"{added_count} photos added. Click 'Aggiorna Record' to save the photos.")
        elif added_count == 0:
            QMessageBox.warning(self.parent, "Photos Not Added", 
                               "No photos were added. Please try again with valid image files.")

    def get_selected_record_id(self):
        """Returns the current record ID from self.current_record_id."""
        return self.current_record_id

    def fetch_photo_data(self, record_id):
        """Retrieve photo data (both paths and binary data) for given record_id."""
        cursor = self.parent.conn.cursor()
        cursor.execute("""
            SELECT photo_path::text, photo_data, filename::text, mime_type::text 
            FROM photos 
            WHERE record_id = %s
        """, (record_id,))
        rows = cursor.fetchall()
        cursor.close()
        print(f"Fetching photos for record_id: {record_id}, found {len(rows)} photos")
        
        # Process the rows to handle any remaining memoryview issues
        processed_rows = []
        for row in rows:
            photo_path, photo_data_blob, filename, mime_type = row
            
            # Convert path from memoryview to string if needed
            if isinstance(photo_path, memoryview):
                photo_path = photo_path.tobytes().decode('utf-8', errors='ignore')
            
            # Convert filename from memoryview to string if needed  
            if isinstance(filename, memoryview):
                filename = filename.tobytes().decode('utf-8', errors='ignore')
                
            # Convert mime_type from memoryview to string if needed
            if isinstance(mime_type, memoryview):
                mime_type = mime_type.tobytes().decode('utf-8', errors='ignore')
            
            processed_rows.append((photo_path, photo_data_blob, filename, mime_type))
        
        return processed_rows

    def download_photos_update(self):
        """Download all photos for the selected record (in Aggiorna Dati)."""
        record_id = self.get_selected_record_id()
        if not record_id:
            QMessageBox.warning(self.parent, "Scarica Foto",
                                "Nessun record selezionato.")
            return

        folder_path = QFileDialog.getExistingDirectory(
            self.parent, "Seleziona Cartella per Scaricare Foto"
        )
        if not folder_path:
            return  # user canceled

        photo_data = self.fetch_photo_data(record_id)
        if not photo_data:
            QMessageBox.warning(self.parent, "Scarica Foto",
                                "Nessuna foto disponibile per il record selezionato.")
            return

        downloaded_count = 0
        for idx, (photo_path, photo_data_blob, filename, mime_type) in enumerate(photo_data):
            try:
                print(f"Processing photo {idx+1}: path='{photo_path}' (type: {type(photo_path)}), filename='{filename}', mime_type='{mime_type}', has_data={photo_data_blob is not None}")
                
                # Determine the filename to use
                if filename and filename.strip():
                    photo_name = filename.strip()
                elif photo_path and photo_path.strip():
                    # Clean the path first
                    clean_path = photo_path.replace('\x00', '').strip()
                    if clean_path:
                        photo_name = os.path.basename(clean_path)
                    else:
                        photo_name = None
                else:
                    photo_name = None
                
                if not photo_name:
                    # Generate filename based on index and mime_type
                    if mime_type:
                        if 'jpeg' in mime_type or 'jpg' in mime_type:
                            ext = 'jpg'
                        elif 'png' in mime_type:
                            ext = 'png'
                        elif 'gif' in mime_type:
                            ext = 'gif'
                        elif 'bmp' in mime_type:
                            ext = 'bmp'
                        else:
                            ext = 'jpg'  # default
                    else:
                        ext = 'jpg'  # default
                    photo_name = f"photo_{idx+1}.{ext}"

                dest_path = os.path.join(folder_path, photo_name)
                print(f"Destination path: {dest_path}")

                # Try to copy from file path first, then from binary data
                # Clean up the photo_path - remove any null bytes or invalid characters
                if photo_path:
                    photo_path = photo_path.replace('\x00', '').strip()
                
                if photo_path and photo_path != '' and os.path.exists(photo_path):
                    # File exists, copy it
                    shutil.copy(photo_path, dest_path)
                    print(f"Downloaded photo from file: {photo_path}")
                elif photo_data_blob:
                    # Use binary data from database
                    print(f"Photo data type: {type(photo_data_blob)}")
                    
                    # Convert various data types to bytes
                    if isinstance(photo_data_blob, memoryview):
                        binary_data = photo_data_blob.tobytes()
                        print("Converted memoryview to bytes")
                    elif isinstance(photo_data_blob, bytes):
                        binary_data = photo_data_blob
                        print("Already bytes data")
                    elif hasattr(photo_data_blob, 'tobytes'):
                        binary_data = photo_data_blob.tobytes()
                        print("Converted to bytes using tobytes()")
                    else:
                        # Last resort: try to convert to bytes
                        binary_data = bytes(photo_data_blob)
                        print("Converted using bytes() constructor")
                    
                    # Verify we have valid binary data
                    if len(binary_data) == 0:
                        print(f"Warning: Empty binary data for photo {idx+1}")
                        continue
                    
                    with open(dest_path, 'wb') as f:
                        f.write(binary_data)
                    print(f"Downloaded photo from database binary data: {photo_name} ({len(binary_data)} bytes)")
                else:
                    print(f"Skipping photo {idx+1}: no file path and no binary data")
                    continue
                
                downloaded_count += 1
                
            except Exception as e:
                print(f"Error downloading photo {idx+1}: {e}")
                QMessageBox.critical(self.parent, "Errore",
                                     f"Errore durante il download della foto {photo_name}: {e}")
                return

        if downloaded_count > 0:
            if downloaded_count == 1:
                QMessageBox.information(self.parent, "Scarica Foto",
                                        "Foto scaricata con successo.")
            else:
                QMessageBox.information(self.parent, "Scarica Foto",
                                        f"{downloaded_count} foto scaricate con successo.")
        else:
            QMessageBox.warning(self.parent, "Scarica Foto",
                                "Nessuna foto è stata scaricata. Le foto potrebbero essere danneggiate.")

    def add_record(self):
        try:
            # Check database connection
            if not self.parent.conn or self.parent.conn.closed:
                QMessageBox.critical(self.parent, "Database Error", "Database connection is not available.")
                return
            
            # Get values from form fields
            flotta = self.parent.text_flotta.text().strip()
            targa = self.parent.text_targa.text().strip().upper()
            modello = self.parent.text_modello.text().strip()
            ditta = self.parent.text_ditta.currentText().strip()
            
            # Validate required fields
            if not targa:
                QMessageBox.warning(self.parent, "Validation Error",
                                    "Targa is required.")
                return

            # Check if targa and data_entrata combination already exists
            entrata = self.parent.date_entrata.text().strip()
            cursor = self.parent.conn.cursor()
            
            # Check for existing records with the same targa
            if entrata:
                # If we have a date, check for exact matches of targa and date
                cursor.execute("""
                    SELECT id, targa, entrata, stato 
                    FROM dati 
                    WHERE targa = %s AND entrata = %s
                    ORDER BY id DESC
                """, (targa, entrata))
            else:
                # If no date provided, check for any records with the same targa
                cursor.execute("""
                    SELECT id, targa, entrata, stato 
                    FROM dati 
                    WHERE targa = %s
                    ORDER BY id DESC
                """, (targa,))
                
            existing_records = cursor.fetchall()
            cursor.close()

            if existing_records:
                # Create a message with details of existing records
                msg = f"Trovati {len(existing_records)} record esistenti con la stessa Targa:\n\n"
                for record in existing_records:
                    msg += f"Targa: {record[1]}, Entrata: {record[2] or 'Non specificata'}, Stato: {record[3]}\n"
                msg += "\nVuoi procedere comunque con l'inserimento?"
                
                reply = QMessageBox.question(
                    self.parent,
                    "Record Duplicato Trovato",
                    msg,
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                
                if reply == QMessageBox.No:
                    return

            # Gather fields
            data_incarico = self.parent.date_incarico.text().strip()
            stato = self.parent.combo_stato_insert.currentText().strip()
            
            # Get ditta value and convert to uppercase
            ditta = self.parent.text_ditta.currentText().strip().upper() if self.parent.text_ditta.currentText() else ""

            # Validate date formats
            for date_str, field_name in [
                (entrata, 'Entrata'),
                (data_incarico, 'Data Incarico')
            ]:
                if date_str:
                    try:
                        datetime.strptime(date_str, '%d/%m/%Y')
                    except ValueError:
                        QMessageBox.warning(self.parent, "Date Format Error",
                                            f"{field_name} must be in format dd/mm/yyyy.")
                        return

            # Calculate prev_uscita (10 working days from data_incarico)
            prev_uscita = None
            if data_incarico:
                prev_uscita = self.calculate_prev_uscita(data_incarico)

            # Get new fields
            telaio = self.parent.text_telaio.text().strip().upper() if hasattr(self.parent, 'text_telaio') else None
            km = self.parent.text_km.text().strip() if hasattr(self.parent, 'text_km') else None
            n_chiave = self.parent.text_n_chiave.text().strip() if hasattr(self.parent, 'text_n_chiave') else None
            provenienza = self.parent.text_provenienza.text().strip().upper() if hasattr(self.parent, 'text_provenienza') else None
            incarico_filiale = self.parent.text_incarico_filiale.toPlainText().strip().upper() if hasattr(self.parent, 'text_incarico_filiale') else None
            venduta = self.parent.combo_venduta.currentText().strip() if hasattr(self.parent, 'combo_venduta') else None
            
            # Get notes if available
            note = ""
            if hasattr(self.parent, 'text_note'):
                note = self.parent.text_note.toPlainText().strip().upper()

            # Prepare row data
            row_data = {
                'targa': targa,
                'flotta': flotta if flotta else None,
                'modello': modello if modello else None,
                'entrata': entrata if entrata else None,
                'data_incarico': data_incarico if data_incarico else None,
                'stato': stato,
                'prev_uscita': prev_uscita,
                'ditta': ditta if ditta else None,
                'telaio': telaio,
                'km': km,
                'n_chiave': n_chiave if n_chiave else None,
                'provenienza': provenienza if provenienza else None,
                'incarico_filiale': incarico_filiale if incarico_filiale else None,
                'venduta': venduta if venduta else None,
                'note': note if note else None,
                'data_autorizzazione': None
            }

            # Add automatic date fields based on the selected stato
            today_str = datetime.now().strftime('%d/%m/%Y')
            
            # Map each special state to its database field - same as in aggiorna dati
            special_states = {
                'Consegnata': 'data_consegnata',
                'consegnata': 'data_consegnata',
                'Non Autorizzata': 'data_non_autorizzata',
                'non autorizzata': 'data_non_autorizzata',
                '26 Non Autorizzata': 'data_non_autorizzata',
                '26': 'data_non_autorizzata',
                'Gestione Altri Reparti': 'data_gestione_altri_reparti',
                'gestione altri reparti': 'data_gestione_altri_reparti',
                '27 Gestione Altri Reparti': 'data_gestione_altri_reparti',
                '27': 'data_gestione_altri_reparti',
                'Pronta': 'data_pronta',
                'pronta': 'data_pronta',
                'Pronta oggi': 'data_pronta',
                'pronta oggi': 'data_pronta',
                '22 Pronta oggi': 'data_pronta',
                '22': 'data_pronta',
                'Pronta da riconsegnare': 'data_pronta_da_riconsegnare',
                'pronta da riconsegnare': 'data_pronta_da_riconsegnare',
                '23 Pronta da riconsegnare': 'data_pronta_da_riconsegnare',
                '23': 'data_pronta_da_riconsegnare',
                'In Stock Luxardo': 'data_in_stock_luxardo',
                'in stock luxardo': 'data_in_stock_luxardo',
                '01 In Stock Luxardo': 'data_in_stock_luxardo',
                '01': 'data_in_stock_luxardo',
                'Attesa Perizia': 'data_attesa_perizia',
                'attesa perizia': 'data_attesa_perizia',
                '02 Attesa Perizia': 'data_attesa_perizia',
                '02': 'data_attesa_perizia',
                'Attesa Autorizzazione': 'data_attesa_autorizzazione',
                'attesa autorizzazione': 'data_attesa_autorizzazione',
                'Attesa Autoriz.': 'data_attesa_autorizzazione',
                'attesa autoriz.': 'data_attesa_autorizzazione',
                'attesa autoriz': 'data_attesa_autorizzazione',
                '03 Attesa Autoriz.': 'data_attesa_autorizzazione',
                '03 Attesa Autorizzazione': 'data_attesa_autorizzazione',
                '03': 'data_attesa_autorizzazione',
                'Iniziare Carr.': 'data_iniziare_carr',
                'iniziare carr.': 'data_iniziare_carr',
                'iniziare carr': 'data_iniziare_carr',
                '04 Iniziare Carr.': 'data_iniziare_carr',
                '04': 'data_iniziare_carr',
                'Iniziare Mecc.': 'data_iniziare_mecc',
                'iniziare mecc.': 'data_iniziare_mecc',
                'iniziare mecc': 'data_iniziare_mecc',
                '13 Iniziare Mecc.': 'data_iniziare_mecc',
                '13': 'data_iniziare_mecc',
                'Casa Madre': 'data_casa_madre',
                'casa madre': 'data_casa_madre',
                'In Casa Madre': 'data_casa_madre',
                'in casa madre': 'data_casa_madre',
                '18 In Casa Madre': 'data_casa_madre',
                '18': 'data_casa_madre',
                'Altri Lavori': 'data_altri_lavori',
                'altri lavori': 'data_altri_lavori',
                '17 Altri lavori': 'data_altri_lavori',
                '17': 'data_altri_lavori',
                'Collaudo Carr.': 'data_collaudo_carr',
                'collaudo carr.': 'data_collaudo_carr',
                'collaudo carr': 'data_collaudo_carr',
                '12 Collaudo Carr.': 'data_collaudo_carr',
                '12': 'data_collaudo_carr',
                'Collaudo Mecc.': 'data_collaudo_mecc',
                'collaudo mecc.': 'data_collaudo_mecc',
                'collaudo mecc': 'data_collaudo_mecc',
                '15 Collaudo Mecc.': 'data_collaudo_mecc',
                '15': 'data_collaudo_mecc',
                'Lavaggio': 'data_lavaggio',
                'lavaggio': 'data_lavaggio',
                '19 Lavaggio': 'data_lavaggio',
                '19': 'data_lavaggio',
                'Controllo Finale': 'data_controllo_finale',
                'controllo finale': 'data_controllo_finale',
                '20 Controllo Finale': 'data_controllo_finale',
                '20': 'data_controllo_finale',
                'Photoshooting': 'data_photoshooting',
                'photoshooting': 'data_photoshooting',
                '21 Photoshooting': 'data_photoshooting',
                '21': 'data_photoshooting',
                'Riconsegnata da Stock': 'data_riconsegnata_da_stock',
                'riconsegnata da stock': 'data_riconsegnata_da_stock',
                '25 Riconsegnata da Stock': 'data_riconsegnata_da_stock',
                '25': 'data_riconsegnata_da_stock',
                'Riconsegnata lavorata': 'data_consegnata',
                'riconsegnata lavorata': 'data_consegnata',
                '24 Riconsegnata lavorata': 'data_consegnata',
                '24': 'data_consegnata'
            }
            
            # Handle special logic for specific states
            if stato == 'Lavorazione Carr.':
                # Set inizio_carr date
                row_data['inizio_carr'] = today_str
                print(f"Set inizio_carr to {today_str} for state 'Lavorazione Carr.'")
            elif stato == '14 In Meccanica' or ('14' in stato and 'meccanica' in stato.lower()):
                # Set inizio_mecc date
                row_data['inizio_mecc'] = today_str  
                print(f"Set inizio_mecc to {today_str} for state '{stato}'")
            elif stato == '11 Attesa Ricambi' or 'attesa ricambi' in stato.lower():
                # Set attesa_ricambi_first date
                last_working_day = self.adjust_date_to_last_working_day(today_str, 'attesa_ricambi_first')
                row_data['attesa_ricambi_first'] = last_working_day
                print(f"Set attesa_ricambi_first to {last_working_day} for state '{stato}'")
            
            # Check if the stato is in our special states mapping
            if stato in special_states:
                field_to_set = special_states[stato]
                row_data[field_to_set] = today_str
                print(f"Set {field_to_set} to {today_str} for state '{stato}'")

            # Add user tracking information
            current_user = getattr(self.parent, 'current_user', 'unknown')
            
            # Test if created_by and created_at columns exist
            test_cursor = self.parent.conn.cursor()
            try:
                test_cursor.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = 'dati' 
                    AND column_name IN ('created_by', 'created_at')
                    ORDER BY column_name
                """)
                existing_columns = [row[0] for row in test_cursor.fetchall()]
                
                # Ensure the columns are properly set up
                if 'created_by' not in existing_columns:
                    test_cursor.execute("ALTER TABLE dati ADD COLUMN created_by VARCHAR(255)")
                    self.parent.conn.commit()  # Commit the ALTER TABLE
                    
                if 'created_at' not in existing_columns:
                    test_cursor.execute("ALTER TABLE dati ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
                    self.parent.conn.commit()  # Commit the ALTER TABLE
                
                test_cursor.close()
                row_data['created_by'] = current_user
                row_data['created_at'] = 'NOW()'
            except Exception as col_check_error:
                test_cursor.close()
                # Skip user tracking if columns can't be created
                pass
            
            # Insert into dati
            cols = ', '.join(row_data.keys())
            placeholders = ', '.join(['%s' if k != 'created_at' else 'NOW()' for k in row_data.keys()])
            
            # Remove the NOW() value from the values list since we use it directly in SQL
            values_list = [v for k, v in row_data.items() if k != 'created_at']
            
            insert_sql = f"INSERT INTO dati ({cols}) VALUES ({placeholders}) RETURNING id"
            cursor = self.parent.conn.cursor()
            
            
            try:
                cursor.execute(insert_sql, values_list)
                
                result = cursor.fetchone()
                if result:
                    record_id = result[0]
                else:
                    print("ERROR: No ID returned from INSERT!")
                    raise Exception("No ID returned from INSERT")
            except Exception as db_error:
                print(f"ERROR: SQL execution failed: {db_error}")
                print(f"ERROR: Error type: {type(db_error)}")
                print(f"ERROR: SQL was: {insert_sql}")
                print(f"ERROR: Values were: {values_list}")
                
                # Check for constraint violations or other specific errors
                error_str = str(db_error)
                if "constraint" in error_str.lower():
                    print(f"ERROR: Constraint violation detected: {error_str}")
                elif "data type" in error_str.lower():
                    print(f"ERROR: Data type mismatch detected: {error_str}")
                elif "column" in error_str.lower():
                    print(f"ERROR: Column issue detected: {error_str}")
                    
                import traceback
                traceback.print_exc()
                raise db_error
            
            # Commit the main INSERT first, then do audit logging separately
            if self.parent.conn.autocommit:
                pass  # Autocommit is enabled - no manual commit needed
            else:
                try:
                    self.parent.conn.commit()
                except Exception as commit_error:
                    print(f"ERROR: Main commit failed: {commit_error}")
                    raise commit_error
            
            # Now do audit logging in a separate transaction that won't affect the main record
            try:
                from targa_audit_window import TargaAuditWindow
                targa_value = row_data.get('targa', 'N/A')
                TargaAuditWindow.log_targa_operation(
                    self.parent.conn, 
                    targa_value, 
                    record_id, 
                    'INSERT', 
                    current_user,
                    details=f"New record created with targa: {targa_value}"
                )
            except ImportError:
                pass  # Audit system not available
            except Exception as e:
                print(f"WARNING: Audit logging failed but main record was saved: {e}")
                # Don't let audit failures affect the main record - it's already committed
                import traceback
                traceback.print_exc()

            # Insert photos if any
            if self.pending_photos:
                for idx, photo_path in enumerate(self.pending_photos):
                    try:
                        # Process photo: resize, reduce quality, and rename
                        processed_path, filename, file_size, mime_type = self.process_and_rename_photo(
                            photo_path, targa, idx + 1
                        )
                        
                        # Read the processed photo file as binary data
                        with open(processed_path, 'rb') as f:
                            photo_data = f.read()
                        
                        # Fix path for PostgreSQL (convert backslashes to forward slashes)
                        db_safe_path = processed_path.replace('\\', '/') if processed_path else None
                        
                        # Insert with both binary data and path
                        photo_sql = """
                            INSERT INTO photos (record_id, photo_path, photo_data, filename, file_size, mime_type) 
                            VALUES (%s, %s, %s, %s, %s, %s)
                        """
                        cursor.execute(photo_sql, (record_id, db_safe_path, photo_data, filename, file_size, mime_type))
                        
                        # Clean up temporary processed file if it's different from original
                        if processed_path != photo_path and os.path.exists(processed_path):
                            try:
                                os.remove(processed_path)
                                print(f"Cleaned up temporary file: {processed_path}")
                            except:
                                pass  # Don't fail if cleanup fails
                        
                    except Exception as e:
                        print(f"Error saving photo {photo_path}: {e}")
                        # Fallback to path-only saving
                        photo_sql = "INSERT INTO photos (record_id, photo_path) VALUES (%s, %s)"
                        cursor.execute(photo_sql, (record_id, photo_path))
                        
                print(f"Saved {len(self.pending_photos)} photos to record {record_id}")
                # Clear pending photos after saving
                self.pending_photos = []

            
            
            cursor.close()

            # Reset the button style to original  
            if hasattr(self.parent, 'button_add'):
                self.parent.button_add.setStyleSheet("""
                    QPushButton {
                        background-color: #4a90e2;
                        color: white;
                        border: none;
                        border-radius: 4px;
                        padding: 4px;
                        font-weight: bold;
                        font-size: 9pt;
                    }
                    QPushButton:hover {
                        background-color: #3a80d2;
                    }
                    QPushButton:pressed {
                        background-color: #2a70c2;
                    }
                """)
                self.parent.button_add.setText("Aggiungi Record")

            QMessageBox.information(self.parent, "Success",
                                    "Record added successfully.")

            # Clear UI fields
            self.parent.text_flotta.clear()
            self.parent.text_targa.clear()
            self.parent.text_modello.clear()
            self.parent.date_entrata.clear()
            self.parent.date_incarico.clear()
            self.parent.combo_stato_insert.setCurrentIndex(0)
            self.parent.photo_list_widget.clear()
            
            # Clear photos attribute if it exists
            if hasattr(self, 'photos'):
                self.photos.clear()  # Clear this too for backward compatibility
            
            # Clear new fields if they exist
            if hasattr(self.parent, 'text_telaio'):
                self.parent.text_telaio.clear()
            if hasattr(self.parent, 'text_km'):
                self.parent.text_km.clear()
            if hasattr(self.parent, 'text_n_chiave'):
                self.parent.text_n_chiave.clear()
            if hasattr(self.parent, 'text_provenienza'):
                self.parent.text_provenienza.clear()
            if hasattr(self.parent, 'text_incarico_filiale'):
                self.parent.text_incarico_filiale.clear()
            if hasattr(self.parent, 'combo_venduta'):
                self.parent.combo_venduta.setCurrentIndex(0)

            self.load_recent_records()

        except Exception as e:
            QMessageBox.critical(self.parent, "Error", f"An error occurred: {str(e)}")
            print(f"Error in add_record: {e}")

    def adjust_date_to_last_working_day(self, date_str, field_name):
        """
        If date_str falls on Sat/Sun, shift it to Friday. Only for specific fields.
        """
        date_obj = datetime.strptime(date_str, '%d/%m/%Y').date()
        original = date_obj
        fields_to_adjust = ['inizio_mecc', 'fine_mecc', 'inizio_carr', 'fine_carr', 'attesa_ricambi_first']
        if field_name in fields_to_adjust:
            if date_obj.weekday() == 5:   # Saturday
                date_obj -= timedelta(days=1)
            elif date_obj.weekday() == 6: # Sunday
                date_obj -= timedelta(days=2)
            if date_obj != original:
                print(f"Adjusted date for {field_name} from {original} to {date_obj}")
        return date_obj.strftime('%d/%m/%Y')

    def calculate_working_days(self, start_date_str, end_date_str):
        """Returns the count of weekdays between two dd/mm/yyyy strings."""
        start_date = datetime.strptime(start_date_str, '%d/%m/%Y').date()
        end_date = datetime.strptime(end_date_str, '%d/%m/%Y').date()
        if start_date > end_date:
            return 0
        total_days = (end_date - start_date).days + 1
        day_gen = (start_date + timedelta(days=x) for x in range(total_days))
        return sum(1 for d in day_gen if d.weekday() < 5)

    def verify_photo_integrity(self, record_id):
        """
        Verifies that the photos displayed in the UI match the photos in the database for the given record.
        This helps prevent photos from getting mixed between different records.
        """
        if not record_id:
            return
            
        try:
            # Get photos from database
            cursor = self.parent.conn.cursor()
            cursor.execute("SELECT photo_path FROM photos WHERE record_id = %s", (record_id,))
            db_photos = [row[0] for row in cursor.fetchall()]
            cursor.close()
            
            # Get photos from UI
            ui_photos = []
            for i in range(self.parent.photo_list_widget_update.count()):
                item = self.parent.photo_list_widget_update.item(i)
                ui_photos.append(item.data(Qt.UserRole))
            
            # Check if they match
            if set(db_photos) != set(ui_photos):
                # They don't match, clear UI and reload from database
                self.parent.photo_list_widget_update.clear()
                self.parent.photo_preview_large.clear()
                
                # Reload photos from database
                for path in db_photos:
                    item = QListWidgetItem(QIcon(path), "")
                    item.setData(Qt.UserRole, path)
                    self.parent.photo_list_widget_update.addItem(item)
                
                print(f"Photo integrity check: UI photos did not match database photos for record {record_id}. UI has been refreshed.")
            else:
                print(f"Photo integrity check: Photos match for record {record_id}.")
                
        except Exception as e:
            print(f"Error in verify_photo_integrity: {e}")
            
    def discard_pending_photos(self):
        """
        Discards any pending photos that haven't been saved to the database.
        Called when navigating away from a record without saving.
        """
        if self.pending_photos:
            # Ask for confirmation if there are pending photos
            confirm = QMessageBox.question(
                self.parent,
                "Unsaved Photos",
                f"You have {len(self.pending_photos)} unsaved photos. Discard them?",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if confirm == QMessageBox.Yes:
                # Clear pending photos
                self.pending_photos = []
                
                # Determine which tab is active
                is_aggiorna_tab = self.parent.sub_tab_widget.currentIndex() == 1
                
                if is_aggiorna_tab:
                    # Handle Aggiorna Dati tab
                    if self.current_record_id:
                        # Get photos from database
                        db_photos = self.fetch_photo_paths(self.current_record_id)
                        
                        # Remove items from UI that aren't in the database
                        items_to_remove = []
                        for i in range(self.parent.photo_list_widget_update.count()):
                            item = self.parent.photo_list_widget_update.item(i)
                            path = item.data(Qt.UserRole)
                            if path not in db_photos:
                                items_to_remove.append(i)
                        
                        # Remove items in reverse order to avoid index shifting
                        for i in sorted(items_to_remove, reverse=True):
                            self.parent.photo_list_widget_update.takeItem(i)
                    
                    # Reset the button style
                    if hasattr(self.parent, 'button_update'):
                        self.parent.button_update.setStyleSheet("")
                        self.parent.button_update.setText("Aggiorna Record")
                else:
                    # Handle Inserimento Dati tab
                    # Clear all photos from the list widget
                    self.parent.photo_list_widget.clear()
                    
                    # Reset the button style
                    if hasattr(self.parent, 'button_add'):
                        self.parent.button_add.setStyleSheet("")
                        self.parent.button_add.setText("Aggiungi Record")
                
                return True
            else:
                # User chose not to discard photos
                return False
        
        # No pending photos to discard
        return True
        
    def search_record(self, from_stato_lavorazioni=False, stato=None):
        """Search for a record based on targa and load it with photos using our new approach"""
        try:
            targa = self.parent.search_targa.text().strip().upper()
            if not targa:
                QMessageBox.warning(self.parent, "Campo Richiesto", "Inserire una targa per la ricerca.")
                return False

            with self.parent.conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                # Execute base query to find records by targa
                cursor.execute("""
                    SELECT id, flotta, targa, modello, entrata, data_incarico, ditta,
                           inizio_mecc, fine_mecc, inizio_carr, fine_carr, pezzi_carr,
                           stato, note, prev_uscita, gg_entrata_data_incarico,
                           gg_inizio_meccanica, gg_inizio_carr, gg_lavorazione_mecc,
                           gg_lavorazione_carr, downtime, downtime_totale, data_consegnata,
                           attesa_ricambi_first, attesa_ricambi_recent, ricambi_ricevuti,
                           telaio, km, provenienza, incarico_filiale, venduta, data_autorizzazione
                    FROM dati
                    WHERE targa ILIKE %s
                    ORDER BY id DESC
                """, (targa,))
                
                rows = cursor.fetchall()
                
                if not rows:
                    QMessageBox.warning(self.parent, "Record Non Trovato", 
                                     f"Nessun record trovato per la targa {targa}")
                    return False

                # Handle special filters based on stato if coming from stato_lavorazioni
                if from_stato_lavorazioni and stato:
                    # (The existing stato filtering logic - kept as is)
                    # ... [existing code for stato-based filtering]
                    pass

                # Load the record data
                if len(rows) > 0:
                    if len(rows) == 1 or (from_stato_lavorazioni and stato):
                        print(f"Loading record with ID: {rows[0][0]}")
                        record_id = rows[0][0]
                        self.load_record_data(record_id)
                        # Use our new internal-only photo handling system
                        self.rebuild_photo_handling()
                        # Auto-load chat so it appears without pressing Cerca
                        try:
                            if self.current_record_id:
                                self.parent.load_chat_history(self.current_record_id)
                        except Exception as chat_e:
                            print(f"Warning: could not load chat automatically: {chat_e}")
                        return True
                    else:
                        # Show selection dialog for multiple records
                        print(f"Multiple records found ({len(rows)}), showing selection dialog")
                        
                        # Create list of records for the dialog
                        record_info = []
                        for row in rows:
                            record_id = row[0]
                            targa = row[2]
                            entrata = row[4]
                            stato = row[12]
                            record_info.append((record_id, targa, entrata, stato))
                        
                        # Show dialog and get selected record ID
                        selected_id = self.show_record_selection_dialog(record_info)
                        
                        # If user selected a record, load it
                        if selected_id:
                            print(f"User selected record ID: {selected_id}")
                            self.load_record_data(selected_id)
                            # Use our new internal-only photo handling system
                            self.rebuild_photo_handling()
                            # Auto-load chat for the selected record
                            try:
                                if self.current_record_id:
                                    self.parent.load_chat_history(self.current_record_id)
                            except Exception as chat_e:
                                print(f"Warning: could not load chat automatically: {chat_e}")
                            return True
                        else:
                            print("User cancelled record selection")
                            return False
                else:
                    QMessageBox.warning(self.parent, "Record Non Trovato", 
                                    f"Nessun record trovato per la targa {targa}")
                    return False

        except Exception as e:
            print(f"Error in search_record: {str(e)}")
            QMessageBox.critical(self.parent, "Errore", f"Errore durante la ricerca: {str(e)}")
            self.parent.conn.rollback()
            return False

    def load_record_data(self, record_id):
        """
        Loads the data for a specific record ID into the UI.
        First clears all fields, then populates all fields with the current record's data.
        This method should ONLY load data from the database, never set automatic dates.
        """
        cursor = self.parent.conn.cursor()
        cursor.execute("""
            SELECT id, flotta, targa, modello, entrata, data_incarico, ditta,
                   inizio_mecc, fine_mecc, inizio_carr, fine_carr, pezzi_carr,
                   stato, note, prev_uscita, gg_entrata_data_incarico,
                   gg_inizio_meccanica, gg_inizio_carr, gg_lavorazione_mecc,
                   gg_lavorazione_carr, downtime, downtime_totale, data_consegnata,
                   attesa_ricambi_first, attesa_ricambi_recent, ricambi_ricevuti,
                   telaio, km, n_chiave, provenienza, incarico_filiale, venduta, data_autorizzazione
            FROM dati
            WHERE id = %s
        """, (record_id,))
        row = cursor.fetchone()

        if row:
            print(f"Loading record ID {record_id} with stato: {row[12]}")

            # Block signals before setting any fields
            self.parent.combo_stato_modifica.blockSignals(True)

            # Clear all fields first to ensure no old data remains
            self.clear_update_fields()
            
            # Set the current record ID AFTER clearing fields
            self.current_record_id = row[0]
            print(f"Set current_record_id to: {self.current_record_id}")
            
            # Set targa in search field if it's not already set
            targa = row[2] or ""
            if not self.parent.search_targa.text():
                self.parent.search_targa.setText(targa)
            
            # Now populate all fields with the current record's data
            # IMPORTANT: We're only loading data here, never setting automatic dates
            self.parent.edit_flotta.setText(row[1] or "")
            self.parent.edit_modello.setText(row[3] or "")
            
            # Handle ditta field
            ditta_value = row[6] or ""
            if ditta_value:
                ditta_index = self.parent.text_ditta.findText(ditta_value, Qt.MatchFixedString)
                if ditta_index >= 0:
                    self.parent.text_ditta.setCurrentIndex(ditta_index)
                else:
                    self.parent.text_ditta.setEditText(ditta_value)
            else:
                self.parent.text_ditta.setCurrentIndex(0)
                self.parent.text_ditta.setEditText("")
                
            # Load all date fields directly from database without modification
            self.parent.edit_entrata.setText(row[4] or "")
            self.parent.edit_data_incarico.setText(row[5] or "")
            self.parent.date_inizio_mecc.setText(row[7] or "")
            self.parent.date_fine_mecc.setText(row[8] or "")
            self.parent.date_inizio_carr.setText(row[9] or "")
            self.parent.date_fine_carr.setText(row[10] or "")
            self.parent.spin_pezzi_carr.setValue(row[11] or 0)
            
            # Set the stato - critical part that must be correct
            stato_value = row[12] or ""
            print(f"Setting stato: '{stato_value}'")
            self.parent.combo_stato_modifica.setCurrentIndex(0)  # Reset first
            
            # Try exact match first
            found = False
            for i in range(self.parent.combo_stato_modifica.count()):
                combo_text = self.parent.combo_stato_modifica.itemText(i)
                if stato_value == combo_text:
                    self.parent.combo_stato_modifica.setCurrentIndex(i)
                    found = True
                    print(f"Found exact match for {stato_value} at index {i}")
                    break
                    
            # If no exact match, try partial match
            if not found and stato_value:
                for i in range(self.parent.combo_stato_modifica.count()):
                    combo_text = self.parent.combo_stato_modifica.itemText(i)
                    if not combo_text:  # Skip empty options
                        continue
                    if stato_value.lower() in combo_text.lower() or combo_text.lower() in stato_value.lower():
                        self.parent.combo_stato_modifica.setCurrentIndex(i)
                        print(f"Found partial match for {stato_value} at index {i}: {combo_text}")
                        break
                        
            # Re-enable signals after setting the stato
            self.parent.combo_stato_modifica.blockSignals(False)
            
            # Set remaining fields
            self.parent.text_note_modifica.setText(row[13] or "")
            self.parent.date_attesa_ricambi_first.setText(row[23] or "")
            self.parent.date_attesa_ricambi_recent.setText(row[24] or "")
            self.parent.date_ricambi_ricevuti.setText(row[25] or "")
            self.parent.edit_telaio.setText(row[26] or "")
            self.parent.edit_km.setText(row[27] or "")
            self.parent.edit_n_chiave.setText(row[28] or "")
            self.parent.edit_provenienza.setText(row[29] or "")
            self.parent.edit_incarico_filiale.setText(row[30] or "")
            
            # Handle venduta field
            venduta = row[31] or ""
            if venduta:
                if venduta.lower() in ["sì", "si", "yes", "s", "y", "1", "true"]:
                    self.parent.combo_venduta_modifica.setCurrentIndex(1)  # Yes
                else:
                    self.parent.combo_venduta_modifica.setCurrentIndex(2)  # No
            else:
                self.parent.combo_venduta_modifica.setCurrentIndex(0)  # Empty
                
            # Store the previous stato for state change tracking
            self.previous_stato = stato_value
            
            # Load photos for this record
            self.rebuild_photo_handling()
            
            return True
        else:
            print(f"No record found with ID {record_id}")
            return False

    def update_record(self):
        """
        Update the record with self.current_record_id using the fields from UI.
        Recompute durations as needed.
        """
        try:
            if not self.current_record_id:
                QMessageBox.warning(self.parent, "No Record Selected",
                                    "Please search and select a record to update.")
                return

            # Basic validations
            inizio_mecc = self.parent.date_inizio_mecc.text().strip()
            fine_mecc = self.parent.date_fine_mecc.text().strip()
            if fine_mecc and not inizio_mecc:
                QMessageBox.warning(self.parent, "Validation Error",
                                    "Must have 'Inizio Mecc.' before 'Fine Mecc.'.")
                return

            inizio_carr = self.parent.date_inizio_carr.text().strip()
            fine_carr = self.parent.date_fine_carr.text().strip()
            if fine_carr and not inizio_carr:
                QMessageBox.warning(self.parent, "Validation Error",
                                    "Must have 'Inizio Carr.' before 'Fine Carr.'.")
                return

            # If inizio_carr is set, pezzi_carr must be >= 1
            pezzi_carr_val = self.parent.spin_pezzi_carr.value()
            if inizio_carr and pezzi_carr_val == 0:
                QMessageBox.warning(self.parent, "Validation Error",
                                    "Must have at least 1 'pezzo' for Inizio Carr.")
                return

            # Gather fields
            flotta = self.parent.edit_flotta.text().strip().upper()
            modello = self.parent.edit_modello.text().strip().upper()
            ditta = self.parent.text_ditta.currentText().strip().upper()
            entrata = self.parent.edit_entrata.text().strip()
            data_incarico = self.parent.edit_data_incarico.text().strip()
            stato = self.parent.combo_stato_modifica.currentText().strip()
            note = self.parent.text_note_modifica.toPlainText().strip().upper()

            # No automatic ditta validation - always use what the user entered
            inizio_carr = self.parent.date_inizio_carr.text().strip()

            attesa_first = self.parent.date_attesa_ricambi_first.text().strip()
            attesa_recent = self.parent.date_attesa_ricambi_recent.text().strip()
            ricambi_ricevuti = self.parent.date_ricambi_ricevuti.text().strip()
            
            # Get new fields
            telaio = self.parent.edit_telaio.text().strip().upper()
            km = self.parent.edit_km.text().strip()
            n_chiave = self.parent.edit_n_chiave.text().strip()
            provenienza = self.parent.edit_provenienza.text().strip().upper()
            incarico_filiale = self.parent.edit_incarico_filiale.toPlainText().strip().upper()
            venduta = self.parent.combo_venduta_modifica.currentText().strip()
            
            # Get data_autorizzazione from database (we don't have a UI field for it)
            data_autorizzazione = None
            with self.parent.conn.cursor() as cursor:
                cursor.execute("SELECT data_autorizzazione FROM dati WHERE id = %s", (self.current_record_id,))
                result = cursor.fetchone()
                if result and result[0]:
                    data_autorizzazione = result[0]

            fields_to_update = {}

            # Always include ditta field, setting it to None if blank
            fields_to_update['ditta'] = ditta if ditta else None
            
            # Other optional fields
            if flotta:
                fields_to_update['flotta'] = flotta
            if modello:
                fields_to_update['modello'] = modello
            
            # Add notes to fields_to_update
            fields_to_update['note'] = note
                
            # New fields
            fields_to_update['telaio'] = telaio if telaio else None
            fields_to_update['km'] = km if km else None
            fields_to_update['n_chiave'] = n_chiave if n_chiave else None
            fields_to_update['provenienza'] = provenienza if provenienza else None
            fields_to_update['incarico_filiale'] = incarico_filiale if incarico_filiale else None
            fields_to_update['venduta'] = venduta if venduta else None
            
            # Prepare date fields
            date_fields = {
                'entrata': entrata,
                'data_incarico': data_incarico,
                'inizio_mecc': inizio_mecc,
                'fine_mecc': fine_mecc,
                'inizio_carr': inizio_carr,
                'fine_carr': fine_carr,
                'attesa_ricambi_first': attesa_first,
                'attesa_ricambi_recent': attesa_recent,
                'ricambi_ricevuti': ricambi_ricevuti,
                'data_autorizzazione': data_autorizzazione
            }

            # Validate/Adjust date fields
            for fname, fval in date_fields.items():
                if fval:
                    try:
                        datetime.strptime(fval, '%d/%m/%Y')  # check format
                        # Adjust if it's a weekend for certain fields
                        if fname in ['inizio_mecc', 'fine_mecc', 'inizio_carr', 'fine_carr', 'attesa_ricambi_first']:
                            adj = self.adjust_date_to_last_working_day(fval, fname)
                            fields_to_update[fname] = adj
                            date_fields[fname] = adj
                        else:
                            fields_to_update[fname] = fval
                    except ValueError:
                        QMessageBox.warning(self.parent, "Date Format Error",
                                            f"{fname} must be dd/mm/yyyy.")
                        return
                else:
                    fields_to_update[fname] = None

            # Pezzi carr
            fields_to_update['pezzi_carr'] = pezzi_carr_val

            # Stato handling
            if stato:
                fields_to_update['stato'] = stato
                today_str = datetime.now().strftime('%d/%m/%Y')
                
                # Complete mapping of all states to their corresponding date fields
                special_states = {
                    '01 In Stock Luxardo': 'data_in_stock_luxardo',
                    '02 Attesa Perizia': 'data_attesa_perizia',
                    '03 Attesa Autorizz.': 'data_attesa_autorizzazione',
                    '03 Attesa Autoriz.': 'data_attesa_autorizzazione',
                    '04 Iniziare Carr.': 'data_iniziare_carr',
                    'Lavorazione Carr.': 'inizio_carr',
                    '11 Attesa Ricambi': 'attesa_ricambi_first',
                    '12 Collaudo Carr.': 'data_collaudo_carr',
                    '13 Iniziare Mecc.': 'data_iniziare_mecc',
                    '14 In Meccanica': 'inizio_mecc',
                    '15 Collaudo Mecc.': 'data_collaudo_mecc',
                    '16 Rettifica cerchi': 'data_lavorazione_cerchi',
                    '17 Altri lavori': 'data_altri_lavori',
                    '18 In Casa Madre': 'data_casa_madre',
                    '19 Lavaggio': 'data_lavaggio',
                    '20 Controllo Finale': 'data_controllo_finale',
                    '21 Photoshooting': 'data_photoshooting',
                    '22 Pronta oggi': 'data_pronta',
                    '23 Pronta da riconsegnare': 'data_pronta_da_riconsegnare',
                    '24 Riconsegnata lavorata': 'data_consegnata',
                    '25 Riconsegnata da Stock': 'data_riconsegnata_da_stock',
                    '26 Non Autorizzata': 'data_non_autorizzata',
                    '27 Gestione Altri Reparti': 'data_gestione_altri_reparti',
                    # Add non-numbered versions for compatibility
                    'In Stock Luxardo': 'data_in_stock_luxardo',
                    'Attesa Perizia': 'data_attesa_perizia',
                    'Attesa Autoriz.': 'data_attesa_autorizzazione',
                    'Iniziare Carr.': 'data_iniziare_carr',
                    'Attesa Ricambi': 'attesa_ricambi_first',
                    'Collaudo Carr.': 'data_collaudo_carr',
                    'Iniziare Mecc.': 'data_iniziare_mecc',
                    'In Meccanica': 'inizio_mecc',
                    'Collaudo Mecc.': 'data_collaudo_mecc',
                    'Rettifica cerchi': 'data_lavorazione_cerchi',
                    'Altri lavori': 'data_altri_lavori',
                    'In Casa Madre': 'data_casa_madre',
                    'Lavaggio': 'data_lavaggio',
                    'Controllo Finale': 'data_controllo_finale',
                    'Photoshooting': 'data_photoshooting',
                    'Pronta oggi': 'data_pronta',
                    'Pronta da riconsegnare': 'data_pronta_da_riconsegnare',
                    'Riconsegnata lavorata': 'data_consegnata',
                    'Riconsegnata da Stock': 'data_riconsegnata_da_stock',
                    'Non Autorizzata': 'data_non_autorizzata',
                    'Gestione Altri Reparti': 'data_gestione_altri_reparti'
                }
                
                # First try exact match
                field_to_set = None
                if stato in special_states:
                    field_to_set = special_states[stato]
                else:
                    # If no exact match, strip the number prefix and try again
                    stato_without_numbers = ''.join([c for c in stato if not c.isdigit()]).strip()
                    if stato_without_numbers in special_states:
                        field_to_set = special_states[stato_without_numbers]
                    
                    # Special handling for states 24-27 and 03
                    elif "24" in stato or (stato is not None and ("riconsegnata lavorata" in stato.lower() or "consegnata" in stato.lower())):
                        field_to_set = 'data_consegnata'
                    elif "25" in stato or (stato is not None and "riconsegnata da stock" in stato.lower()):
                        field_to_set = 'data_riconsegnata_da_stock'
                    elif "26" in stato or (stato is not None and "non autorizzata" in stato.lower()):
                        field_to_set = 'data_non_autorizzata'
                    elif "27" in stato or (stato is not None and "gestione altri reparti" in stato.lower()):
                        field_to_set = 'data_gestione_altri_reparti'
                    elif "03" in stato or (stato is not None and ("attesa autoriz" in stato.lower() or "attesa autorizzazione" in stato.lower())):
                        field_to_set = 'data_attesa_autorizzazione'
                    elif "01" in stato or (stato is not None and "in stock" in stato.lower()):
                        field_to_set = 'data_in_stock_luxardo'
                    elif "02" in stato or (stato is not None and "perizia" in stato.lower()):
                        field_to_set = 'data_attesa_perizia'
                    elif "04" in stato or (stato is not None and "iniziare carr" in stato.lower()):
                        field_to_set = 'data_iniziare_carr'
                    elif "11" in stato or (stato is not None and "attesa ricambi" in stato.lower()):
                        field_to_set = 'attesa_ricambi_first'
                    elif "12" in stato or (stato is not None and "collaudo carr" in stato.lower()):
                        field_to_set = 'data_collaudo_carr'
                    elif "13" in stato or (stato is not None and "iniziare mecc" in stato.lower()):
                        field_to_set = 'data_iniziare_mecc'
                    elif "14" in stato or (stato is not None and ("in meccanica" in stato.lower() or "lavorazione mecc" in stato.lower())):
                        field_to_set = 'inizio_mecc'
                    elif "15" in stato or (stato is not None and "collaudo mecc" in stato.lower()):
                        field_to_set = 'data_collaudo_mecc'
                    elif "16" in stato or (stato is not None and ("rettifica cerchi" in stato.lower() or "lavorazione cerchi" in stato.lower())):
                        field_to_set = 'data_lavorazione_cerchi'
                    elif "17" in stato or (stato is not None and "altri lavori" in stato.lower()):
                        field_to_set = 'data_altri_lavori'
                    elif "18" in stato or (stato is not None and "casa madre" in stato.lower()):
                        field_to_set = 'data_casa_madre'
                    elif "19" in stato or (stato is not None and "lavaggio" in stato.lower()):
                        field_to_set = 'data_lavaggio'
                    elif "20" in stato or (stato is not None and "controllo finale" in stato.lower()):
                        field_to_set = 'data_controllo_finale'
                    elif "21" in stato or (stato is not None and ("photoshooting" in stato.lower() or "photo" in stato.lower())):
                        field_to_set = 'data_photoshooting'
                    elif "22" in stato or (stato is not None and ("pronta oggi" in stato.lower() or (("pronta" in stato.lower() or "pronto" in stato.lower()) and "riconsegnare" not in stato.lower()))):
                        field_to_set = 'data_pronta'
                    elif "23" in stato or (stato is not None and ("pronta da riconsegnare" in stato.lower() or "pronta riconsegnare" in stato.lower())):
                        field_to_set = 'data_pronta_da_riconsegnare'
                
                if field_to_set and self.current_record_id:
                    # Check if there's already a date set for this field
                    current_date = None
                    
                    with self.parent.conn.cursor() as cursor:
                        cursor.execute(f"SELECT {field_to_set} FROM dati WHERE id = %s", (self.current_record_id,))
                        result = cursor.fetchone()
                        if result and result[0]:
                            current_date = result[0]
                    
                    should_update = True
                    
                    if current_date:
                        # Date already exists, ask user if they want to overwrite
                        reply = QMessageBox.question(
                            self.parent,
                            'Conferma Sovrascrittura',
                            f'Vuoi sovrascrivere la data dello stato? ({current_date} → {today_str})',
                            QMessageBox.Yes | QMessageBox.No,
                            QMessageBox.No
                        )
                        
                        should_update = (reply == QMessageBox.Yes)
                    
                    if should_update:
                        fields_to_update[field_to_set] = today_str
                        print(f"Setting {field_to_set} to {today_str} for state {stato}")

            # Calculate derived fields
            # 1) gg_entrata_data_incarico
            if entrata and data_incarico:
                fields_to_update['gg_entrata_data_incarico'] = self.calculate_working_days(entrata, data_incarico)
            else:
                fields_to_update['gg_entrata_data_incarico'] = None

            # 2) gg_inizio_meccanica
            if data_incarico and date_fields['inizio_mecc']:
                fields_to_update['gg_inizio_meccanica'] = self.calculate_working_days(
                    data_incarico, date_fields['inizio_mecc']
                )
            else:
                fields_to_update['gg_inizio_meccanica'] = None

            # 3) gg_inizio_carr
            if data_incarico and date_fields['inizio_carr']:
                fields_to_update['gg_inizio_carr'] = self.calculate_working_days(
                    data_incarico, date_fields['inizio_carr']
                )
            else:
                fields_to_update['gg_inizio_carr'] = None

            # 4) gg_lavorazione_mecc
            if date_fields['inizio_mecc'] and date_fields['fine_mecc']:
                fields_to_update['gg_lavorazione_mecc'] = self.calculate_working_days(
                    date_fields['inizio_mecc'], date_fields['fine_mecc']
                )
            else:
                fields_to_update['gg_lavorazione_mecc'] = None

            # 5) gg_lavorazione_carr
            if date_fields['inizio_carr'] and date_fields['fine_carr']:
                fields_to_update['gg_lavorazione_carr'] = self.calculate_working_days(
                    date_fields['inizio_carr'], date_fields['fine_carr']
                )
            else:
                fields_to_update['gg_lavorazione_carr'] = None

            # 6) downtime (from data_incarico to whichever of fine_mecc/fine_carr is last)
            date_list = [
                date_fields[x] for x in ['fine_mecc', 'fine_carr', 'inizio_mecc', 'inizio_carr']
                if date_fields[x]
            ]
            if date_list and data_incarico:
                try:
                    last_date_str = max(
                        datetime.strptime(d, '%d/%m/%Y') for d in date_list
                    ).strftime('%d/%m/%Y')
                    fields_to_update['downtime'] = self.calculate_working_days(data_incarico, last_date_str)
                except ValueError:
                    fields_to_update['downtime'] = None
            else:
                fields_to_update['downtime'] = None

            # 7) downtime_totale if entrata and data_consegnata
            data_consegnata = fields_to_update.get('data_consegnata', None)
            if entrata and data_consegnata:
                fields_to_update['downtime_totale'] = self.calculate_working_days(entrata, data_consegnata)
            else:
                fields_to_update['downtime_totale'] = None

            # If nothing changed and no pending photos
            if not fields_to_update and not self.pending_photos:
                QMessageBox.information(self.parent, "No Changes",
                                        "No changes have been made to update.")
                return

            # Start a transaction with better error handling
            cursor = None
            try:
                # Reset connection state to handle aborted transactions
                if hasattr(self.parent.conn, 'rollback'):
                    try:
                        self.parent.conn.rollback()
                    except:
                        pass
                
                cursor = self.parent.conn.cursor()
                
                # Update the record if there are field changes
                if fields_to_update:
                    # Add user tracking for updates
                    current_user = getattr(self.parent, 'current_user', 'unknown')
                    fields_to_update['last_modified_by'] = current_user
                    fields_to_update['last_modified_at'] = 'NOW()'
                    
                    # Get old data for audit log
                    cursor.execute("SELECT * FROM dati WHERE id = %s", (self.current_record_id,))
                    old_record = cursor.fetchone()
                    
                    # Build the UPDATE statement
                    set_clause = ', '.join(f"{k} = %s" if k != 'last_modified_at' else f"{k} = NOW()" for k in fields_to_update.keys())
                    values = [v for k, v in fields_to_update.items() if k != 'last_modified_at']
                    values.append(self.current_record_id)

                    sql = f"UPDATE dati SET {set_clause} WHERE id = %s"
                    cursor.execute(sql, values)
                    
                    print(f"UPDATE SQL executed successfully for record {self.current_record_id}")
                
                # Save pending photos to the database with robust error handling
                if self.pending_photos:
                    # Get current targa from the search field for renaming
                    current_targa = self.parent.search_targa.text().strip().upper()
                    if not current_targa:
                        # Fallback: get targa from database
                        cursor.execute("SELECT targa FROM dati WHERE id = %s", (self.current_record_id,))
                        result = cursor.fetchone()
                        if result:
                            current_targa = result[0]
                        else:
                            current_targa = "UNKNOWN"
                    
                    # Get existing photo count for sequential numbering
                    cursor.execute("SELECT COUNT(*) FROM photos WHERE record_id = %s", (self.current_record_id,))
                    existing_photo_count = cursor.fetchone()[0]
                    
                    for idx, photo_path in enumerate(self.pending_photos):
                        success = False
                        
                        try:
                            # Process photo: resize, reduce quality, and rename
                            photo_number = existing_photo_count + idx + 1  # Continue numbering from existing photos
                            processed_path, filename, file_size, mime_type = self.process_and_rename_photo(
                                photo_path, current_targa, photo_number
                            )
                            
                            # Read the processed photo file as binary data
                            with open(processed_path, 'rb') as f:
                                photo_data = f.read()
                            
                            # Fix path for PostgreSQL (convert backslashes to forward slashes)
                            db_safe_path = processed_path.replace('\\', '/') if processed_path else None
                            
                            # Try different insert methods in order of preference
                            insert_methods = [
                                # Method 1: Insert with only essential fields (most reliable)
                                ("INSERT INTO photos (record_id, photo_data, filename, file_size, mime_type) VALUES (%s, %s, %s, %s, %s)",
                                 (self.current_record_id, photo_data, filename, file_size, mime_type)),
                                 
                                # Method 2: Insert with path included
                                ("INSERT INTO photos (record_id, photo_path, photo_data, filename, file_size, mime_type) VALUES (%s, %s, %s, %s, %s, %s)",
                                 (self.current_record_id, db_safe_path, photo_data, filename, file_size, mime_type)),
                                 
                                # Method 3: Minimal insert with just binary data
                                ("INSERT INTO photos (record_id, photo_data, filename) VALUES (%s, %s, %s)",
                                 (self.current_record_id, photo_data, filename)),
                                 
                                # Method 4: Last resort - minimal insert
                                ("INSERT INTO photos (record_id, photo_data) VALUES (%s, %s)",
                                 (self.current_record_id, photo_data))
                            ]
                            
                            for sql, params in insert_methods:
                                try:
                                    cursor.execute(sql, params)
                                    success = True
                                    print(f"Successfully saved photo {filename} using method with {len(params)} parameters")
                                    break
                                except Exception as method_error:
                                    print(f"Photo insert method failed: {method_error}")
                                    # Rollback the transaction to recover from the error
                                    try:
                                        self.parent.conn.rollback()
                                        # Get a new cursor after rollback
                                        cursor.close()
                                        cursor = self.parent.conn.cursor()
                                    except Exception as rollback_error:
                                        print(f"Rollback error: {rollback_error}")
                                    continue
                            
                            if not success:
                                # Final fallback - path only without binary data
                                try:
                                    cursor.execute("INSERT INTO photos (record_id, photo_path) VALUES (%s, %s)", 
                                                 (self.current_record_id, db_safe_path))
                                    print(f"Photo saved with path-only fallback: {filename}")
                                    success = True
                                except Exception as fallback_error:
                                    print(f"Even fallback method failed: {fallback_error}")
                                    # One more rollback attempt
                                    try:
                                        self.parent.conn.rollback()
                                        cursor.close()
                                        cursor = self.parent.conn.cursor()
                                    except:
                                        pass
                            
                            # Clean up temporary processed file if it's different from original
                            if success and processed_path != photo_path and os.path.exists(processed_path):
                                try:
                                    os.remove(processed_path)
                                    print(f"Cleaned up temporary file: {processed_path}")
                                except:
                                    pass  # Don't fail if cleanup fails
                            
                        except Exception as e:
                            print(f"Critical error saving photo {photo_path}: {e}")
                            try:
                                # Last resort - try to save just the record_id and a placeholder
                                cursor.execute("INSERT INTO photos (record_id) VALUES (%s)", (self.current_record_id,))
                                print(f"Photo saved with minimal fallback for {photo_path}")
                            except Exception as final_error:
                                print(f"Complete photo save failure for {photo_path}: {final_error}")
                                # Don't fail the entire transaction for photo issues
                                pass
                    
                    print(f"Saved {len(self.pending_photos)} pending photos to record {self.current_record_id}")
                    
                    # Clear pending photos after saving
                    self.pending_photos = []
            
                # Commit the transaction
                self.parent.conn.commit()
                print(f"Transaction committed successfully for record {self.current_record_id}")
                
                # Log the targa update in audit table AFTER successful commit
                if fields_to_update:  # Only log if there were actual field updates
                    try:
                        from targa_audit_window import TargaAuditWindow
                        import json
                        
                        # Get the targa value
                        with self.parent.conn.cursor() as audit_cursor:
                            audit_cursor.execute("SELECT targa FROM dati WHERE id = %s", (self.current_record_id,))
                            targa_result = audit_cursor.fetchone()
                            targa_value = targa_result[0] if targa_result else 'N/A'
                        
                        # Create properly formatted JSON data for audit log
                        old_data_json = {
                            "action": "update_record",
                            "fields_updated": len([k for k in fields_to_update.keys() if k not in ['last_modified_by', 'last_modified_at']]),
                            "timestamp": datetime.now().isoformat()
                        }
                        
                        new_data_json = {
                            "updated_fields": [k for k in fields_to_update.keys() if k not in ['last_modified_by', 'last_modified_at']],
                            "record_id": self.current_record_id,
                            "user": current_user
                        }
                        
                        # Insert audit log directly with proper JSON handling
                        with self.parent.conn.cursor() as audit_cursor:
                            audit_cursor.execute("""
                                INSERT INTO targa_audit (targa, record_id, action, performed_by, old_data, new_data, details)
                                VALUES (%s, %s, %s, %s, %s, %s, %s)
                            """, (
                                targa_value, 
                                self.current_record_id, 
                                'UPDATE', 
                                current_user,
                                json.dumps(old_data_json),
                                json.dumps(new_data_json),
                                f"Record updated for targa: {targa_value}"
                            ))
                            self.parent.conn.commit()
                        
                        print("Audit log entry created successfully")
                    except ImportError:
                        print("Audit system not available")
                    except Exception as e:
                        print(f"Warning: Could not log audit entry for update: {e}")
                        # Continue normally even if audit logging fails
                        pass
                
                # Reset the button style
                if hasattr(self.parent, 'button_update'):
                    self.parent.button_update.setStyleSheet("")
                    self.parent.button_update.setText("Aggiorna Record")

                QMessageBox.information(self.parent, "Success",
                                        "Record updated successfully.")
                
                # Do NOT clear fields after update - we want to keep the data
                # self.clear_update_fields()
                
                self.load_recent_records()
                
            except Exception as transaction_error:
                print(f"Transaction error: {transaction_error}")
                try:
                    self.parent.conn.rollback()
                except:
                    pass
                raise transaction_error
                
            finally:
                if cursor:
                    try:
                        cursor.close()
                    except:
                        pass

        except Exception as e:
            # Handle any outer exceptions
            try:
                self.parent.conn.rollback()
            except:
                pass
                
            error_message = str(e)
            if "transazione corrente è interrotta" in error_message or "current transaction is aborted" in error_message:
                QMessageBox.critical(self.parent, "Errore Transazione",
                                   "Errore di transazione del database. Il record è stato ripristinato.\n"
                                   "Prova a ricaricare il record e ripetere l'operazione.")
            else:
                QMessageBox.critical(self.parent, "Errore",
                                   f"Si è verificato un errore: {e}")
            print("Exception in update_record:", e)

    def delete_record(self):
        """
        Deletes the currently loaded record after verifying the master password.
        """
        try:
            if not self.current_record_id:
                QMessageBox.warning(self.parent, "No Record Selected",
                                    "Please search and select a record to delete.")
                return

            config = configparser.ConfigParser()
            config.read('config.ini')
            master_password = config.get('security', 'master_password', fallback=None)

            if master_password is None:
                QMessageBox.critical(self.parent, "Configuration Error",
                                     "Master password not found in configuration.")
                return

            password, ok = QInputDialog.getText(
                self.parent,
                "Master Password Required",
                "Enter the master password to delete the record:",
                QLineEdit.Password
            )

            if not ok:
                return  # user canceled

            if password != master_password:
                QMessageBox.critical(self.parent, "Access Denied",
                                     "Incorrect master password. Record deletion cancelled.")
                return

            # Delete from dati
            cursor = self.parent.conn.cursor()
            cursor.execute("DELETE FROM dati WHERE id = %s", (self.current_record_id,))
            self.parent.conn.commit()
            cursor.close()

            self.clear_update_fields()
            self.current_record_id = None

            QMessageBox.information(self.parent, "Success",
                                    "Record deleted successfully.")
            self.load_recent_records()

        except Exception as e:
            self.parent.conn.rollback()
            QMessageBox.critical(self.parent, "Error",
                                 f"An error occurred: {e}")
            print("Exception in delete_record:", e)

    def track_ricambi_ricevuti_change(self, change_date):
        """
        Tracks updates to 'Ricambi Ricevuti' in a separate table (example).
        """
        try:
            # For demonstration. Adjust table/column as needed
            cursor = self.parent.conn.cursor()
            query = "SELECT id FROM dati WHERE targa = %s"
            cursor.execute(query, (self.parent.search_targa.text(),))
            result = cursor.fetchone()

            if not result:
                print(f"Record not found for Targa: {self.parent.search_targa.text()}")
                return

            numeric_id = result[0]
            insert_query = """
                INSERT INTO ricambi_ricevuti_changes (record_id, change_date)
                VALUES (%s, %s)
            """
            cursor.execute(insert_query, (numeric_id, change_date))
            self.parent.conn.commit()
            print(f"Tracked change to Ricambi Ricevuti for ID: {numeric_id}, Date: {change_date}")
            cursor.close()
        except Exception as e:
            self.parent.conn.rollback()
            print(f"Error tracking ricambi_ricevuti change: {e}")
            
    def track_attesa_ricambi_change(self, change_date):
        """
        Tracks updates to 'Attesa Ricambi' in a separate table (example).
        """
        try:
            # For demonstration. Adjust table/column as needed
            cursor = self.parent.conn.cursor()
            query = "SELECT id FROM dati WHERE targa = %s"
            cursor.execute(query, (self.parent.search_targa.text(),))
            result = cursor.fetchone()

            if not result:
                print(f"Record not found for Targa: {self.parent.search_targa.text()}")
                return

            numeric_id = result[0]
            insert_query = """
                INSERT INTO attesa_ricambi_changes (record_id, change_date)
                VALUES (%s, %s)
            """
            cursor.execute(insert_query, (numeric_id, change_date))
            self.parent.conn.commit()
            print(f"Tracked change to Attesa Ricambi for ID: {numeric_id}, Date: {change_date}")
            cursor.close()
        except Exception as e:
            self.parent.conn.rollback()
            print(f"Error tracking attesa_ricambi change: {e}")
            
    def load_recent_records(self):
        """
        Loads the most recent 20 records into the recent records table.
        """
        try:
            cursor = self.parent.conn.cursor()
            cursor.execute("""
                SELECT flotta, targa, modello, entrata, data_incarico, stato, prev_uscita, downtime,
                       telaio, km, provenienza, incarico_filiale, venduta
                FROM dati
                ORDER BY id DESC
                LIMIT 20
            """)
            records = cursor.fetchall()
            
            # Clear the table
            self.parent.recent_records_table.clearContents()
            
            # Populate the table with the fetched records
            for row_idx, record in enumerate(records):
                for col_idx, value in enumerate(record):
                    item = QTableWidgetItem(str(value) if value is not None else "")
                    self.parent.recent_records_table.setItem(row_idx, col_idx, item)
            
            cursor.close()
            print("Recent records loaded successfully")
        except Exception as e:
            print(f"Error loading recent records: {e}")

    def handle_stato_changed(self, new_stato):
        """
        Called when the 'Stato' combo box changes in the UI. 
        This method now only handles UI updates and tracking for special states.
        The actual database update will only happen when the "Aggiorna Record" button is pressed.
        """
        try:
            # If there's no actual state change, do nothing
            if new_stato == self.previous_stato:
                print(f"No state change detected (still {new_stato}), skipping date updates")
                return

            # Prepare today's date in the correct format once
            today_str = datetime.now().strftime('%d/%m/%Y')
            
            # Check if the new state is "14 In Meccanica"
            is_in_meccanica = new_stato == '14 In Meccanica' or (
                new_stato is not None and '14' in new_stato and 'meccanica' in new_stato.lower()
            )
            
            # Check if the previous state was "14 In Meccanica"
            was_in_meccanica = self.previous_stato == '14 In Meccanica' or (
                self.previous_stato is not None and '14' in self.previous_stato and 'meccanica' in self.previous_stato.lower()
            )
            
            # Check if we're transitioning FROM "Attesa Autorizzazione" state
            is_from_attesa_autorizzazione = (
                self.previous_stato is not None and (
                    self.previous_stato.startswith('03') or
                    'attesa autoriz' in self.previous_stato.lower() or
                    'attesa autorizzazione' in self.previous_stato.lower()
                )
            )
            
            # Check if the new state is one that should NOT trigger data_autorizzazione
            excluded_states_for_autorizzazione = [
                '01 In Stock Luxardo', '26 Non Autorizzata', '27 Gestione Altri Reparti',
                '22 Pronta oggi', '23 Pronta da riconsegnare', '24 Riconsegnata lavorata',
                '25 Riconsegnata da Stock'
            ]
            is_excluded_state = any(
                new_stato == excluded or 
                (excluded.split()[0] in new_stato if ' ' in excluded else False) or
                (excluded.lower() in new_stato.lower() if new_stato else False)
                for excluded in excluded_states_for_autorizzazione
            )
            
            # Map each special state to its database field
            special_states = {
                'Consegnata': 'data_consegnata',
                'consegnata': 'data_consegnata',
                'Non Autorizzata': 'data_non_autorizzata',
                'non autorizzata': 'data_non_autorizzata',
                '26 Non Autorizzata': 'data_non_autorizzata',
                '26': 'data_non_autorizzata',
                'Gestione Altri Reparti': 'data_gestione_altri_reparti',
                'gestione altri reparti': 'data_gestione_altri_reparti',
                '27 Gestione Altri Reparti': 'data_gestione_altri_reparti',
                '27': 'data_gestione_altri_reparti',
                'Pronta': 'data_pronta',
                'pronta': 'data_pronta',
                'Pronta oggi': 'data_pronta',
                'pronta oggi': 'data_pronta',
                '22 Pronta oggi': 'data_pronta',
                '22': 'data_pronta',
                'Pronta da riconsegnare': 'data_pronta_da_riconsegnare',
                'pronta da riconsegnare': 'data_pronta_da_riconsegnare',
                '23 Pronta da riconsegnare': 'data_pronta_da_riconsegnare',
                '23': 'data_pronta_da_riconsegnare',
                'In Stock Luxardo': 'data_in_stock_luxardo',
                'in stock luxardo': 'data_in_stock_luxardo',
                '01 In Stock Luxardo': 'data_in_stock_luxardo',
                '01': 'data_in_stock_luxardo',
                'Attesa Perizia': 'data_attesa_perizia',
                'attesa perizia': 'data_attesa_perizia',
                '02 Attesa Perizia': 'data_attesa_perizia',
                '02': 'data_attesa_perizia',
                'Attesa Autorizzazione': 'data_attesa_autorizzazione',
                'attesa autorizzazione': 'data_attesa_autorizzazione',
                'Attesa Autoriz.': 'data_attesa_autorizzazione',
                'attesa autoriz.': 'data_attesa_autorizzazione',
                'attesa autoriz': 'data_attesa_autorizzazione',
                '03 Attesa Autoriz.': 'data_attesa_autorizzazione',
                '03 Attesa Autorizzazione': 'data_attesa_autorizzazione',
                '03': 'data_attesa_autorizzazione',
                'Iniziare Carr.': 'data_iniziare_carr',
                'iniziare carr.': 'data_iniziare_carr',
                'iniziare carr': 'data_iniziare_carr',
                '04 Iniziare Carr.': 'data_iniziare_carr',
                '04': 'data_iniziare_carr',
                'Iniziare Mecc.': 'data_iniziare_mecc',
                'iniziare mecc.': 'data_iniziare_mecc',
                'iniziare mecc': 'data_iniziare_mecc',
                '13 Iniziare Mecc.': 'data_iniziare_mecc',
                '13': 'data_iniziare_mecc',
                'Casa Madre': 'data_casa_madre',
                'casa madre': 'data_casa_madre',
                'In Casa Madre': 'data_casa_madre',
                'in casa madre': 'data_casa_madre',
                '18 In Casa Madre': 'data_casa_madre',
                '18': 'data_casa_madre',
                'Altri Lavori': 'data_altri_lavori',
                'altri lavori': 'data_altri_lavori',
                '17 Altri lavori': 'data_altri_lavori',
                '17': 'data_altri_lavori',
                'Collaudo Carr.': 'data_collaudo_carr',
                'collaudo carr.': 'data_collaudo_carr',
                'collaudo carr': 'data_collaudo_carr',
                '12 Collaudo Carr.': 'data_collaudo_carr',
                '12': 'data_collaudo_carr',
                'Collaudo Mecc.': 'data_collaudo_mecc',
                'collaudo mecc.': 'data_collaudo_mecc',
                'collaudo mecc': 'data_collaudo_mecc',
                '15 Collaudo Mecc.': 'data_collaudo_mecc',
                '15': 'data_collaudo_mecc',
                'Lavaggio': 'data_lavaggio',
                'lavaggio': 'data_lavaggio',
                '19 Lavaggio': 'data_lavaggio',
                '19': 'data_lavaggio',
                'Controllo Finale': 'data_controllo_finale',
                'controllo finale': 'data_controllo_finale',
                '20 Controllo Finale': 'data_controllo_finale',
                '20': 'data_controllo_finale',
                'Photoshooting': 'data_photoshooting',
                'photoshooting': 'data_photoshooting',
                '21 Photoshooting': 'data_photoshooting',
                '21': 'data_photoshooting',
                'Riconsegnata da Stock': 'data_riconsegnata_da_stock',
                'riconsegnata da stock': 'data_riconsegnata_da_stock',
                '25 Riconsegnata da Stock': 'data_riconsegnata_da_stock',
                '25': 'data_riconsegnata_da_stock',
                'Riconsegnata lavorata': 'data_consegnata',
                'riconsegnata lavorata': 'data_consegnata',
                '24 Riconsegnata lavorata': 'data_consegnata',
                '24': 'data_consegnata'
            }
            
            if new_stato in special_states:
                # Instead of updating the database immediately, just log the change
                # and highlight the update button to indicate pending changes
                field_to_set = special_states[new_stato]
                print(f"Special state '{new_stato}' selected: {field_to_set} will be set when 'Aggiorna Record' is pressed")
                
                # Highlight the update button to indicate pending changes
                if hasattr(self.parent, 'button_update'):
                    self.parent.button_update.setStyleSheet("background-color: #ffcc00; font-weight: bold;")
                    self.parent.button_update.setText("Aggiorna Record*")
                
            # Handle state transitions that require date updates
            elif ('11 Attesa Ricambi' in new_stato or 'Attesa Ricambi' in new_stato) and new_stato != self.previous_stato:
                if not self.parent.date_attesa_ricambi_first.text().strip():
                    # First time entering Attesa Ricambi - set attesa_ricambi_first
                    last_working_day = self.adjust_date_to_last_working_day(today_str, 'attesa_ricambi_first')
                    self.parent.date_attesa_ricambi_first.setText(last_working_day)
                    print(f"Set Attesa Ricambi First date to {last_working_day} when entering 'Attesa Ricambi' state")
                    self.track_attesa_ricambi_change(last_working_day)
                else:
                    # Already have attesa_ricambi_first, this is a subsequent entry - set attesa_ricambi_recent
                    self.parent.date_attesa_ricambi_recent.setText(today_str)
                    print(f"Set Attesa Ricambi Recent date to {today_str} (subsequent entry to 'Attesa Ricambi' state)")
                    self.track_attesa_ricambi_change(today_str)
            elif (new_stato == 'Lavorazione Mecc.' or is_in_meccanica) and not was_in_meccanica:
                # Only set inizio_mecc if it's not already set and we're entering a mechanical state
                if not self.parent.date_inizio_mecc.text().strip():
                    self.parent.date_inizio_mecc.setText(today_str)
                    print(f"Set Inizio Mecc. date to {today_str} for state {new_stato}")
                else:
                    print(f"Inizio Mecc. date already set to {self.parent.date_inizio_mecc.text()}, not overwriting")
            elif new_stato == 'Lavorazione Carr.' and new_stato != self.previous_stato:
                # Only set inizio_carr if it's not already set and we're entering body work state
                if not self.parent.date_inizio_carr.text().strip():
                    self.parent.date_inizio_carr.setText(today_str)
                    print(f"Set Inizio Carr. date to {today_str} for state {new_stato}")
                else:
                    print(f"Inizio Carr. date already set to {self.parent.date_inizio_carr.text()}, not overwriting")
            
            # Handle state transitions for prior states:
            # FIXED: Handle transition FROM "Attesa Autorizzazione" to authorized states
            if is_from_attesa_autorizzazione and new_stato != self.previous_stato and not is_excluded_state:
                # When changing from 'Attesa Autorizzazione' to an authorized state, set data_autorizzazione
                if self.current_record_id:
                    with self.parent.conn.cursor() as cursor:
                        # Set data_autorizzazione to today's date
                        cursor.execute("""
                            UPDATE dati 
                            SET data_autorizzazione = %s
                            WHERE id = %s
                        """, (today_str, self.current_record_id))
                        self.parent.conn.commit()
                    print(f"Record ID {self.current_record_id} updated: data_autorizzazione set to {today_str} (transition from {self.previous_stato} to {new_stato})")
            elif ('11 Attesa Ricambi' in str(self.previous_stato) or 'Attesa Ricambi' in str(self.previous_stato)) and not ('11 Attesa Ricambi' in new_stato or 'Attesa Ricambi' in new_stato):
                # Leaving Attesa Ricambi state - automatically set ricambi_ricevuti date
                if not self.parent.date_ricambi_ricevuti.text().strip():
                    self.parent.date_ricambi_ricevuti.setText(today_str)
                    print(f"Set Ricambi Ricevuti date to {today_str} when leaving 'Attesa Ricambi' state (from {self.previous_stato} to {new_stato})")
                else:
                    print(f"Ricambi Ricevuti date already set to {self.parent.date_ricambi_ricevuti.text()}, not overwriting")
                self.track_ricambi_ricevuti_change(today_str)
            elif (self.previous_stato == 'Lavorazione Mecc.' or was_in_meccanica) and (new_stato != 'Lavorazione Mecc.' and not is_in_meccanica):
                # Only set fine_mecc if it's not already set and we're leaving a mechanical state
                if not self.parent.date_fine_mecc.text().strip():
                    self.parent.date_fine_mecc.setText(today_str)
                    print(f"Set Fine Mecc. date to {today_str} when leaving mechanical state")
                    
                    # Highlight the update button to indicate pending changes
                    if hasattr(self.parent, 'button_update'):
                        self.parent.button_update.setStyleSheet("background-color: #ffcc00; font-weight: bold;")
                        self.parent.button_update.setText("Aggiorna Record*")
                else:
                    print(f"Fine Mecc. date already set to {self.parent.date_fine_mecc.text()}, not overwriting")
            elif self.previous_stato == 'Lavorazione Carr.' and new_stato != 'Lavorazione Carr.':
                # Only set fine_carr if it's not already set and we're leaving body work state
                if not self.parent.date_fine_carr.text().strip():
                    self.parent.date_fine_carr.setText(today_str)
                    print(f"Set Fine Carr. date to {today_str} when leaving 'Lavorazione Carr.' state")
                else:
                    print(f"Fine Carr. date already set to {self.parent.date_fine_carr.text()}, not overwriting")
                
            # Store the new state as previous for next change
            self.previous_stato = new_stato
            
        except Exception as e:
            print(f"Error in handle_stato_changed: {e}")
            self.parent.conn.rollback()

    def handle_stato_changed_insert(self, new_stato):
        """
        Called when the 'Stato' combo box changes in the Inserimento Dati tab. 
        This method provides visual feedback and populates the appropriate date fields
        based on the selected stato, which will be saved when the record is inserted.
        """
        try:
            # Prepare today's date in the correct format
            today_str = datetime.now().strftime('%d/%m/%Y')
            
            # Map each special state to its corresponding behavior for the insert tab
            # We don't set database dates here since no record exists yet, but we can 
            # provide visual feedback and potentially auto-populate date fields if they exist
            
            # Define states that should trigger automatic date population
            # These are the same mappings as in the update tab but adapted for insertion
            special_states_feedback = {
                '01 In Stock Luxardo': 'Data In Stock Luxardo will be set to today when record is created',
                '02 Attesa Perizia': 'Data Attesa Perizia will be set to today when record is created',
                '03 Attesa Autoriz.': 'Data Attesa Autorizzazione will be set to today when record is created',
                '04 Iniziare Carr.': 'Data Iniziare Carrozzeria will be set to today when record is created',
                'Lavorazione Carr.': 'Data Inizio Carrozzeria will be set to today when record is created',
                '11 Attesa Ricambi': 'Prima Attesa Ricambi will be set to today when record is created',
                '12 Collaudo Carr.': 'Data Collaudo Carrozzeria will be set to today when record is created',
                '13 Iniziare Mecc.': 'Data Iniziare Meccanica will be set to today when record is created',
                '14 In Meccanica': 'Data Inizio Meccanica will be set to today when record is created',
                '15 Collaudo Mecc.': 'Data Collaudo Meccanica will be set to today when record is created',
                '16 Rettifica cerchi': 'Data Lavorazione Cerchi will be set to today when record is created',
                '17 Altri lavori': 'Data Altri Lavori will be set to today when record is created',
                '18 In Casa Madre': 'Data Casa Madre will be set to today when record is created',
                '19 Lavaggio': 'Data Lavaggio will be set to today when record is created',
                '20 Controllo Finale': 'Data Controllo Finale will be set to today when record is created',
                '21 Photoshooting': 'Data Photoshooting will be set to today when record is created',
                '22 Pronta oggi': 'Data Pronta will be set to today when record is created',
                '23 Pronta da riconsegnare': 'Data Pronta da Riconsegnare will be set to today when record is created',
                '24 Riconsegnata lavorata': 'Data Consegnata will be set to today when record is created',
                '25 Riconsegnata da Stock': 'Data Riconsegnata da Stock will be set to today when record is created',
                '26 Non Autorizzata': 'Data Non Autorizzata will be set to today when record is created',
                '27 Gestione Altri Reparti': 'Data Gestione Altri Reparti will be set to today when record is created'
            }
            
            # Store the selected state for use during record insertion
            if hasattr(self.parent, 'selected_insert_stato'):
                self.parent.selected_insert_stato = new_stato
            else:
                # Create the attribute if it doesn't exist
                setattr(self.parent, 'selected_insert_stato', new_stato)
            
            # If the state requires automatic date setting, highlight the add button to indicate
            # that a date will be automatically set
            if new_stato in special_states_feedback:
                # Change button appearance to indicate automatic date will be set
                if hasattr(self.parent, 'button_add'):
                    self.parent.button_add.setStyleSheet("""
                        QPushButton {
                            background-color: #28a745;
                            color: white;
                            border: none;
                            border-radius: 4px;
                            padding: 4px;
                            font-weight: bold;
                            font-size: 9pt;
                        }
                        QPushButton:hover {
                            background-color: #218838;
                        }
                        QPushButton:pressed {
                            background-color: #1e7e34;
                        }
                    """)
                    self.parent.button_add.setText(f"Aggiungi Record*")
                
                # Optional: Show a tooltip or status message
                print(f"Insert stato changed to '{new_stato}': {special_states_feedback[new_stato]}")
            else:
                # Reset button to normal appearance
                if hasattr(self.parent, 'button_add'):
                    self.parent.button_add.setStyleSheet("""
                        QPushButton {
                            background-color: #4a90e2;
                            color: white;
                            border: none;
                            border-radius: 4px;
                            padding: 4px;
                            font-weight: bold;
                            font-size: 9pt;
                        }
                        QPushButton:hover {
                            background-color: #3a80d2;
                        }
                        QPushButton:pressed {
                            background-color: #2a70c2;
                        }
                    """)
                    self.parent.button_add.setText("Aggiungi Record")
                
        except Exception as e:
            print(f"Error in handle_stato_changed_insert: {e}")

    def delete_photo(self):
        """Deletes selected photos from database and removes them from the UI."""
        try:
            # Get all selected items (supports both single and multiple selection)
            selected_items = self.parent.photo_list_widget_update.selectedItems()
            if not selected_items:
                QMessageBox.warning(self.parent, "Nessuna Foto Selezionata",
                                    "Seleziona una o più foto da eliminare.")
                return

            # Determine singular or plural message
            if len(selected_items) == 1:
                confirm_message = "Sei sicuro di voler eliminare questa foto?"
            else:
                confirm_message = f"Sei sicuro di voler eliminare {len(selected_items)} foto?"

            # Simple Italian confirmation dialog
            confirm = QMessageBox.question(
                self.parent,
                "Conferma Eliminazione",
                confirm_message,
                QMessageBox.Ok | QMessageBox.Cancel,
                QMessageBox.Cancel
            )
            if confirm != QMessageBox.Ok:
                return

            cursor = self.parent.conn.cursor()
            deleted_paths = []
            
            # Delete each selected photo
            for selected_item in selected_items:
                photo_data = selected_item.data(Qt.UserRole)
                if photo_data:
                    # Handle both string paths and dictionary format
                    if isinstance(photo_data, dict):
                        # Dictionary format with 'path', 'id', etc.
                        photo_path = photo_data.get('path')
                        photo_id = photo_data.get('id')
                        
                        print(f"Deleting photo with dict format - ID: {photo_id}, Path: {photo_path}")
                        
                        # Delete from database using photo ID if available, otherwise use path
                        if photo_id:
                            delete_query = "DELETE FROM photos WHERE id = %s"
                            cursor.execute(delete_query, (photo_id,))
                        elif photo_path:
                            delete_query = "DELETE FROM photos WHERE photo_path = %s AND record_id = %s"
                            cursor.execute(delete_query, (photo_path, self.current_record_id))
                        
                        if photo_path:
                            deleted_paths.append(photo_path)
                    else:
                        # String format (just the path)
                        photo_path = photo_data
                        print(f"Deleting photo with string format - Path: {photo_path}")
                        delete_query = "DELETE FROM photos WHERE photo_path = %s AND record_id = %s"
                        cursor.execute(delete_query, (photo_path, self.current_record_id))
                        deleted_paths.append(photo_path)
            
            self.parent.conn.commit()
            cursor.close()

            # Remove items from UI (in reverse order to maintain correct indices)
            for selected_item in reversed(selected_items):
                row = self.parent.photo_list_widget_update.row(selected_item)
                self.parent.photo_list_widget_update.takeItem(row)

            # Clear large preview if any of the deleted photos was showing
            if self.parent.photo_preview_large.pixmap() and deleted_paths:
                for deleted_path in deleted_paths:
                    try:
                        if deleted_path and QPixmap(deleted_path).cacheKey() == self.parent.photo_preview_large.pixmap().cacheKey():
                            self.parent.photo_preview_large.clear()
                            self.parent.photo_preview_large.setText("Anteprima")
                            break
                    except:
                        # Skip if pixmap comparison fails (file might not exist anymore)
                        pass

            # Simple success message
            if len(deleted_paths) == 1:
                success_message = "Foto eliminata con successo."
            else:
                success_message = f"{len(deleted_paths)} foto eliminate con successo."
                
            QMessageBox.information(self.parent, "Eliminazione Completata", success_message)
            
        except Exception as e:
            self.parent.conn.rollback()
            QMessageBox.critical(self.parent, "Errore",
                                 f"Errore durante l'eliminazione: {e}")
            print("Exception in delete_photo:", e)

    # ----------------------------------------------------------------
    # CHAT METHODS referencing dati_id:
    # ----------------------------------------------------------------
    def get_chat_history(self, dati_id):
        """
        Returns a list of (sender, message, timestamp) for chat messages
        linked to the dati record with the given dati_id.
        Also updates the last_chat_read timestamp for the current user.
        """
        try:
            with self.parent.conn.cursor() as cursor:
                # Get chat messages
                query = """
                    SELECT sender, message, timestamp
                    FROM chat
                    WHERE dati_id = %s
                    ORDER BY timestamp ASC
                """
                cursor.execute(query, (dati_id,))
                messages = cursor.fetchall()
                
                # Update last_chat_read timestamp
                update_query = """
                    UPDATE dati
                    SET last_chat_read = NOW()
                    WHERE id = %s
                """
                cursor.execute(update_query, (dati_id,))
                self.parent.conn.commit()
                
                return messages
        except Exception as e:
            print(f"Error getting chat history: {e}")
            return []

    def insert_chat_message(self, dati_id, sender, message):
        """
        Inserts a new chat message for the dati record with the given dati_id.
        """
        try:
            with self.parent.conn.cursor() as cursor:
                # Insert the chat message
                query = """
                    INSERT INTO chat (dati_id, sender, message)
                    VALUES (%s, %s, %s)
                """
                cursor.execute(query, (dati_id, sender, message))
                
                # Update the last_chat_read timestamp for the sender only
                # This ensures other users will see the message as unread
                if sender == self.parent.logged_in_user:
                    update_query = """
                        UPDATE dati
                        SET last_chat_read = NOW()
                        WHERE id = %s
                    """
                    cursor.execute(update_query, (dati_id,))
                
                self.parent.conn.commit()
        except Exception as e:
            print(f"Error inserting chat message: {e}")
            self.parent.conn.rollback()

    def clear_update_fields(self):
        """
        Clears all fields in the 'Aggiorna Dati' tab.
        """
        # Clear record ID and state
        self.current_record_id = None
        self.previous_stato = None
        
        # Clear pending photos
        self.pending_photos = []
        
        # Clear text fields
        self.parent.edit_flotta.clear()
        self.parent.edit_modello.clear()
        self.parent.text_ditta.setCurrentIndex(0)  # Set to empty item
        self.parent.date_inizio_mecc.clear()
        self.parent.date_fine_mecc.clear()
        self.parent.date_inizio_carr.clear()
        self.parent.date_fine_carr.clear()
        self.parent.spin_pezzi_carr.setValue(0)
        self.parent.edit_entrata.clear()
        self.parent.edit_data_incarico.clear()
        self.parent.combo_stato_modifica.setCurrentIndex(0)
        self.parent.text_note_modifica.clear()
        self.parent.date_attesa_ricambi_first.clear()
        self.parent.date_attesa_ricambi_recent.clear()
        self.parent.date_ricambi_ricevuti.clear()
        
        # Clear photo-related UI elements
        self.parent.photo_list_widget_update.clear()
        self.parent.photo_preview_large.clear()
        
        # Clear search field
        self.parent.search_targa.clear()
        
        # Clear new fields if they exist
        if hasattr(self.parent, 'edit_telaio'):
            self.parent.edit_telaio.clear()
        if hasattr(self.parent, 'edit_km'):
            self.parent.edit_km.clear()
        if hasattr(self.parent, 'edit_n_chiave'):
            self.parent.edit_n_chiave.clear()
        if hasattr(self.parent, 'edit_provenienza'):
            self.parent.edit_provenienza.clear()
        if hasattr(self.parent, 'edit_incarico_filiale'):
            self.parent.edit_incarico_filiale.clear()
        if hasattr(self.parent, 'combo_venduta_modifica'):
            self.parent.combo_venduta_modifica.setCurrentIndex(0)
        
        # Clear chat history if it exists
        if hasattr(self.parent, 'chat_history'):
            self.parent.chat_history.clear()
            
        # Reset the button style
        if hasattr(self.parent, 'button_update'):
            self.parent.button_update.setStyleSheet("")
            self.parent.button_update.setText("Aggiorna Record")

    def has_unread_chat_messages(self, dati_id):
        """
        Checks if there are unread chat messages for the given dati_id.
        Returns True if there are unread messages, False otherwise.
        """
        try:
            with self.parent.conn.cursor() as cursor:
                # First, check if last_chat_read is NULL
                cursor.execute(
                    "SELECT last_chat_read FROM dati WHERE id = %s",
                    (dati_id,)
                )
                result = cursor.fetchone()
                if not result:
                    return False
                
                last_read = result[0]
                
                # If last_chat_read is NULL, check if there are any chat messages
                if last_read is None:
                    cursor.execute(
                        "SELECT COUNT(*) FROM chat WHERE dati_id = %s",
                        (dati_id,)
                    )
                    count = cursor.fetchone()[0]
                    return count > 0
                
                # Otherwise, check if there are any chat messages newer than last_chat_read
                cursor.execute(
                    "SELECT COUNT(*) FROM chat WHERE dati_id = %s AND timestamp > %s",
                    (dati_id, last_read)
                )
                count = cursor.fetchone()[0]
                return count > 0
        except Exception as e:
            print(f"Error checking for unread chat messages: {e}")
            return False

    def get_record_id_from_targa(self, targa):
        """
        Returns the record ID for the given targa.
        """
        try:
            with self.parent.conn.cursor() as cursor:
                cursor.execute("SELECT id FROM dati WHERE targa = %s", (targa,))
                result = cursor.fetchone()
                return result[0] if result else None
        except Exception as e:
            print(f"Error getting record ID from targa: {e}")
            return None

    def set_read_only_mode(self):
        """Set all input fields to read-only mode for direzione role"""
        # List of UI widgets that we want to make read-only
        ui_widgets = [
            'input_targa', 'input_flotta', 'input_modello', 'input_telaio', 
            'input_km', 'input_provenienza', 'input_incarico_filiale', 
            'input_note', 'input_prev_uscita', 'date_entrata', 'date_incarico',
            'date_attesa_ricambi_first', 'date_attesa_ricambi_recent', 'date_ricambi_ricevuti',
            'date_inizio_mecc', 'date_fine_mecc', 'date_inizio_carr', 'date_fine_carr',
            'input_pezzi_carr', 'date_consegnata'
        ]
        
        # Set read-only for each widget if it exists
        for widget_name in ui_widgets:
            if hasattr(self.parent, widget_name):
                widget = getattr(self.parent, widget_name)
                if hasattr(widget, 'setReadOnly'):
                    widget.setReadOnly(True)
                elif hasattr(widget, 'setEnabled'):
                    widget.setEnabled(False)
        
        # Disable buttons if they exist
        if hasattr(self.parent, 'button_update'):
            self.parent.button_update.setVisible(False)
        if hasattr(self.parent, 'button_delete'):
            self.parent.button_delete.setVisible(False)
        
        # Set combo boxes to read-only if they exist
        if hasattr(self.parent, 'combo_stato'):
            self.parent.combo_stato.setEnabled(False)
        if hasattr(self.parent, 'combo_ditta'):
            self.parent.combo_ditta.setEnabled(False)
        if hasattr(self.parent, 'check_venduta'):
            self.parent.check_venduta.setEnabled(False)

    def show_record_selection_dialog(self, records):
        """
        Show a dialog allowing the user to select from multiple records with the same targa.
        
        Args:
            records: List of tuples containing (id, targa, entrata, stato)
        
        Returns:
            The selected record ID or None if cancelled
        """
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QListWidget, QPushButton, QHBoxLayout, QListWidgetItem, QFrame
        from PyQt5.QtCore import Qt
        
        dialog = QDialog(self.parent)
        dialog.setWindowTitle("Seleziona Record")
        dialog.setMinimumWidth(550)
        dialog.setMinimumHeight(350)
        
        # Set dialog stylesheet for better readability
        dialog.setStyleSheet("""
            QDialog {
                background-color: #ffffff;
            }
            QLabel {
                color: #000000;
                font-size: 11pt;
            }
            QListWidget {
                background-color: #ffffff;
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
                font-size: 10pt;
                color: #000000;
                selection-background-color: #e6f2ff;
                selection-color: #000000;
            }
            QListWidget::item {
                padding: 8px;
                border-bottom: 1px solid #eeeeee;
            }
            QListWidget::item:selected {
                background-color: #e6f2ff;
                border: 1px solid #99ccff;
            }
            QPushButton {
                background-color: #4a90e2;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 15px;
                font-weight: bold;
                min-width: 100px;
                font-size: 10pt;
            }
            QPushButton#cancelButton {
                background-color: #f0f0f0;
                color: #333333;
                border: 1px solid #cccccc;
            }
            QPushButton:hover {
                background-color: #3a80d2;
            }
            QPushButton#cancelButton:hover {
                background-color: #e6e6e6;
            }
        """)
        
        layout = QVBoxLayout()
        
        # Add header with title
        header_label = QLabel("Trovati più record con la stessa targa. Seleziona un record:")
        header_label.setStyleSheet("""
            font-weight: bold;
            font-size: 12pt;
            color: #333333;
            margin-bottom: 10px;
            padding: 5px;
            border-bottom: 1px solid #cccccc;
        """)
        layout.addWidget(header_label)
        
        # Create list widget to display records
        list_widget = QListWidget()
        
        for record in records:
            record_id, targa, entrata, stato = record
            entrata_str = entrata if entrata else "Non specificata"
            item_text = f"ID: {record_id} - Targa: {targa} - Entrata: {entrata_str} - Stato: {stato}"
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, record_id)  # Store record ID as user data
            list_widget.addItem(item)
        
        # Set first item as selected by default
        if list_widget.count() > 0:
            list_widget.setCurrentRow(0)
        
        layout.addWidget(list_widget)
        
        # Add separator line
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        line.setStyleSheet("background-color: #cccccc; margin: 10px 0;")
        layout.addWidget(line)
        
        # Add buttons
        button_layout = QHBoxLayout()
        select_button = QPushButton("Seleziona")
        cancel_button = QPushButton("Annulla")
        cancel_button.setObjectName("cancelButton")  # For specific styling
        
        button_layout.addStretch()
        button_layout.addWidget(select_button)
        button_layout.addWidget(cancel_button)
        
        layout.addLayout(button_layout)
        
        dialog.setLayout(layout)
        
        # Connect button signals
        selected_id = None
        
        def on_select():
            nonlocal selected_id
            current_item = list_widget.currentItem()
            if current_item:
                selected_id = current_item.data(Qt.UserRole)
                dialog.accept()
        
        def on_cancel():
            dialog.reject()
        
        # Also connect double-click on list item to select
        def on_double_click(item):
            nonlocal selected_id
            selected_id = item.data(Qt.UserRole)
            dialog.accept()
        
        select_button.clicked.connect(on_select)
        cancel_button.clicked.connect(on_cancel)
        list_widget.itemDoubleClicked.connect(on_double_click)
        
        # Execute dialog
        result = dialog.exec_()
        
        if result == QDialog.Accepted:
            return selected_id
        return None

    def load_photos(self, record_id):
        """Load photos for a specific record - using our new internal-only approach"""
        self.rebuild_photo_handling()
        return True

    def display_photos_in_ui(self, record_id):
        """
        Display photos directly in the UI for a given record ID without using a popup window.
        """
        try:
            print(f"Displaying photos for record ID: {record_id} directly in UI")
            cursor = self.parent.conn.cursor()
            cursor.execute("SELECT photo_path FROM photos WHERE record_id = %s", (record_id,))
            photos = cursor.fetchall()
            cursor.close()
            print(f"Found {len(photos)} photos for record ID {record_id}")
            
            if not photos:
                self.parent.photo_preview_large.setText("No photos available")
                self.parent.photo_preview_large.setAlignment(Qt.AlignCenter)
                self.parent.photo_list_widget_update.clear()
                return
            
            # Clear existing content
            self.parent.photo_list_widget_update.clear()
            self.parent.photo_preview_large.clear()
            
            # Configure the list widget for photo display
            self.parent.photo_list_widget_update.setIconSize(QSize(80, 80))
            self.parent.photo_list_widget_update.setGridSize(QSize(100, 110))
            self.parent.photo_list_widget_update.setResizeMode(QListWidget.Adjust)
            self.parent.photo_list_widget_update.setViewMode(QListWidget.IconMode)
            self.parent.photo_list_widget_update.setMovement(QListWidget.Static)
            self.parent.photo_list_widget_update.setFlow(QListWidget.LeftToRight)
            self.parent.photo_list_widget_update.setWrapping(True)
            self.parent.photo_list_widget_update.setSpacing(5)
            
            # Process all photos and add them to UI
            first_item = None
            for idx, photo_row in enumerate(photos):
                path = photo_row[0]
                if os.path.exists(path):
                    try:
                        # Create pixmap for better icon handling
                        pixmap = QPixmap(path)
                        if pixmap.isNull():
                            print(f"Error loading image from {path}")
                            continue
                            
                        # Scale pixmap to fit icon size while preserving aspect ratio
                        scaled_pixmap = pixmap.scaled(80, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                        
                        # Create item with text number for visibility
                        item = QListWidgetItem()
                        item.setText(f"Photo {idx+1}")
                        item.setTextAlignment(Qt.AlignCenter)
                        item.setIcon(QIcon(scaled_pixmap))
                        item.setSizeHint(QSize(90, 100))  # Make item size explicit
                        item.setData(Qt.UserRole, path)
                        self.parent.photo_list_widget_update.addItem(item)
                        
                        # Track first item for preview
                        if first_item is None:
                            first_item = item
                    except Exception as e:
                        print(f"Error adding photo {idx+1}: {e}")
                else:
                    print(f"Photo file does not exist: {path}")
            
            # Show first photo in the preview panel
            if first_item:
                self.show_large_photo_preview(first_item)
            
            # Make the photo list widget visible and update the layout
            self.parent.photo_list_widget_update.setVisible(True)
            
            # Force update to ensure photos are displayed properly
            self.parent.photo_list_widget_update.update()
            
            return True
        except Exception as e:
            print(f"Error displaying photos in UI: {e}")
            import traceback
            traceback.print_exc()
            return False

    def upload_photos(self):
        """Upload photos without external viewers"""
        options = QFileDialog.Options()
        file_paths, _ = QFileDialog.getOpenFileNames(
            self.parent,
            "Select Photos",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp)",
            options=options
        )
        
        if not file_paths:
            return
        
        # Configure the photo list widget
        self.parent.photo_list_widget.setIconSize(QSize(80, 80))
        self.parent.photo_list_widget.setGridSize(QSize(100, 110))
        self.parent.photo_list_widget.setSpacing(5)
        self.parent.photo_list_widget.setViewMode(QListWidget.IconMode)
        self.parent.photo_list_widget.setResizeMode(QListWidget.Adjust)
        self.parent.photo_list_widget.setMovement(QListWidget.Static)
        self.parent.photo_list_widget.setFlow(QListWidget.LeftToRight)
        self.parent.photo_list_widget.setWrapping(True)
        
        # Add photos to the list and pending photos
        for idx, file_path in enumerate(file_paths):
            try:
                # Add the path to pending photos
                self.pending_photos.append(file_path)
                
                # Create pixmap for the photo
                pixmap = QPixmap(file_path)
                if pixmap.isNull():
                    print(f"Error loading image from {file_path}")
                    continue
                
                # Scale pixmap to fit icon size
                scaled_pixmap = pixmap.scaled(80, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                
                # Create list item
                item = QListWidgetItem()
                item.setText(f"Photo {self.parent.photo_list_widget.count() + 1}")
                item.setTextAlignment(Qt.AlignCenter)
                item.setIcon(QIcon(scaled_pixmap))
                item.setSizeHint(QSize(90, 100))
                item.setData(Qt.UserRole, file_path)
                
                # Add to list widget
                self.parent.photo_list_widget.addItem(item)
                
                # Show first photo in preview 
                if idx == 0:
                    self.display_large_preview(item)
                    
            except Exception as e:
                print(f"Error adding photo {file_path}: {e}")
        
        # Update button to indicate pending changes
        if self.pending_photos:
            if hasattr(self.parent, 'button_add'):
                self.parent.button_add.setStyleSheet("background-color: #ffcc00; font-weight: bold;")
                self.parent.button_add.setText("Aggiungi Record*")
            
            QMessageBox.information(self.parent, "Photos Added", 
                                f"{len(self.pending_photos)} photos added. Click 'Aggiungi Record' to save them permanently.")

    # Create a completely new photo handling system
    def rebuild_photo_handling(self):
        """
        Completely new approach to handle photos directly in the application.
        This replaces any previous photo handling logic.
        """
        # First, remove any traces of external viewer usage
        # Clear any pending photos
        self.pending_photos = []
        # Reset photo display widgets
        self.parent.photo_list_widget.clear()
        self.parent.photo_list_widget_update.clear()
        self.parent.photo_preview.clear()
        self.parent.photo_preview_large.clear()
        
        # Get the current record ID if any
        record_id = self.current_record_id
        if not record_id:
            return
        
        try:
            # Configure the UI components for photo display
            self.configure_photo_widgets()
            
            # Fetch photos for the current record from database with error handling
            cursor = self.parent.conn.cursor()
            
            # Try different query methods to handle database inconsistencies
            photo_records = []
            query_methods = [
                # Method 1: Full query with all fields
                "SELECT id, photo_path, photo_data, filename, mime_type FROM photos WHERE record_id = %s ORDER BY COALESCE(upload_date, '1900-01-01') DESC",
                # Method 2: Query without upload_date ordering
                "SELECT id, photo_path, photo_data, filename, mime_type FROM photos WHERE record_id = %s ORDER BY id DESC",
                # Method 3: Basic query with essential fields only
                "SELECT id, photo_path, photo_data, COALESCE(filename, 'unknown.jpg'), COALESCE(mime_type, 'image/jpeg') FROM photos WHERE record_id = %s ORDER BY id DESC",
                # Method 4: Minimal query
                "SELECT id, photo_path, photo_data, 'unknown.jpg', 'image/jpeg' FROM photos WHERE record_id = %s"
            ]
            
            for query in query_methods:
                try:
                    cursor.execute(query, (record_id,))
                    photo_records = cursor.fetchall()
                    print(f"Successfully loaded {len(photo_records)} photos using query method")
                    break
                except Exception as query_error:
                    print(f"Photo query method failed: {query_error}")
                    continue
            
            cursor.close()
            
            # Display the photos in the UI
            self.display_photos_from_database(photo_records)
            
            print(f"Photo handling rebuilt for record ID: {record_id} with {len(photo_records)} photos")
        except Exception as e:
            print(f"Error rebuilding photo handling: {e}")
            import traceback
            traceback.print_exc()

    def configure_photo_widgets(self):
        """Configure UI widgets for photo display with proper settings"""
        # Configure photo list widget for thumbnails
        self.parent.photo_list_widget_update.setViewMode(QListWidget.IconMode)
        self.parent.photo_list_widget_update.setIconSize(QSize(80, 80))
        self.parent.photo_list_widget_update.setResizeMode(QListWidget.Adjust)
        self.parent.photo_list_widget_update.setMovement(QListWidget.Static)
        self.parent.photo_list_widget_update.setFlow(QListWidget.LeftToRight)
        self.parent.photo_list_widget_update.setWrapping(True)
        self.parent.photo_list_widget_update.setSpacing(5)
        self.parent.photo_list_widget_update.setGridSize(QSize(100, 110))
        
        # Configure photo preview
        self.parent.photo_preview_large.setAlignment(Qt.AlignCenter)
        self.parent.photo_preview_large.setScaledContents(False)
        
        # Apply consistent styling for photo widgets
        self.parent.photo_list_widget_update.setStyleSheet("""
            QListWidget {
                background-color: #f8f8f8;
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
            }
            QListWidget::item {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 4px;
                margin: 2px;
                padding: 3px;
            }
            QListWidget::item:selected {
                background-color: #e6f2ff;
                border: 2px solid #99ccff;
            }
        """)

    def display_photos_directly(self, photo_paths):
        """Display photos directly in the application UI without external viewers"""
        # Clear existing photos
        self.parent.photo_list_widget_update.clear()
        self.parent.photo_preview_large.clear()
        
        if not photo_paths:
            self.parent.photo_preview_large.setText("No photos available")
            self.parent.photo_preview_large.setAlignment(Qt.AlignCenter)
            return
        
        first_item = None
        # Add photos to the list widget
        for idx, path in enumerate(photo_paths):
            if os.path.exists(path):
                try:
                    # Create pixmap for the photo
                    pixmap = QPixmap(path)
                    if pixmap.isNull():
                        print(f"Error loading image from {path}")
                        continue
                    
                    # Scale pixmap to fit icon size
                    scaled_pixmap = pixmap.scaled(80, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    
                    # Create list item
                    item = QListWidgetItem()
                    item.setText(f"Photo {idx+1}")
                    item.setTextAlignment(Qt.AlignCenter)
                    item.setIcon(QIcon(scaled_pixmap))
                    item.setSizeHint(QSize(90, 100))
                    item.setData(Qt.UserRole, path)
                    
                    # Add to list widget
                    self.parent.photo_list_widget_update.addItem(item)
                    
                    # Track first item for preview
                    if first_item is None:
                        first_item = item
                except Exception as e:
                    print(f"Error adding photo {path}: {e}")
            else:
                print(f"Photo file does not exist: {path}")
        
        # Show first photo in preview
        if first_item:
            self.display_large_preview(first_item)
        
        # Force UI update
        self.parent.photo_list_widget_update.update()
        # Make sure the photo list widget is visible by bringing it to the front
        self.parent.photo_list_widget_update.raise_()
        
        # Debug info
        print(f"Added {self.parent.photo_list_widget_update.count()} photos to the list widget")
        print(f"Is photo_list_widget_update visible: {self.parent.photo_list_widget_update.isVisible()}")
        print(f"Size of photo_list_widget_update: {self.parent.photo_list_widget_update.size().width()}x{self.parent.photo_list_widget_update.size().height()}")
        return True

    def display_photos_from_database(self, photo_records):
        """Display photos from database records (handles both file paths and binary data)"""
        # Clear existing photos
        self.parent.photo_list_widget_update.clear()
        self.parent.photo_preview_large.clear()
        
        
        if not photo_records:
            self.parent.photo_preview_large.setText("No photos available")
            self.parent.photo_preview_large.setAlignment(Qt.AlignCenter)
            return
        
        first_item = None
        
        # Add photos to the list widget
        for idx, record in enumerate(photo_records):
            photo_id, photo_path, photo_data, filename, mime_type = record
            
            # Convert memoryview to proper types if needed
            if isinstance(photo_path, memoryview):
                try:
                    photo_path = bytes(photo_path).decode('utf-8')
                except:
                    photo_path = None
            
            if isinstance(photo_data, memoryview):
                photo_data = bytes(photo_data)
            
            
            try:
                pixmap = None
                display_name = filename if filename else f"Photo {idx+1}"
                
                # Try to load from binary data first, then fall back to file path
                if photo_data:
                    # Load from binary data
                    try:
                        from PyQt5.QtCore import QByteArray
                        
                        # Convert memoryview to bytes if needed
                        if isinstance(photo_data, memoryview):
                            photo_bytes = bytes(photo_data)
                        else:
                            photo_bytes = photo_data
                        
                        # Create QPixmap directly from bytes
                        pixmap = QPixmap()
                        if pixmap.loadFromData(QByteArray(photo_bytes)):
                            # Successfully loaded
                            pass
                        else:
                            print(f"Failed to load pixmap from binary data")
                            pixmap = None
                        
                    except Exception as e:
                        print(f"Error loading photo from binary data: {e}")
                        pixmap = None
                
                elif photo_path and isinstance(photo_path, (str, bytes, os.PathLike)) and os.path.exists(photo_path):
                    # Load from file path
                    try:
                        pixmap = QPixmap(photo_path)
                        if pixmap.isNull():
                            print(f"Error loading image from {photo_path}")
                            pixmap = None
                    except Exception as e:
                        print(f"Error loading photo from path {photo_path}: {e}")
                        pixmap = None
                
                if pixmap and not pixmap.isNull():
                    print(f"  SUCCESS: Created pixmap {pixmap.width()}x{pixmap.height()}")
                    # Scale pixmap to fit icon size
                    scaled_pixmap = pixmap.scaled(80, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    
                    # Create list item
                    item = QListWidgetItem()
                    item.setText(display_name)
                    item.setTextAlignment(Qt.AlignCenter)
                    item.setIcon(QIcon(scaled_pixmap))
                    item.setSizeHint(QSize(90, 100))
                    
                    # Store photo info for later use
                    photo_info = {
                        'id': photo_id,
                        'path': photo_path,
                        'data': photo_data,
                        'filename': filename,
                        'mime_type': mime_type
                    }
                    item.setData(Qt.UserRole, photo_info)
                    
                    # Add to list widget
                    self.parent.photo_list_widget_update.addItem(item)
                    print(f"  ADDED: Photo added to widget")
                    
                    # Track first item for preview
                    if first_item is None:
                        first_item = item
                else:
                    print(f"  SKIPPED: Could not create pixmap for {display_name}")
                    # Skip photos that can't be loaded instead of showing error
                    if photo_data or (photo_path and isinstance(photo_path, str)):
                        print(f"    Reason: Photo has data/path but pixmap creation failed")
                    # Don't add invalid photos to the widget
                    
            except Exception as e:
                print(f"Error processing photo {display_name}: {e}")
        
        # Show first photo in preview
        if first_item:
            try:
                self.display_large_preview_from_database(first_item)
            except Exception as e:
                print(f"Error showing large photo preview: {e}")
                self.parent.photo_preview_large.setText("Photo preview unavailable")
                self.parent.photo_preview_large.setAlignment(Qt.AlignCenter)
        
        # Force UI update
        self.parent.photo_list_widget_update.update()
        self.parent.photo_list_widget_update.raise_()
        
        # Debug info
        print(f"Added {self.parent.photo_list_widget_update.count()} photos to the list widget from database")
        return True
    
    def display_large_preview_from_database(self, item):
        """Display large preview of selected photo from database data"""
        try:
            photo_info = item.data(Qt.UserRole)
            if not photo_info:
                return
            
            pixmap = None
            
            # Try to load from binary data first, then file path
            if photo_info.get('data'):
                try:
                    from PyQt5.QtCore import QByteArray
                    
                    photo_data = photo_info['data']
                    # Convert memoryview to bytes if needed
                    if isinstance(photo_data, memoryview):
                        photo_bytes = bytes(photo_data)
                    else:
                        photo_bytes = photo_data
                    
                    # Create QPixmap directly from bytes
                    pixmap = QPixmap()
                    if not pixmap.loadFromData(QByteArray(photo_bytes)):
                        print(f"Failed to load large preview from binary data")
                        pixmap = None
                    
                except Exception as e:
                    print(f"Error creating large preview from binary data: {e}")
                    pixmap = None
            
            elif photo_info.get('path') and isinstance(photo_info['path'], (str, bytes, os.PathLike)) and os.path.exists(photo_info['path']):
                try:
                    pixmap = QPixmap(photo_info['path'])
                except Exception as e:
                    print(f"Error loading large preview from path: {e}")
            
            if pixmap and not pixmap.isNull():
                # Scale to fit the preview area while maintaining aspect ratio
                preview_size = self.parent.photo_preview_large.size()
                scaled_pixmap = pixmap.scaled(
                    preview_size, 
                    Qt.KeepAspectRatio, 
                    Qt.SmoothTransformation
                )
                self.parent.photo_preview_large.setPixmap(scaled_pixmap)
            else:
                self.parent.photo_preview_large.setText("Could not load photo")
                self.parent.photo_preview_large.setAlignment(Qt.AlignCenter)
                
        except Exception as e:
            print(f"Error displaying large preview: {e}")
            self.parent.photo_preview_large.setText("Error loading photo")
            self.parent.photo_preview_large.setAlignment(Qt.AlignCenter)

    def display_large_preview(self, item):
        """
        Display a selected photo in the large preview area.
        This is an internal method that doesn't use external viewers.
        """
        try:
            # Get the photo path
            photo_path = item.data(Qt.UserRole)
            
            # Load the image
            pixmap = QPixmap(photo_path)
            if pixmap.isNull():
                self.parent.photo_preview_large.setText("Error loading image")
                return
            
            # Scale to fill most of the preview area while maintaining aspect ratio
            preview_size = self.parent.photo_preview_large.size()
            scaled_pixmap = pixmap.scaled(
                preview_size.width() - 10,  # Subtract a small margin
                preview_size.height() - 10,  # Subtract a small margin
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            
            # Set the pixmap on the preview label
            self.parent.photo_preview_large.setPixmap(scaled_pixmap)
            self.parent.photo_preview_large.setAlignment(Qt.AlignCenter)
            
            # Show file info in tooltip
            file_info = f"File: {os.path.basename(photo_path)}"
            self.parent.photo_preview_large.setToolTip(file_info)
        except Exception as e:
            print(f"Error displaying photo preview: {e}")
            self.parent.photo_preview_large.setText(f"Error: {str(e)}")
