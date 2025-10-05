import pandas as pd
from PyQt5.QtWidgets import QFileDialog, QMessageBox, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QPushButton, QTextEdit, QApplication, QProgressBar, QCheckBox, QTableWidget, QTableWidgetItem, QHeaderView
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor
from collections import OrderedDict

class FlottaSelectionDialog(QDialog):
    def __init__(self, parent, flotte_list):
        super().__init__(parent)
        self.setWindowTitle("Seleziona Flotta per Importazione")
        self.setFixedSize(400, 250)
        self.setModal(True)  # Make dialog modal
        
        layout = QVBoxLayout()
        
        # Title
        title_label = QLabel("Seleziona la flotta da importare:")
        title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title_label)
        
        # Show available flotte
        if flotte_list:
            available_label = QLabel(f"Flotte disponibili: {', '.join(flotte_list)}")
            available_label.setWordWrap(True)
            available_label.setStyleSheet("color: #666; font-size: 10px;")
            layout.addWidget(available_label)
        
        # Flotta selector
        flotta_layout = QHBoxLayout()
        flotta_label = QLabel("Flotta:")
        self.flotta_combo = QComboBox()
        self.flotta_combo.setEditable(True)  # Allow typing
        self.flotta_combo.addItems(flotte_list)
        if flotte_list:
            self.flotta_combo.setCurrentIndex(0)  # Select first item by default
        flotta_layout.addWidget(flotta_label)
        flotta_layout.addWidget(self.flotta_combo)
        layout.addLayout(flotta_layout)
        
        # Add some spacing
        layout.addSpacing(10)
        
        # Buttons
        button_layout = QHBoxLayout()
        self.cancel_button = QPushButton("Annulla")
        self.ok_button = QPushButton("OK")
        
        # Set button properties
        self.ok_button.setDefault(True)
        self.cancel_button.clicked.connect(self.reject)
        self.ok_button.clicked.connect(self.accept)
        
        button_layout.addWidget(self.cancel_button)
        button_layout.addWidget(self.ok_button)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # Set focus to combo box
        self.flotta_combo.setFocus()
    
    def get_selected_flotta(self):
        return self.flotta_combo.currentText().strip()

