from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QFormLayout,
    QLineEdit, QPushButton, QComboBox, QListWidget, QTableWidget, QTableWidgetItem,
    QSizePolicy, QLabel, QTextEdit, QSpinBox, QHeaderView, QMessageBox, QSpacerItem, QGridLayout,
    QCheckBox, QDateEdit
)
from PyQt5.QtCore import Qt, QSize, QDate
from PyQt5.QtGui import QFont, QColor
from datetime import datetime
import psycopg2
import psycopg2.extras

class GodMode:
    def __init__(self, parent):
        """
        Initialize the GodMode tab that provides full admin access to all vehicle data
        
        Args:
            parent: The parent InserimentoDati instance
        """
        self.parent = parent
        self.conn = parent.conn
        self.logged_in_user = parent.logged_in_user
        self.current_record_id = None
        self.date_fields = []
        
        self.setup_ui()
        self.connect_events()
    
    def setup_ui(self):
        """Set up the God Mode user interface"""
        self.godmode_tab = QWidget()
        self.godmode_layout = QVBoxLayout()
        
        # Apply consistent GroupBox styling
        groupbox_style = """
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """
        
        # Apply consistent input styling
        input_style = """
            QLineEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 4px;
                background-color: white;
            }
            QLineEdit:focus {
                border: 1px solid #4a90e2;
            }
            QComboBox {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 4px;
                background-color: white;
            }
            QComboBox:focus {
                border: 1px solid #4a90e2;
            }
            QComboBox::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 15px;
                border-left: 1px solid #cccccc;
            }
            QTextEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 4px;
                background-color: white;
            }
            QTextEdit:focus {
                border: 1px solid #4a90e2;
            }
            QSpinBox {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 4px;
                background-color: white;
            }
            QSpinBox:focus {
                border: 1px solid #4a90e2;
            }
        """
        
        # Search section
        search_group = QGroupBox("Ricerca Avanzata")
        search_group.setStyleSheet(groupbox_style)
        search_layout = QHBoxLayout()
        
        self.search_targa_god = QLineEdit()
        self.search_targa_god.setPlaceholderText("Inserisci targa...")
        self.search_targa_god.setStyleSheet(input_style)
        
        self.button_search_god = QPushButton("Cerca")
        self.button_search_god.setStyleSheet("""
            QPushButton {
                background-color: #4a90e2;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3a80d2;
            }
        """)
        
        search_layout.addWidget(QLabel("Targa:"))
        search_layout.addWidget(self.search_targa_god)
        search_layout.addWidget(self.button_search_god)
        search_layout.addStretch()
        
        search_group.setLayout(search_layout)
        self.godmode_layout.addWidget(search_group)
        
        # Main content with split layout
        content_layout = QHBoxLayout()
        
        # Left side - Vehicle Details
        details_group = QGroupBox("Dettagli Veicolo")
        details_group.setStyleSheet(groupbox_style)
        self.details_layout = QFormLayout()
        
        # Basic vehicle information
        self.god_targa = QLineEdit()
        self.god_targa.setStyleSheet(input_style)
        self.god_flotta = QLineEdit()
        self.god_flotta.setStyleSheet(input_style)
        self.god_modello = QLineEdit()
        self.god_modello.setStyleSheet(input_style)
        self.god_telaio = QLineEdit()
        self.god_telaio.setStyleSheet(input_style)
        self.god_km = QLineEdit()
        self.god_km.setStyleSheet(input_style)
        self.god_n_chiave = QLineEdit()
        self.god_n_chiave.setStyleSheet(input_style)
        self.god_ditta = QComboBox()
        self.god_ditta.addItems(['', 'PIBO', 'HPS', 'ENTERPRISE', 'B2C', 'B2B', 'RED'])
        self.god_ditta.setEditable(True)
        self.god_ditta.setStyleSheet(input_style)
        
        self.god_stato = QComboBox()
        self.god_stato.setStyleSheet(input_style)
        self.god_stato.addItems([
            '01 In Stock Luxardo', '02 Attesa Perizia', '03 Attesa Autoriz.',
            '04 Iniziare Carr.', 'Lavorazione Carr.', '11 Attesa Ricambi', '12 Collaudo Carr.',
            '13 Iniziare Mecc.', '14 In Meccanica', '15 Collaudo Mecc.',
            '16 Rettifica cerchi', '17 Altri lavori', '18 In Casa Madre',
            '19 Lavaggio', '20 Controllo Finale', '21 Photoshooting',
            '22 Pronta oggi', '23 Pronta da riconsegnare', '24 Riconsegnata lavorata',
            '25 Riconsegnata da Stock', '26 Non Autorizzata', '27 Gestione Altri Reparti',
            'Consegnata'
        ])
        
        self.details_layout.addRow("Targa:", self.god_targa)
        self.details_layout.addRow("Flotta:", self.god_flotta)
        self.details_layout.addRow("Modello:", self.god_modello)
        self.details_layout.addRow("Telaio:", self.god_telaio)
        self.details_layout.addRow("KM:", self.god_km)
        self.details_layout.addRow("N. Chiave:", self.god_n_chiave)
        self.details_layout.addRow("Ditta:", self.god_ditta)
        self.details_layout.addRow("Stato:", self.god_stato)
        
        details_group.setLayout(self.details_layout)
        
        # Right side - All Dates Grid
        dates_group = QGroupBox("Tutte le Date")
        dates_group.setStyleSheet(groupbox_style)
        dates_layout = QGridLayout()
        
        # Define all date fields with their display names
        date_field_map = {
            'entrata': 'Data Entrata',
            'data_incarico': 'Data Incarico',
            'data_autorizzazione': 'Data Autorizzazione',
            'inizio_mecc': 'Inizio Meccanica',
            'fine_mecc': 'Fine Meccanica',
            'inizio_carr': 'Inizio Carrozzeria',
            'fine_carr': 'Fine Carrozzeria',
            'attesa_ricambi_first': 'Prima Attesa Ricambi',
            'attesa_ricambi_recent': 'Ultima Attesa Ricambi',
            'ricambi_ricevuti': 'Ricambi Ricevuti',
            'prev_uscita': 'Previsto Fine Lavori',
            'data_non_autorizzata': 'Data Non Autorizzata',
            'data_gestione_altri_reparti': 'Data Gestione Altri Reparti',
            'data_attesa_perizia': 'Data Attesa Perizia',
            'data_attesa_autorizzazione': 'Data Attesa Autorizzazione',
            'data_iniziare_carr': 'Data Iniziare Carrozzeria',
            'data_iniziare_mecc': 'Data Iniziare Meccanica',
            'data_casa_madre': 'Data Casa Madre',
            'data_altri_lavori': 'Data Altri Lavori',
            'data_pronta': 'Data Pronta',
            'data_pronta_da_riconsegnare': 'Data Pronta da Riconsegnare',
            'data_consegnata': 'Data Consegnata',
            'data_riconsegnata_da_stock': 'Data Riconsegnata da Stock',
            'data_lavaggio': 'Data Lavaggio',
            'data_controllo_finale': 'Data Controllo Finale',
            'data_photoshooting': 'Data Photoshooting',
            'data_collaudo_carr': 'Data Collaudo Carrozzeria',
            'data_collaudo_mecc': 'Data Collaudo Meccanica',
            'data_lavorazione_cerchi': 'Data Lavorazione Cerchi',
            'data_in_stock_luxardo': 'Data In Stock Luxardo'
        }
        
        # Create and arrange date fields in a grid (3 columns)
        row, col = 0, 0
        for field_name, display_name in date_field_map.items():
            date_edit = QLineEdit()
            date_edit.setPlaceholderText("dd/mm/yyyy")
            date_edit.setObjectName(f"god_{field_name}")
            date_edit.setStyleSheet(input_style)
            
            # Store reference to date fields for later access
            self.date_fields.append((field_name, date_edit))
            
            # Add to grid layout
            dates_layout.addWidget(QLabel(display_name), row, col * 2)
            dates_layout.addWidget(date_edit, row, col * 2 + 1)
            
            # Update grid position
            col += 1
            if col >= 3:  # 3 columns of date fields
                col = 0
                row += 1
        
        dates_group.setLayout(dates_layout)
        
        # Additional fields
        additional_group = QGroupBox("Campi Aggiuntivi")
        additional_group.setStyleSheet(groupbox_style)
        additional_layout = QFormLayout()
        
        self.god_pezzi_carr = QSpinBox()
        self.god_pezzi_carr.setRange(0, 100)
        self.god_pezzi_carr.setStyleSheet(input_style)
        
        self.god_venduta = QComboBox()
        self.god_venduta.addItems(['', 'Sì', 'No'])
        self.god_venduta.setStyleSheet(input_style)
        
        self.god_provenienza = QLineEdit()
        self.god_provenienza.setStyleSheet(input_style)
        self.god_note = QTextEdit()
        self.god_note.setFixedHeight(80)
        self.god_note.setStyleSheet(input_style)
        
        self.god_incarico_filiale = QTextEdit()
        self.god_incarico_filiale.setFixedHeight(80)
        self.god_incarico_filiale.setStyleSheet(input_style)
        
        additional_layout.addRow("Pezzi Carrozzeria:", self.god_pezzi_carr)
        additional_layout.addRow("Venduta:", self.god_venduta)
        additional_layout.addRow("Provenienza:", self.god_provenienza)
        additional_layout.addRow("Note:", self.god_note)
        additional_layout.addRow("Incarico Filiale:", self.god_incarico_filiale)
        
        additional_group.setLayout(additional_layout)
        
        # Action buttons
        actions_layout = QHBoxLayout()
        
        self.button_update_god = QPushButton("Aggiorna Record")
        self.button_update_god.setStyleSheet("""
            QPushButton {
                background-color: #4a90e2;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3a80d2;
            }
        """)
        
        self.button_delete_god = QPushButton("Elimina Record")
        self.button_delete_god.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        
        actions_layout.addStretch()
        actions_layout.addWidget(self.button_update_god)
        actions_layout.addWidget(self.button_delete_god)
        
        # Add warning label
        warning_label = QLabel("MODALITÀ AMMINISTRATORE: Tutte le modifiche vengono salvate direttamente nel database!")
        warning_label.setStyleSheet("color: red; font-weight: bold;")
        warning_label.setAlignment(Qt.AlignCenter)
        
        # Left column contains vehicle details and additional fields
        left_layout = QVBoxLayout()
        left_layout.addWidget(details_group)
        left_layout.addWidget(additional_group)
        left_layout.addStretch()
        
        # Right column contains all date fields
        right_layout = QVBoxLayout()
        right_layout.addWidget(dates_group)
        right_layout.addStretch()
        
        # Add left and right panels to content layout
        content_layout.addLayout(left_layout, 1)
        content_layout.addLayout(right_layout, 2)
        
        # Add all components to main layout
        self.godmode_layout.addLayout(content_layout)
        self.godmode_layout.addLayout(actions_layout)
        self.godmode_layout.addWidget(warning_label)
        
        self.godmode_tab.setLayout(self.godmode_layout)
    
    def connect_events(self):
        """Connect UI events to functions"""
        self.button_search_god.clicked.connect(self.search_vehicle)
        self.search_targa_god.returnPressed.connect(self.search_vehicle)
        self.button_update_god.clicked.connect(self.update_record)
        self.button_delete_god.clicked.connect(self.delete_record)
    
    def search_vehicle(self):
        """Search for a vehicle record by license plate (targa)"""
        targa = self.search_targa_god.text().strip().upper()
        if not targa:
            QMessageBox.warning(self.parent, "Campo Richiesto", "Inserire una targa per la ricerca.")
            return
        
        try:
            
            with self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                # Get all columns from the dati table
                search_sql = """
                    SELECT * FROM dati
                    WHERE targa ILIKE %s
                    ORDER BY id DESC
                """
                
                cursor.execute(search_sql, (targa,))
                rows = cursor.fetchall()
                
                
                if not rows:
                    QMessageBox.warning(self.parent, "Record Non Trovato", 
                                     f"Nessun record trovato per la targa {targa}")
                    return
                
                if len(rows) > 1:
                    # If multiple records found, show selection dialog
                    record_info = []
                    for row in rows:
                        record_id = row['id']
                        targa = row['targa']
                        entrata = row['entrata']
                        stato = row['stato']
                        record_info.append((record_id, targa, entrata, stato))
                    
                    # Show dialog and get selected record ID
                    selected_id = self.parent.helper.show_record_selection_dialog(record_info)
                    
                    # If user selected a record, load it
                    if selected_id:
                        self.load_record_data(selected_id)
                else:
                    # Only one record found, load it
                    self.load_record_data(rows[0]['id'])
                
        except Exception as e:
            print(f"Error in search_vehicle: {str(e)}")
            QMessageBox.critical(self.parent, "Errore", f"Errore durante la ricerca: {str(e)}")
            self.conn.rollback()
    
    def load_record_data(self, record_id):
        """
        Load all data for a specific record ID into the God Mode interface
        
        Args:
            record_id: The database ID of the record to load
        """
        try:
            with self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                cursor.execute("""
                    SELECT * FROM dati
                    WHERE id = %s
                """, (record_id,))
                
                row = cursor.fetchone()
                
                if not row:
                    QMessageBox.warning(self.parent, "Record Non Trovato", "Record non trovato.")
                    return
                
                # Store current record ID
                self.current_record_id = record_id
                
                # Clear all fields first
                self.clear_all_fields()
                
                # Populate basic fields
                self.god_targa.setText(row['targa'] or "")
                self.god_flotta.setText(row['flotta'] or "")
                self.god_modello.setText(row['modello'] or "")
                self.god_telaio.setText(row['telaio'] or "")
                self.god_km.setText(row['km'] or "")
                self.god_n_chiave.setText(row['n_chiave'] or "")
                
                # Set ditta
                ditta_value = row['ditta'] or ""
                if ditta_value:
                    index = self.god_ditta.findText(ditta_value)
                    if index >= 0:
                        self.god_ditta.setCurrentIndex(index)
                    else:
                        self.god_ditta.setEditText(ditta_value)
                else:
                    self.god_ditta.setCurrentIndex(0)
                
                # Set stato
                stato_value = row['stato'] or ""
                if stato_value:
                    index = self.god_stato.findText(stato_value)
                    if index >= 0:
                        self.god_stato.setCurrentIndex(index)
                    else:
                        # Try to find by mapped status
                        status_mappings = {
                            'Attesa Autorizzazione': '03 Attesa Autoriz.',
                            'attesa autorizzazione': '03 Attesa Autoriz.',
                            'Consegnata': '24 Riconsegnata lavorata'
                        }
                        mapped_status = status_mappings.get(stato_value, stato_value)
                        index = self.god_stato.findText(mapped_status)
                        if index >= 0:
                            self.god_stato.setCurrentIndex(index)
                        else:
                            # Add the status if not found
                            self.god_stato.addItem(stato_value)
                            self.god_stato.setCurrentText(stato_value)
                
                # Set all date fields
                for field_name, date_edit in self.date_fields:
                    value = row[field_name]
                    if value:
                        date_edit.setText(value)
                
                # Set additional fields
                self.god_pezzi_carr.setValue(row['pezzi_carr'] or 0)
                
                venduta_value = row['venduta'] or ""
                if venduta_value:
                    index = self.god_venduta.findText(venduta_value)
                    if index >= 0:
                        self.god_venduta.setCurrentIndex(index)
                    else:
                        self.god_venduta.setCurrentIndex(0)
                
                self.god_provenienza.setText(row['provenienza'] or "")
                self.god_note.setText(row['note'] or "")
                self.god_incarico_filiale.setText(row['incarico_filiale'] or "")
                
                QMessageBox.information(self.parent, "Record Caricato", 
                                 f"Record ID: {record_id} caricato con successo.")
                
        except Exception as e:
            print(f"Error in load_record_data: {str(e)}")
            QMessageBox.critical(self.parent, "Errore", f"Errore durante il caricamento del record: {str(e)}")
            self.conn.rollback()
    
    def clear_all_fields(self):
        """Clear all input fields"""
        self.god_targa.clear()
        self.god_flotta.clear()
        self.god_modello.clear()
        self.god_telaio.clear()
        self.god_km.clear()
        self.god_n_chiave.clear()
        self.god_ditta.setCurrentIndex(0)
        self.god_stato.setCurrentIndex(0)
        
        # Clear all date fields
        for _, date_edit in self.date_fields:
            date_edit.clear()
        
        self.god_pezzi_carr.setValue(0)
        self.god_venduta.setCurrentIndex(0)
        self.god_provenienza.clear()
        self.god_note.clear()
        self.god_incarico_filiale.clear()
    
    def update_record(self):
        """Update the record with all field values"""
        if not self.current_record_id:
            QMessageBox.warning(self.parent, "Nessun Record", "Nessun record selezionato.")
            return
        
        # Confirm update
        reply = QMessageBox.question(
            self.parent, 
            'Conferma Aggiornamento', 
            'Sei sicuro di voler aggiornare questo record? Tutte le modifiche verranno salvate.',
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        try:
            # Collect all field values
            fields_to_update = {
                'targa': self.god_targa.text().strip().upper(),
                'flotta': self.god_flotta.text().strip(),
                'modello': self.god_modello.text().strip(),
                'telaio': self.god_telaio.text().strip(),
                'km': self.god_km.text().strip(),
                'n_chiave': self.god_n_chiave.text().strip(),
                'ditta': self.god_ditta.currentText().strip() if self.god_ditta.currentIndex() > 0 else self.god_ditta.currentText(),
                'stato': self.god_stato.currentText().strip(),
                'pezzi_carr': self.god_pezzi_carr.value(),
                'venduta': self.god_venduta.currentText(),
                'provenienza': self.god_provenienza.text().strip(),
                'note': self.god_note.toPlainText().strip(),
                'incarico_filiale': self.god_incarico_filiale.toPlainText().strip(),
            }
            
            # Add all date fields
            for field_name, date_edit in self.date_fields:
                value = date_edit.text().strip()
                if value:
                    # Validate date format
                    try:
                        datetime.strptime(value, '%d/%m/%Y')
                        fields_to_update[field_name] = value
                    except ValueError:
                        QMessageBox.warning(self.parent, "Formato Data Errato", 
                                         f"Il campo '{field_name}' deve essere nel formato dd/mm/yyyy.")
                        return
                else:
                    fields_to_update[field_name] = None
            
            # Create SQL query for updating the record
            columns = ', '.join([f"{col} = %s" for col in fields_to_update.keys()])
            values = list(fields_to_update.values())
            values.append(self.current_record_id)  # Add record ID for WHERE clause
            
            with self.conn.cursor() as cursor:
                query = f"UPDATE dati SET {columns} WHERE id = %s"
                cursor.execute(query, values)
                self.conn.commit()
            
            QMessageBox.information(self.parent, "Record Aggiornato", 
                                 f"Record ID: {self.current_record_id} aggiornato con successo.")
            
        except Exception as e:
            print(f"Error in update_record: {str(e)}")
            QMessageBox.critical(self.parent, "Errore", f"Errore durante l'aggiornamento del record: {str(e)}")
            self.conn.rollback()
    
    def delete_record(self):
        """Delete the current record from the database"""
        if not self.current_record_id:
            QMessageBox.warning(self.parent, "Nessun Record", "Nessun record selezionato.")
            return
        
        # Confirm deletion with strong warning
        reply = QMessageBox.warning(
            self.parent, 
            'CONFERMA ELIMINAZIONE', 
            f'ATTENZIONE: Stai per eliminare PERMANENTEMENTE il record ID {self.current_record_id}.\n\n'
            'Questa operazione NON può essere annullata e comporterà la perdita di TUTTI i dati associati, '
            'incluse le foto e la cronologia delle chat.\n\n'
            'Sei ASSOLUTAMENTE sicuro di voler procedere?',
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply != QMessageBox.Yes:
            return
        
        # Double-check with another confirmation
        second_reply = QMessageBox.warning(
            self.parent, 
            'CONFERMA FINALE', 
            'Ultima possibilità: confermi l\'eliminazione definitiva?',
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if second_reply != QMessageBox.Yes:
            return
        
        try:
            with self.conn.cursor() as cursor:
                # Delete the record - cascading will delete related photos and chat
                cursor.execute("DELETE FROM dati WHERE id = %s", (self.current_record_id,))
                self.conn.commit()
            
            # Clear all fields
            self.clear_all_fields()
            self.current_record_id = None
            
            QMessageBox.information(self.parent, "Record Eliminato", "Record eliminato con successo.")
            
        except Exception as e:
            print(f"Error in delete_record: {str(e)}")
            QMessageBox.critical(self.parent, "Errore", f"Errore durante l'eliminazione del record: {str(e)}")
            self.conn.rollback() 