class DuplicateHandlingDialog(QDialog):
    def __init__(self, parent, targa, existing_record, new_record, row_num):
        super().__init__(parent)
        self.setWindowTitle(f"⚠️ Duplicato Rilevato - Targa: {targa}")
        self.setModal(True)
        self.setFixedSize(800, 600)
        
        # Result variables
        self.action = None  # Will be set to 'overwrite', 'skip', 'add_new'
        self.apply_to_all = False
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Header
        header_label = QLabel(f"⚠️ Duplicato Rilevato per Targa: {targa}")
        header_label.setStyleSheet("""
            font-weight: bold; 
            font-size: 16px; 
            color: #d63384;
            padding: 10px;
            background-color: #f8d7da;
            border-radius: 5px;
            border: 1px solid #f5c6cb;
        """)
        header_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(header_label)
        
        # Info label
        info_label = QLabel(f"Riga {row_num}: È stato trovato un record esistente nel database con la stessa targa e data di entrata.")
        info_label.setWordWrap(True)
        info_label.setStyleSheet("font-size: 12px; color: #666; padding: 5px;")
        layout.addWidget(info_label)
        
        # Comparison table
        comparison_label = QLabel("📊 Confronto Record:")
        comparison_label.setStyleSheet("font-weight: bold; font-size: 14px; color: #495057;")
        layout.addWidget(comparison_label)
        
        # Create table for comparison
        self.comparison_table = QTableWidget()
        self.comparison_table.setColumnCount(3)
        self.comparison_table.setHorizontalHeaderLabels(["Campo", "Record Esistente", "Nuovo Record"])
        
        # Populate comparison table
        self._populate_comparison_table(existing_record, new_record)
        
        # Style the table
        self.comparison_table.setStyleSheet("""
            QTableWidget {
                border: 1px solid #dee2e6;
                border-radius: 5px;
                background-color: white;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #dee2e6;
            }
            QHeaderView::section {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                padding: 8px;
                font-weight: bold;
            }
        """)
        
        # Adjust column widths
        header = self.comparison_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        
        layout.addWidget(self.comparison_table)
        
        # Action selection
        action_label = QLabel("🔧 Scegli l'azione da eseguire:")
        action_label.setStyleSheet("font-weight: bold; font-size: 14px; color: #495057; margin-top: 10px;")
        layout.addWidget(action_label)
        
        # Action buttons
        button_layout = QHBoxLayout()
        
        self.overwrite_button = QPushButton("🔄 Sovrascrivi Record Esistente")
        self.overwrite_button.setStyleSheet("""
            QPushButton {
                background-color: #ffc107;
                color: #212529;
                border: none;
                border-radius: 5px;
                padding: 10px 15px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #e0a800;
            }
        """)
        self.overwrite_button.clicked.connect(lambda: self._set_action('overwrite'))
        
        self.skip_button = QPushButton("⏭️ Salta Questo Record")
        self.skip_button.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 10px 15px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
        """)
        self.skip_button.clicked.connect(lambda: self._set_action('skip'))
        
        self.add_new_button = QPushButton("➕ Aggiungi Come Nuovo")
        self.add_new_button.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 10px 15px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self.add_new_button.clicked.connect(lambda: self._set_action('add_new'))
        
        button_layout.addWidget(self.overwrite_button)
        button_layout.addWidget(self.skip_button)
        button_layout.addWidget(self.add_new_button)
        layout.addLayout(button_layout)
        
        # "Apply to all" checkbox
        self.apply_all_checkbox = QCheckBox("✅ Applica questa scelta a tutti i duplicati successivi")
        self.apply_all_checkbox.setStyleSheet("""
            QCheckBox {
                font-weight: bold;
                color: #495057;
                padding: 10px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
            }
        """)
        layout.addWidget(self.apply_all_checkbox)
        
        # Bottom buttons
        bottom_layout = QHBoxLayout()
        
        cancel_button = QPushButton("❌ Annulla Importazione")
        cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 8px 15px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        cancel_button.clicked.connect(self.reject)
        
        bottom_layout.addStretch()
        bottom_layout.addWidget(cancel_button)
        layout.addLayout(bottom_layout)
        
        # Make overwrite button the default
        self.overwrite_button.setDefault(True)
        self.overwrite_button.setFocus()
    
    def _populate_comparison_table(self, existing_record, new_record):
        """Populate the comparison table with record data"""
        # Define important fields to compare
        important_fields = [
            'targa', 'telaio', 'modello', 'flotta', 'entrata', 'data_incarico',
            'stato', 'ditta', 'data_autorizzazione', 'prev_uscita', 'data_consegnata',
            'note', 'km', 'provenienza', 'venduta'
        ]
        
        row_count = 0
        
        for field in important_fields:
            existing_value = existing_record.get(field, '')
            new_value = new_record.get(field, '')
            
            # Only show rows where there's a difference or both have values
            if existing_value or new_value:
                self.comparison_table.setRowCount(row_count + 1)
                
                # Field name
                field_item = QTableWidgetItem(self._format_field_name(field))
                field_item.setFlags(Qt.ItemIsEnabled)
                field_item.setBackground(QColor(211, 211, 211))  # Light gray
                self.comparison_table.setItem(row_count, 0, field_item)
                
                # Existing value
                existing_item = QTableWidgetItem(str(existing_value) if existing_value else "")
                existing_item.setFlags(Qt.ItemIsEnabled)
                if existing_value != new_value:
                    existing_item.setBackground(QColor(255, 255, 0))  # Yellow
                self.comparison_table.setItem(row_count, 1, existing_item)
                
                # New value
                new_item = QTableWidgetItem(str(new_value) if new_value else "")
                new_item.setFlags(Qt.ItemIsEnabled)
                if existing_value != new_value:
                    new_item.setBackground(QColor(144, 238, 144))  # Light green
                self.comparison_table.setItem(row_count, 2, new_item)
                
                row_count += 1
        
        # Resize rows to content
        self.comparison_table.resizeRowsToContents()
    
    def _format_field_name(self, field):
        """Format field names for display"""
        field_names = {
            'targa': 'Targa',
            'telaio': 'Telaio',
            'modello': 'Modello',
            'flotta': 'Flotta',
            'entrata': 'Data Entrata',
            'data_incarico': 'Data Incarico',
            'stato': 'Stato',
            'ditta': 'Ditta',
            'data_autorizzazione': 'Data Autorizzazione',
            'prev_uscita': 'Previsto Uscita',
            'data_consegnata': 'Data Consegnata',
            'note': 'Note',
            'km': 'Km',
            'provenienza': 'Provenienza',
            'venduta': 'Venduta'
        }
        return field_names.get(field, field.replace('_', ' ').title())
    
    def _set_action(self, action):
        """Set the selected action and close dialog"""
        self.action = action
        self.apply_to_all = self.apply_all_checkbox.isChecked()
        self.accept()
    
    def get_action(self):
        """Return the selected action"""
        return self.action
    
    def get_apply_to_all(self):
        """Return whether to apply to all duplicates"""
        return self.apply_to_all

class ImportProgressDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("📊 Importazione Excel per Flotta")
        self.setFixedSize(1000, 700)
        self.setModal(True)
        
        # Disable close button and make non-closeable until done
        self.setWindowFlags(Qt.Dialog | Qt.WindowTitleHint | Qt.CustomizeWindowHint)
        
        # Main layout - simpler background
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(25, 25, 25, 25)
        
        # Set dialog background
        self.setStyleSheet("""
            QDialog {
                background-color: #f8f9fa;
            }
        """)
        
        # Simple title
        title_label = QLabel("📊 Importazione Excel per Flotta")
        title_label.setStyleSheet("""
            font-weight: bold; 
            font-size: 20px; 
            color: #2c3e50;
            padding: 10px;
            background-color: white;
            border-radius: 8px;
            border: 2px solid #4a90e2;
        """)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Current status - larger and clearer
        self.status_label = QLabel("🔄 Inizializzazione...")
        self.status_label.setStyleSheet("""
            font-size: 18px; 
            font-weight: bold;
            color: #2c3e50; 
            padding: 15px;
            background-color: white;
            border-radius: 8px;
            border: 1px solid #dee2e6;
        """)
        layout.addWidget(self.status_label)
        
        # Progress bar - larger
        self.progress_bar = QProgressBar()
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #dee2e6;
                border-radius: 8px;
                background-color: #f8f9fa;
                text-align: center;
                font-weight: bold;
                font-size: 16px;
                height: 30px;
            }
            QProgressBar::chunk {
                background-color: #4a90e2;
                border-radius: 6px;
            }
        """)
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        # Progress counters - larger text
        self.progress_label = QLabel("📈 Record elaborati: 0 / 0 (0%)")
        self.progress_label.setStyleSheet("""
            font-size: 16px; 
            font-weight: bold;
            color: #495057;
            padding: 10px;
            background-color: white;
            border-radius: 8px;
            border: 1px solid #dee2e6;
        """)
        self.progress_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.progress_label)
        
        # Statistics - simple and large
        stats_layout = QHBoxLayout()
        self.stats_labels = {}
        
        # Create simple stat labels
        stat_info = [
            ("✅ Elaborati:", "elaborati", "#28a745"),
            ("🔄 Aggiornati:", "aggiornati", "#17a2b8"), 
            ("🆕 Inseriti:", "inseriti", "#007bff"),
            ("⚠️ Saltati:", "saltati", "#dc3545")
        ]
        
        for text, key, color in stat_info:
            stat_label = QLabel(f"{text} 0")
            stat_label.setStyleSheet(f"""
                font-size: 16px;
                font-weight: bold;
                color: {color};
                padding: 12px;
                background-color: white;
                border-radius: 8px;
                border: 2px solid {color};
            """)
            stat_label.setAlignment(Qt.AlignCenter)
            self.stats_labels[key] = stat_label
            stats_layout.addWidget(stat_label)
        
        layout.addLayout(stats_layout)
        
        # Detailed log section - much larger
        log_header = QLabel("📋 Dettagli Elaborazione")
        log_header.setStyleSheet("""
            font-weight: bold; 
            font-size: 16px; 
            color: #2c3e50;
            padding: 8px;
            background-color: white;
            border-radius: 8px;
            border: 1px solid #dee2e6;
        """)
        log_header.setAlignment(Qt.AlignCenter)
        layout.addWidget(log_header)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: white;
                border: 2px solid #dee2e6;
                border-radius: 8px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                padding: 15px;
                color: #495057;
                line-height: 1.4;
            }
        """)
        # Give much more space to the log - no max height limit
        self.log_text.setMinimumHeight(250)
        layout.addWidget(self.log_text)
        
        # Smaller close button
        self.close_button = QPushButton("🔒 Elaborazione in corso...")
        self.close_button.clicked.connect(self.accept)
        self.close_button.setEnabled(False)
        self.close_button.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: bold;
                font-size: 14px;
                min-height: 15px;
                max-width: 150px;
            }
            QPushButton:hover:enabled {
                background-color: #28a745;
            }
            QPushButton:disabled {
                background-color: #adb5bd;
            }
        """)
        
        # Center the smaller button
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(self.close_button)
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # Track progress
        self.processed_count = 0
        self.total_count = 0
        self.updated_count = 0
        self.inserted_count = 0
        self.skipped_count = 0
    
    def set_total_records(self, total):
        self.total_count = total
        self.update_progress()
    
    def update_status(self, message):
        # Add emoji prefix for better visual feedback
        if "Elaborazione record" in message:
            self.status_label.setText(f"⚙️ {message}")
        elif "Lettura" in message:
            self.status_label.setText(f"📖 {message}")
        elif "Filtraggio" in message:
            self.status_label.setText(f"🔍 {message}")
        else:
            self.status_label.setText(f"🔄 {message}")
        # Force immediate update
        QApplication.processEvents()
    
    def add_log(self, message):
        # Add timestamp for better tracking
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message}"
        self.log_text.append(formatted_message)
        # Auto scroll to bottom
        cursor = self.log_text.textCursor()
        cursor.movePosition(cursor.End)
        self.log_text.setTextCursor(cursor)
        # Force immediate update
        QApplication.processEvents()
    
    def add_record_check(self, row_num, targa, status, details=""):
        """Add detailed record checking information with better formatting"""
        if status == "checking":
            self.add_log(f"🔍 Riga {row_num:3d}: Controllo targa '{targa}'...")
        elif status == "skip_no_targa":
            self.add_log(f"⚠️ Riga {row_num:3d}: SALTATA - Targa mancante o vuota")
        elif status == "skip_no_match":
            self.add_log(f"⚠️ Riga {row_num:3d}: SALTATA - {details}")
        elif status == "found_existing":
            self.add_log(f"📋 Riga {row_num:3d}: Targa '{targa}' - Record esistente trovato nel database")
        elif status == "new_record":
            self.add_log(f"🆕 Riga {row_num:3d}: Targa '{targa}' - Nuovo record da inserire")
        elif status == "updated":
            self.add_log(f"✅ Riga {row_num:3d}: Targa '{targa}' - AGGIORNATO con successo")
        elif status == "inserted":
            self.add_log(f"✅ Riga {row_num:3d}: Targa '{targa}' - INSERITO con successo")
        elif status == "user_overwrite":
            self.add_log(f"🔄 Riga {row_num:3d}: Targa '{targa}' - SOVRASCRITTO per scelta utente")
        elif status == "user_skip":
            self.add_log(f"⏭️ Riga {row_num:3d}: Targa '{targa}' - SALTATO per scelta utente")
        elif status == "user_add_new":
            self.add_log(f"➕ Riga {row_num:3d}: Targa '{targa}' - AGGIUNTO COME NUOVO per scelta utente")
        elif status == "auto_overwrite":
            self.add_log(f"🔄 Riga {row_num:3d}: Targa '{targa}' - AGGIORNAMENTO AUTOMATICO (stesso lavoro)")
        elif status == "error":
            self.add_log(f"❌ Riga {row_num:3d}: Targa '{targa}' - ERRORE: {details}")
        
        QApplication.processEvents()
    
    def increment_progress(self):
        self.processed_count += 1
        self.update_progress()
    
    def update_progress(self):
        if self.total_count > 0:
            percentage = (self.processed_count / self.total_count) * 100
            self.progress_bar.setValue(int(percentage))
            self.progress_label.setText(f"📈 Record elaborati: {self.processed_count} / {self.total_count} ({percentage:.1f}%)")
        else:
            self.progress_label.setText(f"📈 Record elaborati: {self.processed_count}")
        
        # Update statistics labels with new format
        self.stats_labels['elaborati'].setText(f"✅ Elaborati: {self.processed_count}")
        self.stats_labels['aggiornati'].setText(f"🔄 Aggiornati: {self.updated_count}")
        self.stats_labels['inseriti'].setText(f"🆕 Inseriti: {self.inserted_count}")
        self.stats_labels['saltati'].setText(f"⚠️ Saltati: {self.skipped_count}")
        
        QApplication.processEvents()
    
    def update_stats(self, updated=0, inserted=0, skipped=0):
        """Update individual statistics counters"""
        self.updated_count += updated
        self.inserted_count += inserted
        self.skipped_count += skipped
        self.update_progress()
    
    def enable_close(self):
        self.close_button.setEnabled(True)
        self.close_button.setText("✅ Chiudi")
        self.status_label.setText("✅ Importazione completata con successo!")
        self.status_label.setStyleSheet("""
            font-size: 14px; 
            font-weight: bold;
            color: #28a745; 
            padding: 5px;
            background: transparent;
        """)
        self.progress_bar.setValue(100)
        QApplication.processEvents()

class FlottaImporter:
    def __init__(self, parent):
        self.parent = parent
        self.conn = parent.conn

    def import_for_flotta(self):
        """
        Main function to handle the import process for a specific flotta.
        It orchestrates flotta selection, file selection, and data processing.
        """
        print("🚀 Starting flotta import process...")
        
        # Step 1: Get available flotte from database
        try:
            print("📋 Getting available flotte from database...")
            flotte_list = self._get_available_flotte()
            print(f"📋 Found {len(flotte_list)} flotte: {flotte_list}")
        except Exception as e:
            print(f"❌ Error getting flotte: {str(e)}")
            QMessageBox.critical(self.parent, 'Errore Database', f'Impossibile recuperare le flotte: {str(e)}')
            return

        # Step 2: Show flotta selection dialog
        print("📋 Showing flotta selection dialog...")
        try:
            dialog = FlottaSelectionDialog(self.parent, flotte_list)
            print("📋 Dialog created, showing...")
            
            # Process events to ensure dialog shows properly
            from PyQt5.QtWidgets import QApplication
            QApplication.processEvents()
            
            result = dialog.exec_()
            print(f"📋 Dialog result: {result}")
            if result != QDialog.Accepted:
                print("❌ User cancelled flotta selection")
                return
            
            selected_flotta = dialog.get_selected_flotta()
            print(f"✅ Selected flotta: {selected_flotta}")
        except Exception as e:
            print(f"❌ Error in flotta selection dialog: {str(e)}")
            import traceback
            print(f"❌ Full traceback: {traceback.format_exc()}")
            QMessageBox.critical(self.parent, 'Errore', f'Errore nella selezione della flotta: {str(e)}')
            return
        
        # Step 3: File selection
        print(f"📁 Showing file selection dialog for flotta: {selected_flotta}")
        try:
            options = QFileDialog.Options()
            file_path, _ = QFileDialog.getOpenFileName(
                self.parent, f"Importa Excel per Flotta: {selected_flotta}", "", "Excel Files (*.xlsx);;CSV Files (*.csv)", options=options
            )
            print(f"📁 File selected: {file_path}")
            if not file_path:
                print("❌ No file selected")
                return
        except Exception as e:
            print(f"❌ Error in file selection: {str(e)}")
            QMessageBox.critical(self.parent, 'Errore', f'Errore nella selezione del file: {str(e)}')
            return

        # Step 4: Process the import with progress dialog
        print("🔄 Creating progress dialog...")
        try:
            progress_dialog = ImportProgressDialog(self.parent)
            print("🔄 Progress dialog created, showing...")
            progress_dialog.show()
            print("🔄 Progress dialog shown")
        except Exception as e:
            print(f"❌ Error creating progress dialog: {str(e)}")
            QMessageBox.critical(self.parent, 'Errore', f'Errore nella creazione della finestra di progresso: {str(e)}')
            return
        
        # Start processing in a timer to avoid blocking the UI
        QTimer.singleShot(100, lambda: self._process_import(file_path, selected_flotta, progress_dialog))

    def _process_import(self, file_path, selected_flotta, progress_dialog):
        """Process the import in a way that doesn't block the UI"""
        try:
            progress_dialog.update_status("Lettura file Excel...")
            progress_dialog.add_log(f"📁 File selezionato: {file_path}")
            progress_dialog.add_log(f"🏢 Flotta selezionata: {selected_flotta}")
            
            # Process events to keep UI responsive
            QApplication.processEvents()
            
            # Try to read Excel with auto-detection of header row
            if file_path.endswith('.xlsx'):
                df = self._read_excel_with_header_detection(file_path, progress_dialog)
            elif file_path.endswith('.csv'):
                df = pd.read_csv(file_path)
            else:
                QMessageBox.warning(self.parent, 'Formato non supportato', 'Seleziona un file .xlsx o .csv')
                progress_dialog.close()
                return

            if df is None or len(df) == 0:
                QMessageBox.warning(self.parent, 'File Vuoto', 'Il file selezionato è vuoto o non contiene dati validi.')
                progress_dialog.close()
                return

            progress_dialog.add_log(f"📊 Righe trovate nel file: {len(df)}")
            progress_dialog.add_log(f"📊 Colonne trovate nel file Excel:")
            for i, col in enumerate(df.columns):
                progress_dialog.add_log(f"   Colonna {i+1} (lettera {chr(65+i)}): '{col}'")
            QApplication.processEvents()

            db_columns = self._get_db_columns()
            column_mapping = self._find_column_mappings(df.columns, db_columns)

            if not column_mapping:
                error_msg = f"Nessuna colonna del file Excel corrisponde a quelle richieste nel database.\n\nColonne Excel trovate:\n{', '.join(df.columns)}\n\nColonne database richieste:\n{', '.join(db_columns)}"
                QMessageBox.warning(self.parent, 'Errore di Formato', error_msg)
                progress_dialog.close()
                return

            progress_dialog.add_log(f"🔗 Mapping colonne: {len(column_mapping)} colonne mappate")
            for excel_col, db_col in column_mapping.items():
                progress_dialog.add_log(f"   '{excel_col}' → '{db_col}'")

            # Show which columns are missing
            missing_cols = set(db_columns) - set(column_mapping.values())
            if missing_cols:
                progress_dialog.add_log(f"⚠️ Colonne mancanti (verranno lasciate vuote): {', '.join(missing_cols)}")

            progress_dialog.update_status("Filtraggio dati per flotta...")
            QApplication.processEvents()

            # Filter data by selected flotta first
            if 'flotta' in column_mapping:
                flotta_col = next(k for k, v in column_mapping.items() if v == 'flotta')
                original_count = len(df)
                df = df[df[flotta_col].astype(str).str.upper() == selected_flotta.upper()]
                progress_dialog.add_log(f"🔍 Filtrato per flotta {selected_flotta}: {len(df)} righe (da {original_count})")
            else:
                progress_dialog.add_log("⚠️ Colonna 'flotta' non trovata nel file Excel")
                progress_dialog.add_log(f"🔧 Verrà assegnata automaticamente la flotta: {selected_flotta}")

            if len(df) == 0:
                QMessageBox.warning(self.parent, 'Nessun Dato', f'Nessuna riga trovata per la flotta {selected_flotta}')
                progress_dialog.close()
                return

            # Set total count for progress tracking
            progress_dialog.set_total_records(len(df))
            progress_dialog.update_status("Elaborazione record...")
            QApplication.processEvents()
            
            updated_count = 0
            inserted_count = 0
            skipped_count = 0
            
            # Variables for duplicate handling
            duplicate_action = None  # 'overwrite', 'skip', 'add_new'
            apply_to_all = False

            for index, row in df.iterrows():
                row_num = index + 1
                try:
                    # --- HARDCORE DEBUG: Log raw row data for the first 5 rows ---
                    if row_num <= 5:
                        progress_dialog.add_log(f"--- DEBUG: RAW DATA (Riga {row_num}) ---")
                        try:
                            # Convert row to a dictionary for cleaner logging
                            raw_data_dict = row.to_dict()
                            for col_name, val in raw_data_dict.items():
                                progress_dialog.add_log(f"  - Col: '{col_name}', Val: '{val}', Tipo: {type(val)}")
                        except Exception as log_e:
                            progress_dialog.add_log(f"  - Errore nel logging della riga: {log_e}")
                        progress_dialog.add_log("------------------------------------")
                    # --- END HARDCORE DEBUG ---

                    progress_dialog.update_status(f"Elaborazione record {row_num} di {len(df)}...")
                    
                    # Process row data and get detailed information
                    excel_data = self._process_row_data(row, db_columns, column_mapping, selected_flotta)
                    
                    # Debug: Show raw row data for first few records
                    if row_num <= 3:
                        progress_dialog.add_log(f"🔍 Debug Riga {row_num}:")
                        progress_dialog.add_log(f"   Dati grezzi: {dict(row)}")
                        progress_dialog.add_log(f"   Dati processati: {dict(excel_data)}")
                        progress_dialog.add_log(f"   ✅ Flotta assegnata: '{excel_data.get('flotta')}'")
                        progress_dialog.add_log(f"   ✅ Entrata (Data Arrivo): '{excel_data.get('entrata')}'")
                        progress_dialog.add_log(f"   ✅ Data Incarico: '{excel_data.get('data_incarico')}'")
                        progress_dialog.add_log(f"   ✅ Stato: '{excel_data.get('stato')}'")
                    
                    # Check if targa exists and is valid
                    targa = excel_data.get('targa', '').strip() if excel_data.get('targa') else ''
                    entrata = excel_data.get('entrata')

                    if not targa or not entrata:
                        if row_num <= 3:
                            progress_dialog.add_log(f"   ❌ Targa o data di entrata mancanti in riga {row_num}")
                        progress_dialog.add_record_check(row_num, targa or "N/A", "skip_no_match", "Targa o data di entrata mancanti.")
                        progress_dialog.update_stats(skipped=1)
                        skipped_count += 1
                        progress_dialog.increment_progress()
                        continue

                    # Smart duplicate detection logic
                    cursor = self.conn.cursor()
                    
                    # First check: exact match (same targa + same entrata)
                    cursor.execute("SELECT * FROM dati WHERE targa = %s AND entrata = %s", (targa, entrata))
                    exact_match = cursor.fetchone()
                    
                    if exact_match:
                        # Exact match found - automatically overwrite without asking user
                        db_data = dict(zip(db_columns, exact_match))
                        db_id = db_data.get('id')
                        
                        progress_dialog.add_log(f"🔄 Riga {row_num:3d}: Targa '{targa}' con stessa data entrata '{entrata}' - aggiornamento automatico (ID: {db_id})")
                        progress_dialog.add_record_check(row_num, targa, "found_existing")
                        
                        # Automatically overwrite - no user dialog
                        if self._update_record(cursor, excel_data, db_data):
                            progress_dialog.add_record_check(row_num, targa, "auto_overwrite")
                            progress_dialog.update_stats(updated=1)
                            updated_count += 1
                        else:
                            progress_dialog.add_record_check(row_num, targa, "error", "Errore durante l'aggiornamento automatico")
                            progress_dialog.update_stats(skipped=1)
                            skipped_count += 1
                        
                    else:
                        # Second check: same targa but different entrata
                        cursor.execute("SELECT * FROM dati WHERE targa = %s", (targa,))
                        targa_match = cursor.fetchone()
                        
                        if targa_match:
                            # Same targa but different entrata - ask user what to do
                            db_data = dict(zip(db_columns, targa_match))
                            db_id = db_data.get('id')
                            existing_entrata = db_data.get('entrata', 'N/A')
                            
                            progress_dialog.add_log(f"❗️ Riga {row_num:3d}: Targa '{targa}' già esistente ma con data entrata diversa")
                            progress_dialog.add_log(f"   - Esistente: '{existing_entrata}' vs Nuovo: '{entrata}'")
                            progress_dialog.add_record_check(row_num, targa, "found_existing")
                            
                            # If user hasn't chosen an action for all duplicates, show dialog
                            if not apply_to_all:
                                try:
                                    duplicate_dialog = DuplicateHandlingDialog(
                                        self.parent, targa, db_data, excel_data, row_num
                                    )
                                    
                                    if duplicate_dialog.exec_() == QDialog.Accepted:
                                        duplicate_action = duplicate_dialog.get_action()
                                        apply_to_all = duplicate_dialog.get_apply_to_all()
                                        
                                        progress_dialog.add_log(f"👤 Utente ha scelto: {duplicate_action}")
                                        if apply_to_all:
                                            progress_dialog.add_log("🔄 Applicando la scelta a tutti i duplicati successivi")
                                    else:
                                        # User cancelled - stop import
                                        progress_dialog.add_log("❌ Importazione annullata dall'utente")
                                        progress_dialog.enable_close()
                                        return
                                except Exception as e:
                                    progress_dialog.add_log(f"❌ Errore nel mostrare il dialogo: {str(e)}")
                                    duplicate_action = 'overwrite'  # Default fallback
                            
                            # Handle the user's choice for targa duplicates
                            if duplicate_action == 'overwrite':
                                if self._update_record(cursor, excel_data, db_data):
                                    progress_dialog.add_record_check(row_num, targa, "user_overwrite")
                                    progress_dialog.update_stats(updated=1)
                                    updated_count += 1
                                else:
                                    progress_dialog.add_record_check(row_num, targa, "error", "Errore durante l'aggiornamento")
                                    progress_dialog.update_stats(skipped=1)
                                    skipped_count += 1
                            
                            elif duplicate_action == 'skip':
                                progress_dialog.add_record_check(row_num, targa, "user_skip")
                                progress_dialog.update_stats(skipped=1)
                                skipped_count += 1
                            
                            elif duplicate_action == 'add_new':
                                if self._insert_record(cursor, excel_data, force_new=True):
                                    progress_dialog.add_record_check(row_num, targa, "user_add_new")
                                    progress_dialog.update_stats(inserted=1)
                                    inserted_count += 1
                                else:
                                    progress_dialog.add_record_check(row_num, targa, "error", "Errore durante l'inserimento del nuovo record")
                                    progress_dialog.update_stats(skipped=1)
                                    skipped_count += 1
                            
                            else:
                                # Unknown action - default to skip
                                progress_dialog.add_log(f"⚠️ Azione sconosciuta '{duplicate_action}' - saltando record")
                                progress_dialog.add_record_check(row_num, targa, "skip_no_match", "Azione sconosciuta")
                                progress_dialog.update_stats(skipped=1)
                                skipped_count += 1
                        
                        else:
                            # No duplicate found - insert new record
                            progress_dialog.add_record_check(row_num, targa, "new_record")
                            
                            if self._insert_record(cursor, excel_data):
                                progress_dialog.add_record_check(row_num, targa, "inserted")
                                progress_dialog.update_stats(inserted=1)
                                inserted_count += 1
                            else:
                                progress_dialog.add_record_check(row_num, targa, "error", "Errore durante l'inserimento")
                                progress_dialog.update_stats(skipped=1)
                                skipped_count += 1
                    
                    cursor.close()

                    # Update progress counter
                    progress_dialog.increment_progress()

                    # Process events every 3 records to keep UI responsive and show more frequent updates
                    if row_num % 3 == 0:
                        QApplication.processEvents()

                except Exception as e:
                    error_details = f"{type(e).__name__}: {str(e)}"
                    progress_dialog.add_record_check(row_num, targa if 'targa' in locals() else "N/A", "error", error_details)
                    progress_dialog.update_stats(skipped=1)
                    skipped_count += 1
                    progress_dialog.increment_progress()
            
            # Final summary
            progress_dialog.add_log(f"\n📋 RIEPILOGO IMPORTAZIONE:")
            progress_dialog.add_log(f"🔄 Record aggiornati: {updated_count}")
            progress_dialog.add_log(f"🆕 Nuovi record inseriti: {inserted_count}")
            progress_dialog.add_log(f"⚠️ Record saltati: {skipped_count}")
            progress_dialog.add_log(f"📊 Totale elaborato: {updated_count + inserted_count + skipped_count}")
            
            progress_dialog.enable_close()

            # Refresh data view if possible
            if (hasattr(self.parent, 'inserimento_dati_tab') and 
                hasattr(self.parent.inserimento_dati_tab.helper, 'load_recent_records')):
                self.parent.inserimento_dati_tab.helper.load_recent_records()

        except Exception as e:
            progress_dialog.add_log(f"❌ ERRORE CRITICO: {str(e)}")
            progress_dialog.enable_close()
            QMessageBox.critical(self.parent, 'Errore Critico', f'Si è verificato un errore durante l\'importazione: {str(e)}')

    def _get_available_flotte(self):
        """Gets list of unique flotte from the database, filtering out telaio numbers."""
        try:
            print("🔍 Executing database query for flotte...")
            cursor = self.conn.cursor()
            cursor.execute("SELECT DISTINCT flotta FROM dati WHERE flotta IS NOT NULL AND flotta != '' ORDER BY flotta")
            all_flotte = [row[0] for row in cursor.fetchall()]
            cursor.close()
            
            # Filter out values that look like telaio/VIN numbers (typically 17 characters and alphanumeric)
            real_flotte = []
            for flotta in all_flotte:
                flotta_str = str(flotta).strip().upper()
                # Skip if it looks like a VIN (17 chars, mostly letters/numbers)
                # or if it's just "TELAIO" or contains specific VIN patterns
                if (len(flotta_str) == 17 and flotta_str.isalnum()) or \
                   flotta_str == 'TELAIO' or \
                   any(pattern in flotta_str for pattern in ['VF7', 'VR3', 'VR7', 'VX', 'WF0', 'ZAC', 'ZAR', 'ZFA', 'ZLA', 'ZPY', 'L6T', 'LR', 'LSJ']):
                    print(f"🔍 Skipping VIN-like value: {flotta_str}")
                    continue
                real_flotte.append(flotta)
            
            print(f"🔍 Query completed, found {len(all_flotte)} total values, filtered to {len(real_flotte)} real flotte: {real_flotte}")
            return real_flotte
        except Exception as e:
            print(f"❌ Error in _get_available_flotte: {str(e)}")
            raise

    def _get_db_columns(self):
        """Gets all column names from the 'dati' table."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM dati LIMIT 0")
        columns = [desc[0] for desc in cursor.description]
        cursor.close()
        return columns

    def _find_column_mappings(self, excel_columns, db_columns):
        """
        Maps excel columns to database columns with more robust, flexible matching.
        This version prioritizes a dictionary of known patterns and is less strict.
        """
        column_mapping = {}
        unmapped_excel_cols = list(excel_columns)
        
        # This dictionary is the source of truth. It maps a DB field to a list of
        # possible substrings or patterns to find in the Excel column headers.
        # The patterns are ordered from most specific to least specific to avoid
        # incorrect matches (e.g., 'mecc' matching 'collaudo mecc').
        field_patterns = {
            'targa': ['targa'],
            'modello': ['modello'],
            'telaio': ['telaio'],
            'km': ['km', 'chilometraggio'],
            'flotta': ['flotta'],
            'provenienza': ['provenienza'],
            'incarico_filiale': ['incarico filiale', 'incarico_filiale'],
            'venduta': ['venduta'],
            'stato': ['stato'],
            'ditta': ['ditta'],
            'note': ['note'],
            
            # --- Date Fields ---
            'entrata': ['data arrivo', 'data_arrivo', 'entrata'],
            'data_incarico': ['data incarico', 'data_incarico'],
            'data_autorizzazione': ['data autorizzazione', 'data_autorizzazione'],
            'prev_uscita': ['previsto fine lavori', 'prev_uscita', 'prev. uscita'],
            'data_pronta': ['data fine lavori', 'data_pronta', 'data pronto'],
            'data_consegnata': ['data consegna', 'data_consegnata', 'consegnata'],
            'data_riconsegnata_da_stock': ['data riconsegnata stock', 'data_riconsegnata_da_stock'],
            
            'inizio_mecc': ['inizio mecc'],
            'fine_mecc': ['fine mecc'],
            'inizio_carr': ['inizio carr'],
            'fine_carr': ['fine carr'],
            'data_collaudo_mecc': ['collaudo mecc'],
            'data_collaudata_carr': ['collaudo carr', 'collaudata carr'], # Note: "carr" is for carrozzeria
            'data_lavaggio': ['lavaggio'],
            'data_controllo_finale': ['controllo finale'],
            'data_photoshooting': ['photoshooting'],
            'data_casa_madre': ['casa madre'],
            'data_altri_lavori': ['altri lavori'],
            
            # --- Legacy or complex fields ---
            'gg_lavorazione_carr': ['gg lav carr', 'gg_lavorazione_carr'],
            'downtime': ['downtime'],
        }

        # Normalize Excel column names for matching (lower case, no underscores)
        normalized_excel_map = {
            str(col).lower().replace('_', ' ').strip(): col 
            for col in unmapped_excel_cols
        }

        for db_col, patterns in field_patterns.items():
            if db_col in column_mapping.values():
                continue # Skip if this db_col has already been mapped

            for pattern in patterns:
                # Find the first Excel column that contains the pattern
                found_match = None
                for norm_excel_col, orig_excel_col in normalized_excel_map.items():
                    if pattern in norm_excel_col:
                        found_match = orig_excel_col
                        break
                
                if found_match:
                    # We found a match, map it
                    column_mapping[found_match] = db_col
                    
                    # Remove it from future searches to prevent re-mapping
                    del normalized_excel_map[str(found_match).lower().replace('_', ' ').strip()]
                    
                    # Move to the next db_col
                    break
                    
        return column_mapping

    def _process_row_data(self, row, db_columns, column_mapping, selected_flotta=None):
        """Processes a single row from the dataframe, handling data types."""
        processed_data = OrderedDict()
        
        # Create reverse mapping (db_col -> excel_col)
        reverse_mapping = {db_col: excel_col for excel_col, db_col in column_mapping.items()}
        
        for col in db_columns:
            value = None
            if col in reverse_mapping:
                excel_col = reverse_mapping[col]
                value = row[excel_col]
                
                date_cols = [
                    'entrata', 'data_incarico', 'inizio_mecc', 'fine_mecc',
                    'inizio_carr', 'fine_carr', 'prev_uscita', 'data_consegnata', 
                    'data_autorizzazione', 'data_pronta', 'data_riconsegnata_da_stock', 
                    'data_fine_lavori', 'data_non_autorizzata', 'data_gestione_altri_reparti',
                    'data_attesa_perizia', 'data_attesa_autorizzazione', 'data_iniziare_carr',
                    'data_iniziare_mecc', 'data_casa_madre', 'data_altri_lavori',
                    'data_pronta_da_riconsegnare', 'data_in_stock_luvardo', 'data_collaudo_carr',
                    'data_collaudo_mecc', 'data_lavaggio', 'data_controllo_finale', 'data_photoshooting',
                    'attesa_ricambi_first', 'attesa_ricambi_recent', 'ricambi_ricevuti'
                ]

                if col in date_cols:
                    original_value_for_debug = value
                    if pd.isna(value) or str(value).strip() in ('', 'NaT'):
                        if str(original_value_for_debug).strip() not in ('', 'nan', 'NaT'):
                             print(f"ℹ️ DEBUG: La data per la colonna '{col}' era vuota o NaT. Valore originale: '{original_value_for_debug}'. Impostato a None.")
                        value = None
                    else:
                        try:
                            # Use pandas to_datetime which is robust for various formats
                            # dayfirst=True is crucial for Italian formats like dd/mm/yyyy
                            parsed_date = pd.to_datetime(value, dayfirst=True)
                            if pd.notna(parsed_date):
                                value = parsed_date.strftime('%d/%m/%Y')
                            else:
                                print(f"⚠️  DEBUG: Impossibile analizzare la data per la colonna '{col}'. Parsed as NaT. Valore originale: '{original_value_for_debug}'. Impostato a None.")
                                value = None
                        except (ValueError, TypeError) as e:
                            print(f"⚠️  DEBUG: Impossibile analizzare la data per la colonna '{col}'. Valore originale: '{original_value_for_debug}'. Errore: {e}. Impostato a None.")
                            value = None

                elif pd.isna(value):
                    value = None
                else:
                    # Handle numeric fields properly to avoid .0 suffixes
                    numeric_cols = ['km', 'pezzi_carr', 'gg_entrata_data_incarico', 'gg_inizio_meccanica',
                                  'gg_inizio_carr', 'gg_lavorazione_mecc', 'gg_lavorazione_carr', 'downtime']
                    
                    if col in numeric_cols:
                        # For numeric fields, check if it's a whole number
                        try:
                            float_val = float(value)
                            if float_val.is_integer():
                                value = str(int(float_val))  # Convert to int to remove .0
                            else:
                                value = str(float_val)  # Keep decimals if present
                        except (ValueError, TypeError):
                            value = str(value).strip()  # Fallback to string conversion
                    else:
                        value = str(value).strip()
            
            processed_data[col] = value
        
        # CRITICAL FIXES:
        # 1. Ensure flotta is always set to the selected flotta
        if selected_flotta:
            processed_data['flotta'] = selected_flotta
            
        # 2. Ensure data_incarico is set from entrata (Data Arrivo)
        if processed_data.get('entrata') and not processed_data.get('data_incarico'):
            processed_data['data_incarico'] = processed_data['entrata']
            
        # 3. Map Excel stato values to database stato values using comprehensive mapping
        if processed_data.get('stato'):
            original_stato = str(processed_data['stato']).strip()
            
            # Call the new helper function to map imported stato and ditta
            new_stato, new_ditta = self._map_import_stato_ditta(original_stato)
            
            # Set the final stato and ditta
            processed_data['stato'] = new_stato
            if new_ditta is not None:
                processed_data['ditta'] = new_ditta
        
        # 4. Handle special logic for final 'delivered' states
        final_delivery_states = ['24 Riconsegnata lavorata', '25 Riconsegnata da Stock']
        if processed_data.get('stato') in final_delivery_states:
            # For these stati, data_consegnata and data_riconsegnata_da_stock should be synchronized.
            # We take whichever value is available from the import, giving precedence to data_consegnata.
            final_date = processed_data.get('data_consegnata') or processed_data.get('data_riconsegnata_da_stock')

            if final_date:
                processed_data['data_consegnata'] = final_date
                processed_data['data_riconsegnata_da_stock'] = final_date
                print(f"ℹ️ Targa {processed_data.get('targa')}: Stato finale '{processed_data.get('stato')}' - sincronizzando data_consegnata e data_riconsegnata_da_stock a '{final_date}'.")

        # 5. Log when important fields are being imported
        log_important_fields = ['incarico_filiale', 'provenienza', 'prev_uscita']
        for field in log_important_fields:
            if processed_data.get(field):
                print(f"📋 Campo '{field}' importato: '{processed_data[field]}'")
                
        return processed_data
        
    def _map_import_stato_ditta(self, import_stato):
        """
        Maps an imported stato value from Excel to the correct database
        stato and ditta values.
        Returns: a tuple (new_stato, new_ditta)
        """
        import_stato_clean = str(import_stato).strip()
        import_stato_lower = import_stato_clean.lower()

        # --- PRIORITY 1: Exact matches for the most specific final states ---
        # This is crucial to prevent "Riconsegnata da Stock" from being mapped as "Consegnata".
        if 'riconsegnata da stock' in import_stato_lower:
            return '25 Riconsegnata da Stock', None
        if 'riconsegnata lavorata' in import_stato_lower:
            return '24 Riconsegnata lavorata', None

        # --- PRIORITY 2: Reverse mapping for "In Carr." states ---
        in_carr_reverse_map = {
            '05 In Carr. 1 B': ('Lavorazione Carr.', 'B2B'),
            '06 In Carr. 2 H': ('Lavorazione Carr.', 'HPS'),
            '07 In Carr. 3 P': ('Lavorazione Carr.', 'PIBO'),
            '08 In Carr. 4 I': ('Lavorazione Carr.', 'ENTERPRISE'),
            '09 In Carr. 5 R': ('Lavorazione Carr.', 'REDCAR'),
            '10 In Carr. 6 BC': ('Lavorazione Carr.', 'B2C'),
        }

        for key, (mapped_stato, mapped_ditta) in in_carr_reverse_map.items():
            if key.lower() in import_stato_clean.lower():
                return mapped_stato, mapped_ditta

        # Mapping for other display stati to their standard database format.
        status_mapping = {
            'in stock luxardo': '01 In Stock Luxardo',
            'attesa perizia': '02 Attesa Perizia',
            'attesa autorizzazione': '03 Attesa Autorizz.',
            'attesa autoriz.': '03 Attesa Autorizz.',
            'iniziare carr.': '04 Iniziare Carr.',
            'lavorazione carr.': 'Lavorazione Carr.',
            'attesa ricambi': '11 Attesa Ricambi',
            'collaudo carr.': '12 Collaudo Carr.',
            'iniziare mecc.': '13 Iniziare Mecc.',
            'lavorazione mecc.': '14 In Meccanica',
            'in meccanica': '14 In Meccanica',
            'collaudo mecc.': '15 Collaudo Mecc.',
            'rettifica cerchi': '16 Rettifica cerchi',
            'lavorazione cerchi': '16 Rettifica cerchi',
            'altri lavori': '17 Altri lavori',
            'in casa madre': '18 In Casa Madre',
            'casa madre': '18 In Casa Madre',
            'lavaggio': '19 Lavaggio',
            'controllo finale': '20 Controllo Finale',
            'photoshooting': '21 Photoshooting',
            'pronta oggi': '22 Pronta Oggi',
            'pronta': '22 Pronta Oggi',
            'pronta da riconsegnare': '23 Pronta da riconsegnare',
            'consegnata': '24 Riconsegnata lavorata', # General "consegnata" maps to 24
            'non autorizzata': '26 Non Autorizzata',
            'gestione altri reparti': '27 Gestione Altri Reparti',
            '26': '26 Non Autorizzata',
            '27': '27 Gestione Altri Reparti',
        }
        
        for key, value in status_mapping.items():
            if key == import_stato_lower:
                return value, None
        
        import re
        if re.match(r'^\d{1,2}\s', import_stato_clean):
            return import_stato_clean, None

        return import_stato_clean, None

    def _get_stato_rank(self, stato_str):
        """Returns an integer rank for a given stato string to determine its order in the workflow."""
        if not isinstance(stato_str, str):
            return 0
        
        stato_lower = stato_str.lower().strip()
        
        # Regex for numbered states
        import re
        match = re.match(r'^(\d{1,2})', stato_lower)
        if match:
            return int(match.group(1))

        # Handle special text-based states without numbers
        # This mapping is based on the logical workflow progression
        rank_map = {
            'in stock': 1,
            'attesa perizia': 2,
            'attesa autoriz': 3,
            'attesa autorizzazione': 3,
            'iniziare carr': 4,
            'lavorazione carr': 5, # Generic rank for all "In Carr."
            'attesa ricambi': 11,
            'collaudo carr': 12,
            'iniziare mecc': 13,
            'lavorazione mecc': 14,
            'in meccanica': 14,
            'collaudo mecc': 15,
            'rettifica cerchi': 16,
            'altri lavori': 17,
            'in casa madre': 18,
            'lavaggio': 19,
            'controllo finale': 20,
            'photoshooting': 21,
            'pronta': 22,
            'pronta da riconsegnare': 23,
            'riconsegnata lavorata': 24,
            'consegnata': 24,
            'riconsegnata da stock': 25,
            'non autorizzata': 26,
            'gestione altri reparti': 27,
        }

        for key, rank in rank_map.items():
            if key in stato_lower:
                return rank
        
        return 0 # Default for unknown states

    def _update_record(self, cursor, excel_data, db_data):
        """Handles the logic for updating an existing record."""
        # Add a "no-regression" check based on stato rank
        excel_stato = excel_data.get('stato', '')
        db_stato = db_data.get('stato', '')

        excel_rank = self._get_stato_rank(excel_stato)
        db_rank = self._get_stato_rank(db_stato)

        if excel_rank < db_rank:
            print(f"ℹ️ Skipping update for targa {excel_data.get('targa')}: Excel status ('{excel_stato}', rank {excel_rank}) is older than DB status ('{db_stato}', rank {db_rank}).")
            return True # Not an error, just skipping a regression

        update_payload = {}
        
        # Define fields that should always be overwritten if a value is provided in the Excel file
        fields_to_overwrite = [
            'stato', 'ditta', 'entrata', 'data_incarico', 'inizio_mecc', 'fine_mecc',
            'inizio_carr', 'fine_carr', 'prev_uscita', 'data_consegnata', 
            'data_autorizzazione', 'data_pronta', 'data_riconsegnata_da_stock', 
            'data_fine_lavori', 'data_non_autorizzata', 'data_gestione_altri_reparti',
            'data_attesa_perizia', 'data_attesa_autorizzazione', 'data_iniziare_carr',
            'data_iniziare_mecc', 'data_casa_madre', 'data_altri_lavori',
            'data_pronta_da_riconsegnare', 'data_in_stock_luvardo', 'data_collaudo_carr',
            'data_collaudo_mecc', 'data_lavaggio', 'data_controllo_finale', 'data_photoshooting'
        ]

        # 1. Process fields that should always be overwritten
        for field in fields_to_overwrite:
            if field in excel_data and excel_data[field] is not None:
                update_payload[field] = excel_data[field]
        
        # 2. Other fields: fill only if currently empty in the database
        for field, value in excel_data.items():
            if field not in fields_to_overwrite and value is not None:
                if field in db_data and (db_data[field] is None or str(db_data[field]).strip() == ''):
                    update_payload[field] = value

        if not update_payload:
            return True # Nothing to update, but not an error

        record_id = db_data.get('id')
        if not record_id:
            print(f"Error updating targa {excel_data.get('targa')}: Could not find ID in database data.")
            return False

        set_clause = ', '.join([f'"{key}" = %s' for key in update_payload.keys()])
        sql = f'UPDATE dati SET {set_clause} WHERE id = %s'
        values = list(update_payload.values()) + [record_id]
        
        try:
            cursor.execute(sql, values)
            self.conn.commit()
            return True
        except Exception as e:
            self.conn.rollback()
            print(f"Error updating targa {excel_data['targa']} (ID: {record_id}): {e}")
            return False

    def _insert_record(self, cursor, excel_data, force_new=False):
        """Handles the logic for inserting a new record."""
        # data_incarico should already be set in _process_row_data method

        # Prepare data for insertion (only non-null values)
        insert_data = {k: v for k, v in excel_data.items() if v is not None and k != 'id'}
        
        if not insert_data.get('targa'):
            return False # Cannot insert without a targa

        # If force_new is True, we modify the data to avoid constraint violations
        # This is used when user chooses "add as new" for a duplicate
        if force_new:
            # Add a timestamp suffix to the notes field to make it unique
            import datetime
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            current_notes = insert_data.get('note', '')
            if current_notes:
                insert_data['note'] = f"{current_notes} [Duplicato importato {timestamp}]"
            else:
                insert_data['note'] = f"[Duplicato importato {timestamp}]"

        columns = ', '.join([f'"{col}"' for col in insert_data.keys()])
        placeholders = ', '.join(['%s'] * len(insert_data))
        sql = f"INSERT INTO dati ({columns}) VALUES ({placeholders})"

        try:
            cursor.execute(sql, list(insert_data.values()))
            self.conn.commit()
            return True
        except Exception as e:
            self.conn.rollback()
            print(f"Error inserting targa {excel_data['targa']}: {e}")
            return False
    
    def _read_excel_with_header_detection(self, file_path, progress_dialog):
        """Read Excel file with automatic header detection."""
        try:
            progress_dialog.add_log("🔍 Analizzando struttura del file Excel...")
            
            # First, read a few rows to understand the structure
            preview_df = pd.read_excel(file_path, engine='openpyxl', nrows=10, header=None)
            
            # Look for the row that contains the actual headers
            header_row = 0
            for i in range(min(5, len(preview_df))):
                row_values = preview_df.iloc[i].values
                # Check if this row contains header-like values (not all numeric, not all empty)
                non_null_values = [str(v).strip() for v in row_values if pd.notna(v) and str(v).strip()]
                
                if len(non_null_values) > 3:  # At least 4 columns with data
                    # Check if values look like headers (contain letters)
                    if any(any(c.isalpha() for c in str(v)) for v in non_null_values):
                        header_row = i
                        progress_dialog.add_log(f"🎯 Header rilevato alla riga {header_row + 1}")
                        break
            
            # Read the file again with the detected header row
            df = pd.read_excel(file_path, engine='openpyxl', header=header_row)
            
            # Clean up column names - remove extra spaces and newlines
            df.columns = [str(col).strip().replace('\n', ' ').replace('\r', ' ') for col in df.columns]
            
            # Remove completely empty rows
            df = df.dropna(how='all')
            
            progress_dialog.add_log(f"✅ File caricato con header alla riga {header_row + 1}")
            progress_dialog.add_log(f"📋 Colonne rilevate: {len(df.columns)}")
            
            return df
            
        except Exception as e:
            progress_dialog.add_log(f"❌ Errore nella lettura Excel: {str(e)}")
            # Fallback to standard reading
            try:
                return pd.read_excel(file_path, engine='openpyxl')
            except Exception as e2:
                progress_dialog.add_log(f"❌ Errore anche nel fallback: {str(e2)}")
                return None 