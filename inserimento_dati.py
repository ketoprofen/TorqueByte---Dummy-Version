from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QGroupBox, QFormLayout,
    QLineEdit, QPushButton, QComboBox, QListWidget, QTableWidget,
    QSizePolicy, QLabel, QTextEdit, QSpinBox, QHeaderView, QMessageBox, QSpacerItem, QGridLayout, QSplitter
)
from PyQt5.QtCore import Qt, QSize
from datetime import datetime

from return_pressed_date_edit import ReturnPressDateEdit
from helper_inserimento_dati import InserimentoDatiHelper
from aggiorna_dati_god import GodMode

class InserimentoDati(QWidget):
    def __init__(self, db_conn, logged_in_user, main_window=None):
        super().__init__()
        self.conn = db_conn
        self.logged_in_user = logged_in_user  # store the username
        self.current_user = logged_in_user  # Also store as current_user for helper access
        self.main_window = main_window  # store the main window reference
        
        # Set initial window size to 1200x600
        self.resize(1200, 600)
        
        # Initialize the UI components first
        self.init_ui()
        
        # Now create the helper after UI components exist
        self.helper = InserimentoDatiHelper(self)
        
        # Connect events that depend on helper
        self.date_incarico.returnPressed.connect(self.helper.add_record)
        self.button_add.clicked.connect(self.helper.add_record)
        self.photo_list_widget.itemClicked.connect(self.helper.show_photo_preview)
        self.upload_button.clicked.connect(self.helper.upload_photos)
        self.combo_stato_insert.currentTextChanged.connect(self.helper.handle_stato_changed_insert)
        self.combo_stato_modifica.currentTextChanged.connect(self.helper.handle_stato_changed)
        self.button_update.clicked.connect(self.helper.update_record)
        self.button_delete.clicked.connect(self.helper.delete_record)
        self.photo_list_widget_update.itemClicked.connect(self.helper.show_large_photo_preview)
        self.upload_button_update.clicked.connect(self.helper.upload_photos_update)
        self.download_button_update.clicked.connect(self.helper.download_photos_update)
        self.elimina_button_update.clicked.connect(self.helper.delete_photo)
        
        # Connect tab change event after helper is created
        self.sub_tab_widget.currentChanged.connect(self.handle_tab_change)
        
        # Connect search events
        self.button_search.clicked.connect(self.search_and_load_chat)
        self.search_targa.returnPressed.connect(self.search_and_load_chat)
        
        # Connect chat events
        self.chat_input.returnPressed.connect(self.send_chat_message)
        self.chat_send_btn.clicked.connect(self.send_chat_message)
        
        # Load recent records after all initialization is complete
        try:
            self.helper.load_recent_records()
        except Exception as e:
            print(f"Error loading recent records: {e}")
            # We'll continue anyway and let the user proceed with the app
        

    def init_ui(self):
        main_layout = QVBoxLayout()
        self.sub_tab_widget = QTabWidget()
        
        # Apply consistent stylesheet to match main tabs
        self.sub_tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #cccccc;
                border-radius: 4px;
                background-color: #f9f9f9;
                padding: 5px;
            }
            QTabBar::tab {
                background-color: #e0e0e0;
                border: 1px solid #ccc;
                border-bottom: none;
                padding: 4px 18px 4px 6px;
                margin-right: 1px;
                min-width: 80px;
                max-width: 120px;
                font-size: 11px;
            }
            QTabBar::tab:selected {
                background-color: #f0f0f0;
            }
            QTabBar::tab:hover:!selected {
                background-color: #e8e8e8;
            }
        """)

        # ----------------
        # TAB 1: Inserimento Dati
        # ----------------
        self.inserimento_dati_tab = QWidget()
        self.inserimento_dati_layout = QVBoxLayout()
        self.inserimento_dati_layout.setSpacing(10)
        self.inserimento_dati_layout.setContentsMargins(5, 5, 5, 5)

        self.insert_group = QGroupBox('Inserimento Dati')
        self.insert_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 6px;
                background-color: #f9f9f9;
            }
        """)
        self.insert_layout = QFormLayout()
        self.insert_layout.setSpacing(3)
        self.insert_layout.setContentsMargins(5, 5, 5, 5)

        field_width = 130
        
        # Apply common style to all line edits with smaller padding
        line_edit_style = """
            QLineEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 3px;
                background-color: white;
                min-height: 10px;
            }
            QLineEdit:focus {
                border: 1px solid #4a90e2;
            }
        """
        
        # Apply common style to all combo boxes with smaller padding
        combo_style = """
            QComboBox {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 3px;
                background-color: white;
                min-height: 10px;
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
        """

        self.text_flotta = QLineEdit()
        self.text_flotta.setFixedWidth(field_width)
        self.text_flotta.setStyleSheet(line_edit_style)

        self.text_targa = QLineEdit()
        self.text_targa.setFixedWidth(field_width)
        self.text_targa.setStyleSheet(line_edit_style)

        self.text_modello = QLineEdit()
        self.text_modello.setFixedWidth(field_width)
        self.text_modello.setStyleSheet(line_edit_style)

        self.text_ditta = QComboBox()
        self.text_ditta.setFixedWidth(field_width)
        self.text_ditta.setStyleSheet(combo_style)
        self.text_ditta.addItems(['', 'PIBO', 'HPS', 'ENTERPRISE', 'B2C', 'B2B', 'RED'])
        self.text_ditta.setEditable(True)
        
        self.date_entrata = QLineEdit()
        self.date_entrata.setFixedWidth(field_width)
        self.date_entrata.setPlaceholderText("dd/mm/yyyy")
        self.date_entrata.setStyleSheet(line_edit_style)

        self.date_incarico = QLineEdit()
        self.date_incarico.setFixedWidth(field_width)
        self.date_incarico.setPlaceholderText("dd/mm/yyyy")
        self.date_incarico.setStyleSheet(line_edit_style)

        self.combo_stato_insert = QComboBox()
        self.combo_stato_insert.addItems([
            '01 In Stock Luxardo', '02 Attesa Perizia', '03 Attesa Autoriz.',
            '04 Iniziare Carr.', 'Lavorazione Carr.', '11 Attesa Ricambi', '12 Collaudo Carr.',
            '13 Iniziare Mecc.', '14 In Meccanica', '15 Collaudo Mecc.',
            '16 Rettifica cerchi', '17 Altri lavori', '18 In Casa Madre',
            '19 Lavaggio', '20 Controllo Finale', '21 Photoshooting',
            '22 Pronta oggi', '23 Pronta da riconsegnare', '24 Riconsegnata lavorata',
            '25 Riconsegnata da Stock', '26 Non Autorizzata', '27 Gestione Altri Reparti'
        ])
        self.combo_stato_insert.setFixedWidth(field_width)
        self.combo_stato_insert.setStyleSheet(combo_style)
        
        # New fields
        self.text_telaio = QLineEdit()
        self.text_telaio.setFixedWidth(field_width)
        self.text_telaio.setStyleSheet(line_edit_style)
        
        self.text_km = QLineEdit()
        self.text_km.setFixedWidth(field_width)
        self.text_km.setStyleSheet(line_edit_style)
        
        self.text_n_chiave = QLineEdit()
        self.text_n_chiave.setFixedWidth(field_width)
        self.text_n_chiave.setStyleSheet(line_edit_style)
        
        self.text_provenienza = QLineEdit()
        self.text_provenienza.setFixedWidth(field_width)
        self.text_provenienza.setStyleSheet(line_edit_style)
        
        self.text_incarico_filiale = QTextEdit()
        self.text_incarico_filiale.setFixedSize(250, 100)  # Same size as notes
        self.text_incarico_filiale.setStyleSheet("""
            QTextEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 3px;  /* Reduced from 5px */
                background-color: white;
                font-size: 9pt;  /* Reduced font size */
            }
            QTextEdit:focus {
                border: 1px solid #4a90e2;
            }
        """)
        
        self.combo_venduta = QComboBox()
        self.combo_venduta.addItems(['', 'Sì', 'No'])
        self.combo_venduta.setFixedWidth(field_width)
        self.combo_venduta.setStyleSheet(combo_style)

        # Add fields to form layout with better labels - using smaller font
        self.insert_layout.addRow('<span style="font-size:9pt;"><b>Flotta:</b></span>', self.text_flotta)
        self.insert_layout.addRow('<span style="font-size:9pt;"><b>Targa:</b></span>', self.text_targa)
        self.insert_layout.addRow('<span style="font-size:9pt;"><b>Modello:</b></span>', self.text_modello)
        self.insert_layout.addRow('<span style="font-size:9pt;"><b>Entrata:</b></span>', self.date_entrata)
        self.insert_layout.addRow('<span style="font-size:9pt;"><b>Data Incarico:</b></span>', self.date_incarico)
        self.insert_layout.addRow('<span style="font-size:9pt;"><b>Stato:</b></span>', self.combo_stato_insert)
        self.insert_layout.addRow('<span style="font-size:9pt;"><b>Telaio:</b></span>', self.text_telaio)
        self.insert_layout.addRow('<span style="font-size:9pt;"><b>Km:</b></span>', self.text_km)
        self.insert_layout.addRow('<span style="font-size:9pt;"><b>N. Chiave:</b></span>', self.text_n_chiave)
        self.insert_layout.addRow('<span style="font-size:9pt;"><b>Provenienza:</b></span>', self.text_provenienza)
        self.insert_layout.addRow('<span style="font-size:9pt;"><b>Incarico Filiale:</b></span>', self.text_incarico_filiale)
        self.insert_layout.addRow('<span style="font-size:9pt;"><b>Venduta:</b></span>', self.combo_venduta)

        self.button_add = QPushButton('Aggiungi Record')
        self.button_add.setFixedWidth(120)  # Reduced from 150
        self.button_add.setFixedHeight(24)  # Added height constraint
        self.button_add.setStyleSheet("""
            QPushButton {
                background-color: #4a90e2;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 4px;  /* Reduced from 8px */
                font-weight: bold;
                font-size: 9pt;  /* Reduced font size */
            }
            QPushButton:hover {
                background-color: #3a80d2;
            }
            QPushButton:pressed {
                background-color: #2a70c2;
            }
        """)
        
        # Add some spacing before the button - reduced
        self.insert_layout.addItem(QSpacerItem(10, 10, QSizePolicy.Minimum, QSizePolicy.Fixed))
        self.insert_layout.addRow('', self.button_add)

        self.insert_group.setLayout(self.insert_layout)

        self.photo_group = QGroupBox("Anteprima Foto")
        self.photo_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 10px;
                font-size: 9pt;  /* Reduced font size */
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                background-color: #f9f9f9;
            }
        """)
        self.photo_layout = QVBoxLayout()
        self.photo_layout.setContentsMargins(6, 6, 6, 6)  # Reduced margins

        self.photo_preview = QLabel("Anteprima")
        # Remove fixed size to allow expansion
        self.photo_preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.photo_preview.setMinimumSize(800, 600)  # Set minimum size instead of fixed size
        self.photo_preview.setStyleSheet("""
            QLabel {
                border: 1px solid #cccccc;
                border-radius: 4px;
                background-color: #f8f8f8;
                padding: 2px;
                font-size: 9pt;
            }
        """)
        self.photo_preview.setAlignment(Qt.AlignCenter)
        # Use Qt.KeepAspectRatio to maintain image proportions
        self.photo_preview.setScaledContents(False)

        self.photo_layout.addWidget(self.photo_preview)
        self.photo_group.setLayout(self.photo_layout)

        self.upload_group = QGroupBox("Foto Caricate")
        self.upload_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 8px;
                font-size: 8pt;
                max-height: 100px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 3px;
                background-color: #f9f9f9;
            }
        """)
        self.upload_layout = QVBoxLayout()
        self.upload_layout.setContentsMargins(4, 4, 4, 4)  # Further reduced margins
        self.upload_layout.setSpacing(1)  # Minimal spacing

        self.photo_list_widget = QListWidget()
        self.photo_list_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        self.photo_list_widget.setIconSize(QSize(30, 30))  # Further reduced from 40x40
        self.photo_list_widget.setMaximumHeight(40)  # Further reduced from 60
        self.photo_list_widget.setResizeMode(QListWidget.Adjust)
        self.photo_list_widget.setViewMode(QListWidget.IconMode)
        self.photo_list_widget.setMovement(QListWidget.Static)
        self.photo_list_widget.setFlow(QListWidget.LeftToRight)
        self.photo_list_widget.setWrapping(True)
        self.photo_list_widget.setSpacing(1)  # Minimal spacing
        self.photo_list_widget.setStyleSheet("""
            QListWidget {
                background-color: #f8f8f8;
                border: 1px solid #cccccc;
                border-radius: 3px;
                padding: 1px;  /* Reduced padding */
                font-size: 7pt;  /* Reduced font size */
                max-height: 40px;
            }
            QListWidget::item {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 3px;
                margin: 0px;
                padding: 0px;
            }
            QListWidget::item:selected {
                background-color: #e6f2ff;
                border: 1px solid #99ccff;
            }
        """)

        self.upload_button = QPushButton("Carica Foto")
        self.upload_button.setFixedWidth(90)  # Made smaller from 100
        self.upload_button.setFixedHeight(20)  # Made smaller from 24
        self.upload_button.setStyleSheet("""
            QPushButton {
                background-color: #4a90e2;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 2px;
                font-weight: bold;
                font-size: 8pt;
            }
            QPushButton:hover {
                background-color: #3a80d2;
            }
            QPushButton:pressed {
                background-color: #2a70c2;
            }
        """)

        # Create a horizontal layout for buttons
        upload_button_layout = QHBoxLayout()
        upload_button_layout.addWidget(self.upload_button)
        upload_button_layout.addStretch(1)  # Add stretch to align button to the left

        self.upload_layout.addWidget(self.photo_list_widget)
        self.upload_layout.addLayout(upload_button_layout)  # Add the button layout
        self.upload_group.setLayout(self.upload_layout)

        # Use a splitter for a resizable, consistent layout between form and photos
        inserimento_splitter = QSplitter(Qt.Horizontal)
        inserimento_splitter.setChildrenCollapsible(False)
        inserimento_splitter.setHandleWidth(8)

        # Left container (form)
        left_form_container = QWidget()
        left_form_layout = QVBoxLayout()
        left_form_layout.setContentsMargins(0, 0, 0, 0)
        left_form_layout.setSpacing(6)
        left_form_layout.addWidget(self.insert_group)
        left_form_layout.addStretch(1)
        left_form_container.setLayout(left_form_layout)

        # Right container (photo preview + uploaded list stacked)
        right_photo_container = QWidget()
        right_photo_layout = QVBoxLayout()
        right_photo_layout.setContentsMargins(0, 0, 0, 0)
        right_photo_layout.setSpacing(6)
        right_photo_layout.addWidget(self.photo_group, 1)
        right_photo_layout.addWidget(self.upload_group)
        right_photo_container.setLayout(right_photo_layout)

        inserimento_splitter.addWidget(left_form_container)
        inserimento_splitter.addWidget(right_photo_container)
        inserimento_splitter.setSizes([450, 900])

        self.inserimento_dati_layout.addWidget(inserimento_splitter)

        self.recent_records_group = QGroupBox("Ultimi 20 Inserimenti")
        self.recent_records_layout = QVBoxLayout()

        self.recent_records_table = QTableWidget(20, 13)
        self.recent_records_table.setHorizontalHeaderLabels([
            "Flotta", "Targa", "Modello", "Entrata",
            "Data Incarico", "Stato", "Prev. Uscita", "Downtime",
            "Telaio", "Km", "Provenienza", "Incarico Filiale", "Venduta"
        ])
        self.recent_records_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.recent_records_table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.recent_records_table.setEditTriggers(QTableWidget.NoEditTriggers)

        self.recent_records_layout.addWidget(self.recent_records_table)
        self.recent_records_group.setLayout(self.recent_records_layout)
        self.inserimento_dati_layout.addWidget(self.recent_records_group)

        self.inserimento_dati_tab.setLayout(self.inserimento_dati_layout)

        # ----------------
        # TAB 2: Aggiorna Dati
        # ----------------
        self.aggiorna_dati_tab = QWidget()
        self.aggiorna_dati_layout = QHBoxLayout()
        self.aggiorna_dati_layout.setSpacing(10)  # Reduced from 15
        self.aggiorna_dati_layout.setContentsMargins(10, 10, 10, 10)

        left_side_layout = QVBoxLayout()
        left_side_layout.setSpacing(10)  # Reduced from 15
        self.update_fields_layout = QFormLayout()
        self.update_fields_layout.setSpacing(6)  # Reduced from 10
        self.update_fields_layout.setContentsMargins(10, 10, 10, 10)  # Reduced from 15, 15, 15, 15
        self.update_fields_layout.setFieldGrowthPolicy(QFormLayout.FieldsStayAtSizeHint)  # Prevent fields from growing
        self.update_fields_layout.setLabelAlignment(Qt.AlignLeft | Qt.AlignVCenter)  # Align labels to the left

        self.search_targa = QLineEdit()
        self.search_targa.setFixedWidth(field_width)
        self.search_targa.setStyleSheet(line_edit_style)
        self.button_search = QPushButton('Cerca')
        self.button_search.setFixedWidth(60)  # Reduced from 80
        self.button_search.setFixedHeight(24)  # Added height constraint
        self.button_search.setStyleSheet("""
            QPushButton {
                background-color: #4a90e2;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 3px;  /* Reduced from 6px */
                font-weight: bold;
                font-size: 9pt;  /* Reduced font size */
            }
            QPushButton:hover {
                background-color: #3a80d2;
            }
            QPushButton:pressed {
                background-color: #2a70c2;
            }
        """)

        targa_and_button_layout = QHBoxLayout()
        targa_and_button_layout.addWidget(self.search_targa)
        targa_and_button_layout.addWidget(self.button_search)

        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Targa:</b></span>', targa_and_button_layout)

        self.edit_flotta = QLineEdit()
        self.edit_flotta.setFixedWidth(field_width)
        self.edit_flotta.setReadOnly(True)
        self.edit_flotta.setStyleSheet(line_edit_style + "QLineEdit:read-only { background-color: #f0f0f0; }")

        self.date_attesa_ricambi_first = QLineEdit()
        self.date_attesa_ricambi_first.setFixedWidth(field_width)
        self.date_attesa_ricambi_first.setPlaceholderText("dd/mm/yyyy")
        self.date_attesa_ricambi_first.setStyleSheet(line_edit_style)

        self.date_attesa_ricambi_recent = QLineEdit()
        self.date_attesa_ricambi_recent.setFixedWidth(field_width)
        self.date_attesa_ricambi_recent.setPlaceholderText("dd/mm/yyyy")
        self.date_attesa_ricambi_recent.setStyleSheet(line_edit_style)

        self.date_ricambi_ricevuti = QLineEdit()
        self.date_ricambi_ricevuti.setFixedWidth(field_width)
        self.date_ricambi_ricevuti.setPlaceholderText("dd/mm/yyyy")
        self.date_ricambi_ricevuti.setStyleSheet(line_edit_style)

        self.edit_modello = QLineEdit()
        self.edit_modello.setFixedWidth(field_width)
        self.edit_modello.setStyleSheet(line_edit_style)

        self.text_ditta = QComboBox()
        self.text_ditta.setFixedWidth(field_width)
        self.text_ditta.setStyleSheet(combo_style)
        self.text_ditta.addItems(['', 'PIBO', 'HPS', 'ENTERPRISE', 'B2C', 'B2B', 'RED'])
        self.text_ditta.setEditable(True)

        self.date_inizio_mecc = QLineEdit()
        self.date_inizio_mecc.setFixedWidth(field_width)
        self.date_inizio_mecc.setPlaceholderText("dd/mm/yyyy")
        self.date_inizio_mecc.setStyleSheet(line_edit_style)

        self.date_fine_mecc = QLineEdit()
        self.date_fine_mecc.setFixedWidth(field_width)
        self.date_fine_mecc.setPlaceholderText("dd/mm/yyyy")
        self.date_fine_mecc.setStyleSheet(line_edit_style)

        self.date_inizio_carr = QLineEdit()
        self.date_inizio_carr.setFixedWidth(field_width)
        self.date_inizio_carr.setPlaceholderText("dd/mm/yyyy")
        self.date_inizio_carr.setStyleSheet(line_edit_style)

        self.date_fine_carr = QLineEdit()
        self.date_fine_carr.setFixedWidth(field_width)
        self.date_fine_carr.setPlaceholderText("dd/mm/yyyy")
        self.date_fine_carr.setStyleSheet(line_edit_style)

        self.spin_pezzi_carr = QSpinBox()
        self.spin_pezzi_carr.setFixedWidth(field_width)
        self.spin_pezzi_carr.setStyleSheet("""
            QSpinBox {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
                background-color: white;
            }
            QSpinBox:focus {
                border: 1px solid #4a90e2;
            }
        """)

        self.edit_entrata = QLineEdit()
        self.edit_entrata.setFixedWidth(field_width)
        self.edit_entrata.setPlaceholderText("dd/mm/yyyy")
        self.edit_entrata.setStyleSheet(line_edit_style)

        self.edit_data_incarico = QLineEdit()
        self.edit_data_incarico.setFixedWidth(field_width)
        self.edit_data_incarico.setPlaceholderText("dd/mm/yyyy")
        self.edit_data_incarico.setStyleSheet(line_edit_style)

        self.combo_stato_modifica = QComboBox()
        self.combo_stato_modifica.addItems([
            '01 In Stock Luxardo', '02 Attesa Perizia', '03 Attesa Autorizz.',
            '04 Iniziare Carr.', 'Lavorazione Carr.', '11 Attesa Ricambi', '12 Collaudo Carr.',
            '13 Iniziare Mecc.', '14 In Meccanica', '15 Collaudo Mecc.',
            '16 Rettifica cerchi', '17 Altri lavori', '18 In Casa Madre',
            '19 Lavaggio', '20 Controllo Finale', '21 Photoshooting',
            '22 Pronta oggi', '23 Pronta da riconsegnare', '24 Riconsegnata lavorata',
            '25 Riconsegnata da Stock', '26 Non Autorizzata', '27 Gestione Altri Reparti',
            'Consegnata'
        ])
        self.combo_stato_modifica.setFixedWidth(field_width)
        self.combo_stato_modifica.setStyleSheet(combo_style)

        self.text_note_modifica = QTextEdit()
        self.text_note_modifica.setFixedSize(250, 100)  # Set fixed size
        self.text_note_modifica.setStyleSheet("""
            QTextEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 3px;  /* Reduced from 5px */
                background-color: white;
                font-size: 9pt;  /* Reduced font size */
            }
            QTextEdit:focus {
                border: 1px solid #4a90e2;
            }
        """)
        
        # New fields for Aggiorna Dati tab
        self.edit_telaio = QLineEdit()
        self.edit_telaio.setFixedWidth(field_width)
        self.edit_telaio.setStyleSheet(line_edit_style)
        
        self.edit_km = QLineEdit()
        self.edit_km.setFixedWidth(field_width)
        self.edit_km.setStyleSheet(line_edit_style)
        
        self.edit_n_chiave = QLineEdit()
        self.edit_n_chiave.setFixedWidth(field_width)
        self.edit_n_chiave.setStyleSheet(line_edit_style)
        
        self.edit_provenienza = QLineEdit()
        self.edit_provenienza.setFixedWidth(field_width)
        self.edit_provenienza.setStyleSheet(line_edit_style)
        
        self.edit_incarico_filiale = QTextEdit()
        self.edit_incarico_filiale.setFixedSize(250, 100)  # Same size as notes
        self.edit_incarico_filiale.setStyleSheet("""
            QTextEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 3px;  /* Reduced from 5px */
                background-color: white;
                font-size: 9pt;  /* Reduced font size */
            }
            QTextEdit:focus {
                border: 1px solid #4a90e2;
            }
        """)
        
        self.combo_venduta_modifica = QComboBox()
        self.combo_venduta_modifica.addItems(['', 'Sì', 'No'])
        self.combo_venduta_modifica.setFixedWidth(field_width)
        self.combo_venduta_modifica.setStyleSheet(combo_style)
        
        # Create buttons
        self.button_update = QPushButton('Aggiorna Record')
        self.button_update.setFixedWidth(120)  # Reduced from 150
        self.button_update.setFixedHeight(28)  # Added height constraint
        self.button_update.setStyleSheet("""
            QPushButton {
                background-color: #4a90e2;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 4px;  /* Reduced from 8px */
                font-weight: bold;
                font-size: 9pt;  /* Reduced font size */
            }
            QPushButton:hover {
                background-color: #3a80d2;
            }
            QPushButton:pressed {
                background-color: #2a70c2;
            }
        """)

        self.button_delete = QPushButton('Elimina Record')
        self.button_delete.setFixedWidth(120)  # Reduced from 150
        self.button_delete.setFixedHeight(28)  # Added height constraint
        self.button_delete.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 4px;  /* Reduced from 8px */
                font-weight: bold;
                font-size: 9pt;  /* Reduced font size */
            }
            QPushButton:hover {
                background-color: #c82333;
            }
            QPushButton:pressed {
                background-color: #bd2130;
            }
        """)

        # Add fields to the form layout
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Flotta:</b></span>', self.edit_flotta)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Modello:</b></span>', self.edit_modello)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Ditta:</b></span>', self.text_ditta)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Inizio Mecc.:</b></span>', self.date_inizio_mecc)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Fine Mecc.:</b></span>', self.date_fine_mecc)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Inizio Carr.:</b></span>', self.date_inizio_carr)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Fine Carr.:</b></span>', self.date_fine_carr)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Pezzi Carr.:</b></span>', self.spin_pezzi_carr)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Entrata:</b></span>', self.edit_entrata)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Data Incarico:</b></span>', self.edit_data_incarico)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Attesa Ricambi (First):</b></span>', self.date_attesa_ricambi_first)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Attesa Ricambi (Recent):</b></span>', self.date_attesa_ricambi_recent)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Ricambi Ricevuti:</b></span>', self.date_ricambi_ricevuti)
        
        # Add new fields to layout
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Telaio:</b></span>', self.edit_telaio)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Km:</b></span>', self.edit_km)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>N. Chiave:</b></span>', self.edit_n_chiave)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Provenienza:</b></span>', self.edit_provenienza)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Venduta:</b></span>', self.combo_venduta_modifica)
        self.update_fields_layout.addRow('<span style="font-size:9pt;"><b>Stato:</b></span>', self.combo_stato_modifica)
        
        # Create a vertical layout for Note and Incarico Filiale (stacked one above the other)
        note_incarico_layout_v = QVBoxLayout()
        note_incarico_layout_v.setSpacing(6)
        note_incarico_layout_v.setContentsMargins(0, 0, 0, 0)

        note_label = QLabel('<span style="font-size:9pt;"><b>Note:</b></span>')
        note_label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        note_incarico_layout_v.addWidget(note_label)
        note_incarico_layout_v.addWidget(self.text_note_modifica)

        incarico_label = QLabel('<span style="font-size:9pt;"><b>Incarico Filiale:</b></span>')
        incarico_label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        note_incarico_layout_v.addWidget(incarico_label)
        note_incarico_layout_v.addWidget(self.edit_incarico_filiale)
        
        # Add a larger stretch to push buttons to the very bottom, aligned with Stato field
        # This ensures buttons align with the last field (Stato) in the left column
        spacer = QSpacerItem(240, 260, QSizePolicy.Minimum, QSizePolicy.Expanding)
        note_incarico_layout_v.addItem(spacer)
        
        # Add buttons at the bottom of the Note/Incarico column, aligned with Stato field
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)
        buttons_layout.setContentsMargins(0, 5, 0, 0)  # Minimal top margin
        buttons_layout.addWidget(self.button_update)
        buttons_layout.addWidget(self.button_delete)
        buttons_layout.addStretch()  # Push buttons to the left side of the right column
        
        note_incarico_layout_v.addLayout(buttons_layout)

    # Build Note/Incarico widget (will be placed to the right of the form)
        note_incarico_widget = QWidget()
        note_incarico_widget.setLayout(note_incarico_layout_v)
        note_incarico_widget.setContentsMargins(0, 0, 0, 0)

        # Apply role-based restrictions for piazzalista users
        if hasattr(self.main_window, 'user_role') and self.main_window.user_role == 'piazzalista':
            self.apply_piazzalista_restrictions()
        
        # Chat section within "Aggiorna Dati"
        self.chat_group_box = QGroupBox("Chat")
        self.chat_group_box.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 10px;
                font-size: 9pt;  /* Reduced font size */
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                background-color: #f9f9f9;
            }
        """)
        self.chat_layout = QVBoxLayout()
        self.chat_layout.setSpacing(6)  # Reduced from 10
        self.chat_layout.setContentsMargins(6, 6, 6, 6)  # Reduced from 10, 10, 10, 10
        
        self.chat_history = QTextEdit()
        self.chat_history.setReadOnly(True)
        self.chat_history.setStyleSheet("""
            QTextEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 4px;  /* Reduced from 8px */
                background-color: white;
                font-family: Arial, sans-serif;
                font-size: 9pt;  /* Reduced font size */
            }
        """)
        self.chat_layout.addWidget(self.chat_history)

        self.chat_input_layout = QHBoxLayout()
        self.chat_input = QLineEdit()
        self.chat_input.setStyleSheet("""
            QLineEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 4px;  /* Reduced from 8px */
                background-color: white;
                font-size: 9pt;  /* Reduced font size */
            }
            QLineEdit:focus {
                border: 1px solid #4a90e2;
            }
        """)
        self.chat_send_btn = QPushButton("Invia")
        self.chat_send_btn.setFixedWidth(60)  # Reduced width
        self.chat_send_btn.setFixedHeight(24)  # Added height constraint
        self.chat_send_btn.setStyleSheet("""
            QPushButton {
                background-color: #4a90e2;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 3px;  /* Reduced from 8px */
                font-weight: bold;
                font-size: 9pt;  /* Reduced font size */
            }
            QPushButton:hover {
                background-color: #3a80d2;
            }
            QPushButton:pressed {
                background-color: #2a70c2;
            }
        """)
        self.chat_input_layout.addWidget(self.chat_input)
        self.chat_input_layout.addWidget(self.chat_send_btn)
        self.chat_layout.addLayout(self.chat_input_layout)
        self.chat_group_box.setLayout(self.chat_layout)

        # Encapsulate the update form fields into a group box and add to the left side
        self.left_form_group = QGroupBox("Aggiorna Dati")
        self.left_form_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 10px;
                font-size: 9pt;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                background-color: #f9f9f9;
            }
        """)
        # Build a two-column layout inside the group: left=form, right=note/incarico
        group_inner_form = QWidget()
        group_inner_form.setLayout(self.update_fields_layout)

        # Ensure the note/incarico widget has a reasonable fixed width
        note_incarico_widget.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        note_incarico_widget.setFixedWidth(280)

        group_hlayout = QHBoxLayout()
        group_hlayout.setContentsMargins(10, 10, 10, 10)
        group_hlayout.setSpacing(10)
        group_hlayout.addWidget(group_inner_form, 1)
        group_hlayout.addWidget(note_incarico_widget, 0, Qt.AlignTop)

        self.left_form_group.setLayout(group_hlayout)

        # Left side: add grouped form and chat
        left_side_layout.addWidget(self.left_form_group)
        left_side_layout.addWidget(self.chat_group_box)

        # Right side layout: photo sections only (Note/Incarico moved into left form)
        right_side_layout = QVBoxLayout()

        photo_preview_group = QGroupBox("Anteprima Foto")
        photo_preview_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 10px;
                font-size: 9pt;  /* Reduced font size */
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                background-color: #f9f9f9;
            }
        """)
        photo_preview_layout = QVBoxLayout()
        photo_preview_layout.setContentsMargins(6, 6, 6, 6)  # Reduced margins
        self.photo_preview_large = QLabel("Anteprima")
        # Remove fixed size to allow expansion
        self.photo_preview_large.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.photo_preview_large.setMinimumSize(800, 600)  # Set minimum size instead of fixed size
        self.photo_preview_large.setStyleSheet("""
            QLabel {
                border: 1px solid #cccccc;
                border-radius: 4px;
                background-color: #f8f8f8;
                padding: 2px;
                font-size: 9pt;
            }
        """)
        
        self.photo_preview_large.setAlignment(Qt.AlignCenter)
        # Use Qt.KeepAspectRatio to maintain image proportions
        self.photo_preview_large.setScaledContents(False)
        photo_preview_layout.addWidget(self.photo_preview_large)
        photo_preview_group.setLayout(photo_preview_layout)

        photo_thumbnail_group = QGroupBox("Foto Caricate")
        photo_thumbnail_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 8px;
                font-size: 8pt;
                max-height: 100px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 3px;
                background-color: #f9f9f9;
            }
        """)
        photo_thumbnail_layout = QVBoxLayout()
        photo_thumbnail_layout.setContentsMargins(4, 4, 4, 4)  # Further reduced margins
        photo_thumbnail_layout.setSpacing(1)  # Minimal spacing
        self.photo_list_widget_update = QListWidget()
        self.photo_list_widget_update.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)
        self.photo_list_widget_update.setIconSize(QSize(30, 30))  # Reduced to match other tab
        self.photo_list_widget_update.setResizeMode(QListWidget.Adjust)
        self.photo_list_widget_update.setViewMode(QListWidget.IconMode)
        self.photo_list_widget_update.setMovement(QListWidget.Static)
        self.photo_list_widget_update.setWrapping(True)
        self.photo_list_widget_update.setSpacing(1)  # Minimal spacing
        self.photo_list_widget_update.setMaximumHeight(40)  # Reduced to match other tab
        self.photo_list_widget_update.setSelectionMode(QListWidget.ExtendedSelection)  # Enable multiple selection
        self.photo_list_widget_update.setStyleSheet("""
            QListWidget {
                background-color: #f8f8f8;
                border: 1px solid #cccccc;
                border-radius: 3px;
                padding: 1px;  /* Reduced padding */
                font-size: 7pt;  /* Reduced font size */
                max-height: 40px;
            }
            QListWidget::item {
                background-color: white;
                border: 1px solid #e0e0e0;
                border-radius: 3px;
                margin: 0px;
                padding: 0px;
            }
            QListWidget::item:selected {
                background-color: #e6f2ff;
                border: 1px solid #99ccff;
            }
        """)

        # Create the photo management buttons
        self.upload_button_update = QPushButton("Carica Foto")
        self.upload_button_update.setFixedWidth(90)  # Reduced from 100
        self.upload_button_update.setFixedHeight(20)  # Reduced from 24
        self.upload_button_update.setStyleSheet("""
            QPushButton {
                background-color: #4a90e2;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 2px;
                font-weight: bold;
                font-size: 8pt;
            }
            QPushButton:hover {
                background-color: #3a80d2;
            }
            QPushButton:pressed {
                background-color: #2a70c2;
            }
        """)

        self.download_button_update = QPushButton("Scarica Foto")
        self.download_button_update.setFixedWidth(90)  # Reduced from 100
        self.download_button_update.setFixedHeight(20)  # Reduced from 24
        self.download_button_update.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 2px;
                font-weight: bold;
                font-size: 8pt;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:pressed {
                background-color: #1e7e34;
            }
        """)

        self.elimina_button_update = QPushButton("Elimina Foto")
        self.elimina_button_update.setFixedWidth(90)  # Reduced from 100
        self.elimina_button_update.setFixedHeight(20)  # Reduced from 24
        self.elimina_button_update.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                border-radius: 3px;
                padding: 2px;
                font-weight: bold;
                font-size: 8pt;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
            QPushButton:pressed {
                background-color: #bd2130;
            }
        """)
        
        # Create a horizontal layout for buttons
        photo_button_layout = QHBoxLayout()
        photo_button_layout.setSpacing(3)  # Reduced from 5
        photo_button_layout.setContentsMargins(0, 1, 0, 0)  # Top margin reduced from 2
        
        # Add buttons with equal spacing
        photo_button_layout.addWidget(self.upload_button_update)
        photo_button_layout.addWidget(self.download_button_update)
        photo_button_layout.addWidget(self.elimina_button_update)
        photo_button_layout.addStretch(1)  # Add stretch to align buttons to the left
        
        # Add the photo list widget and button layout to the main layout
        photo_thumbnail_layout.addWidget(self.photo_list_widget_update)
        photo_thumbnail_layout.addLayout(photo_button_layout)
        
        # Set the layout on the group box
        photo_thumbnail_group.setLayout(photo_thumbnail_layout)
        
        # Remove the previous insertWidget line since we're already adding the widget above
        # photo_thumbnail_layout.insertWidget(0, self.photo_list_widget_update)

        right_side_layout.addWidget(photo_preview_group, 1)  # Add stretch factor of 1
        right_side_layout.addWidget(photo_thumbnail_group)

        # Replace side-by-side layouts with a splitter for better resizing behavior
        aggiorna_splitter = QSplitter(Qt.Horizontal)
        aggiorna_splitter.setChildrenCollapsible(False)
        aggiorna_splitter.setHandleWidth(8)

        left_side_container = QWidget()
        left_side_container.setLayout(left_side_layout)

        right_side_container = QWidget()
        right_side_container.setLayout(right_side_layout)

        aggiorna_splitter.addWidget(left_side_container)
        aggiorna_splitter.addWidget(right_side_container)
        aggiorna_splitter.setSizes([500, 900])

        self.aggiorna_dati_layout.addWidget(aggiorna_splitter)
        self.aggiorna_dati_tab.setLayout(self.aggiorna_dati_layout)

        # ----------------
        # TAB CONFIGURATION: Based on User Role
        # ----------------
        if hasattr(self.main_window, 'user_role'):
            user_role = self.main_window.user_role
            
            if user_role == 'piazzalista':
                # Piazzalista - Inserimento Dati and Aggiorna Dati tabs (no God Mode)
                self.sub_tab_widget.addTab(self.inserimento_dati_tab, "📝 Inserimento Dati")
                self.sub_tab_widget.addTab(self.aggiorna_dati_tab, "🔄 Aggiorna Dati")
                main_layout.addWidget(self.sub_tab_widget)
            elif user_role == 'admin':
                # Admin - All tabs including God Mode
                self.god_mode = GodMode(self)
                self.godmode_tab = self.god_mode.godmode_tab
                
                self.sub_tab_widget.addTab(self.inserimento_dati_tab, "📝 Inserimento Dati")
                self.sub_tab_widget.addTab(self.aggiorna_dati_tab, "🔄 Aggiorna Dati")
                self.sub_tab_widget.addTab(self.godmode_tab, "⚡ God Mode")
                main_layout.addWidget(self.sub_tab_widget)
            else:
                # Other roles - Regular tabs (no God Mode)
                self.sub_tab_widget.addTab(self.inserimento_dati_tab, "📝 Inserimento Dati")
                self.sub_tab_widget.addTab(self.aggiorna_dati_tab, "🔄 Aggiorna Dati")
                main_layout.addWidget(self.sub_tab_widget)
        else:
            # Fallback - Regular tabs for unknown user role
            self.sub_tab_widget.addTab(self.inserimento_dati_tab, "📝 Inserimento Dati")
            self.sub_tab_widget.addTab(self.aggiorna_dati_tab, "🔄 Aggiorna Dati")
            main_layout.addWidget(self.sub_tab_widget)

        # Always apply the main layout
        self.setLayout(main_layout)

    # ----------------------------------------------------------------
    # Searching & Chat logic
    # ----------------------------------------------------------------
    def search_and_load_chat(self):
        """
        Called when user presses 'Cerca' or hits Enter in the Targa field.
        1) Runs helper.search_record() which sets helper.current_record_id
        2) If found, loads chat messages using that record ID
        """
        self.helper.search_record()
        if self.helper.current_record_id:
            self.load_chat_history(self.helper.current_record_id)
        else:
            self.chat_history.clear()

    def load_chat_history(self, dati_id):
        """Fetch chat from helper.get_chat_history(dati_id) and display it."""
        self.chat_history.clear()
        try:
            messages = self.helper.get_chat_history(dati_id)
            for sender, message, timestamp in messages:
                ts_str = timestamp.strftime('%d/%m/%Y %H:%M:%S')
                self.chat_history.append(f"{ts_str} | {sender}: {message}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error loading chat: {e}")

    def send_chat_message(self):
        dati_id = self.helper.current_record_id
        if not dati_id:
            QMessageBox.warning(self, "No Record", "Please search a record first.")
            return

        new_message = self.chat_input.text().strip()
        if not new_message:
            return  # or show a warning

        try:
            # Use self.logged_in_user instead of a hard-coded name:
            self.helper.insert_chat_message(dati_id, self.logged_in_user, new_message)
            self.load_chat_history(dati_id)
            self.chat_input.clear()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error sending message: {e}")

    def handle_tab_change(self, index):
        """
        Handle tab change event to check for pending photos
        """
        # If there are pending photos and we're trying to switch tabs
        if hasattr(self, 'previous_tab_index') and self.previous_tab_index != index:
            if (self.previous_tab_index == 0 and hasattr(self.helper, 'pending_photos') and 
                self.helper.pending_photos):
                # Ask user if they want to discard pending photos
                reply = QMessageBox.question(
                    self, 
                    'Foto in attesa',
                    'Ci sono foto in attesa di essere salvate. Vuoi scartarle?',
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                
                if reply == QMessageBox.No:
                    # Revert to previous tab
                    self.sub_tab_widget.setCurrentIndex(self.previous_tab_index)
                    return
                else:
                    # Discard pending photos
                    self.helper.discard_pending_photos()
            
            elif (self.previous_tab_index == 1 and hasattr(self.helper, 'pending_photos') and 
                  self.helper.pending_photos):
                # Ask user if they want to discard pending photos
                reply = QMessageBox.question(
                    self, 
                    'Foto in attesa',
                    'Ci sono foto in attesa di essere salvate. Vuoi scartarle?',
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                
                if reply == QMessageBox.No:
                    # Revert to previous tab
                    self.sub_tab_widget.setCurrentIndex(self.previous_tab_index)
                    return
                else:
                    # Discard pending photos
                    self.helper.discard_pending_photos()
        
        # Update previous tab index
        self.previous_tab_index = index
        
    def go_to_aggiorna_dati(self, targa):
        # Sub-tab 0 = Inserimento Dati, 1 = Aggiorna Dati
        self.sub_tab_widget.setCurrentIndex(1)
        self.search_targa.setText(targa)
        self.search_and_load_chat()  # or whichever search method

    def populate_combo_stato(self):
        """Populate the combo_stato widget with available stato options."""
        # Get the current stato from the combo
        current_stato = self.combo_stato.currentText() if self.combo_stato.currentText() else ""
        
        # Clear the combo before adding items
        self.combo_stato.clear()
        
        # Define the list of stato options with proper formatting
        stato_options = [
            '01 In Stock Luxardo',
            '02 Attesa Perizia',
            '03 Attesa Autorizz.',  # Ensure correct spelling with two z's
            '04 Iniziare Carr.',
            'Lavorazione Carr.',
            '11 Attesa Ricambi',
            '12 Collaudo Carr.',
            '13 Iniziare Mecc.',
            '14 In Meccanica',
            '15 Collaudo Mecc.',
            '16 Rettifica cerchi',
            '17 Altri lavori',
            '18 In Casa Madre',
            '19 Lavaggio',
            '20 Controllo Finale',
            '21 Photoshooting',
            '22 Pronta oggi',
            '23 Pronta da riconsegnare',
            '24 Riconsegnata lavorata',
            '25 Riconsegnata da Stock',
            '26 Non Autorizzata',
            '27 Gestione Altri Reparti'
        ]
        
        # Add the options to the combo
        self.combo_stato.addItems(stato_options)
        
        # Try to set the combo to the previous stato if it exists
        if current_stato:
            # Create a mapping for common stato variations to standardized versions
            stato_mapping = {
                'Attesa Autorizzazione': '03 Attesa Autorizz.',
                'Attesa Autoriz.': '03 Attesa Autorizz.',
                'attesa autorizzazione': '03 Attesa Autorizz.',
                'attesa autoriz': '03 Attesa Autorizz.',
                'attesa autorizz': '03 Attesa Autorizz.',
                '03 Attesa Autoriz.': '03 Attesa Autorizz.',
                '03 Attesa Autoriz': '03 Attesa Autorizz.',
                '03 Attesa Autorizzazione': '03 Attesa Autorizz.',
                '03': '03 Attesa Autorizz.',
                'Consegnata': '24 Riconsegnata lavorata',
                'consegnata': '24 Riconsegnata lavorata'
            }
            
            # Map the current stato to its standardized version if needed
            mapped_stato = stato_mapping.get(current_stato, current_stato)
            
            # Find the index of the mapped stato in the combo
            index = self.combo_stato.findText(mapped_stato)
            if index >= 0:
                self.combo_stato.setCurrentIndex(index)
            else:
                # If not found, default to the first item
                self.combo_stato.setCurrentIndex(0)

    def apply_piazzalista_restrictions(self):
        """
        Apply role-based restrictions for piazzalista users.
        Only allow modification of the 'stato' field in the Aggiorna Dati tab.
        """
        try:
            # Style for read-only fields
            readonly_style = "QLineEdit:read-only { background-color: #f0f0f0; } QComboBox:read-only { background-color: #f0f0f0; } QTextEdit:read-only { background-color: #f0f0f0; } QSpinBox:read-only { background-color: #f0f0f0; }"
            
            # Make all fields read-only except the stato field
            if hasattr(self, 'edit_modello'):
                self.edit_modello.setReadOnly(True)
                self.edit_modello.setStyleSheet(self.edit_modello.styleSheet() + readonly_style)
            
            if hasattr(self, 'text_ditta'):
                self.text_ditta.setDisabled(True)
                self.text_ditta.setStyleSheet(self.text_ditta.styleSheet() + readonly_style)
            
            if hasattr(self, 'date_inizio_mecc'):
                self.date_inizio_mecc.setReadOnly(True)
                self.date_inizio_mecc.setStyleSheet(self.date_inizio_mecc.styleSheet() + readonly_style)
            
            if hasattr(self, 'date_fine_mecc'):
                self.date_fine_mecc.setReadOnly(True)
                self.date_fine_mecc.setStyleSheet(self.date_fine_mecc.styleSheet() + readonly_style)
            
            if hasattr(self, 'date_inizio_carr'):
                self.date_inizio_carr.setReadOnly(True)
                self.date_inizio_carr.setStyleSheet(self.date_inizio_carr.styleSheet() + readonly_style)
            
            if hasattr(self, 'date_fine_carr'):
                self.date_fine_carr.setReadOnly(True)
                self.date_fine_carr.setStyleSheet(self.date_fine_carr.styleSheet() + readonly_style)
            
            if hasattr(self, 'spin_pezzi_carr'):
                self.spin_pezzi_carr.setReadOnly(True)
                self.spin_pezzi_carr.setStyleSheet(self.spin_pezzi_carr.styleSheet() + readonly_style)
            
            if hasattr(self, 'edit_entrata'):
                self.edit_entrata.setReadOnly(True)
                self.edit_entrata.setStyleSheet(self.edit_entrata.styleSheet() + readonly_style)
            
            if hasattr(self, 'edit_data_incarico'):
                self.edit_data_incarico.setReadOnly(True)
                self.edit_data_incarico.setStyleSheet(self.edit_data_incarico.styleSheet() + readonly_style)
            
            if hasattr(self, 'date_attesa_ricambi_first'):
                self.date_attesa_ricambi_first.setReadOnly(True)
                self.date_attesa_ricambi_first.setStyleSheet(self.date_attesa_ricambi_first.styleSheet() + readonly_style)
            
            if hasattr(self, 'date_attesa_ricambi_recent'):
                self.date_attesa_ricambi_recent.setReadOnly(True)
                self.date_attesa_ricambi_recent.setStyleSheet(self.date_attesa_ricambi_recent.styleSheet() + readonly_style)
            
            if hasattr(self, 'date_ricambi_ricevuti'):
                self.date_ricambi_ricevuti.setReadOnly(True)
                self.date_ricambi_ricevuti.setStyleSheet(self.date_ricambi_ricevuti.styleSheet() + readonly_style)
            
            if hasattr(self, 'edit_telaio'):
                self.edit_telaio.setReadOnly(True)
                self.edit_telaio.setStyleSheet(self.edit_telaio.styleSheet() + readonly_style)
            
            if hasattr(self, 'edit_km'):
                self.edit_km.setReadOnly(True)
                self.edit_km.setStyleSheet(self.edit_km.styleSheet() + readonly_style)
            
            if hasattr(self, 'edit_n_chiave'):
                self.edit_n_chiave.setReadOnly(True)
                self.edit_n_chiave.setStyleSheet(self.edit_n_chiave.styleSheet() + readonly_style)
            
            if hasattr(self, 'edit_provenienza'):
                self.edit_provenienza.setReadOnly(True)
                self.edit_provenienza.setStyleSheet(self.edit_provenienza.styleSheet() + readonly_style)
            
            if hasattr(self, 'combo_venduta_modifica'):
                self.combo_venduta_modifica.setDisabled(True)
                self.combo_venduta_modifica.setStyleSheet(self.combo_venduta_modifica.styleSheet() + readonly_style)
            
            if hasattr(self, 'text_note_modifica'):
                self.text_note_modifica.setReadOnly(True)
                self.text_note_modifica.setStyleSheet(self.text_note_modifica.styleSheet() + readonly_style)
            
            if hasattr(self, 'edit_incarico_filiale'):
                self.edit_incarico_filiale.setReadOnly(True)
                self.edit_incarico_filiale.setStyleSheet(self.edit_incarico_filiale.styleSheet() + readonly_style)
            
            # Disable photo upload functionality
            if hasattr(self, 'upload_button_update'):
                self.upload_button_update.setDisabled(True)
                self.upload_button_update.setStyleSheet(self.upload_button_update.styleSheet() + "QPushButton:disabled { background-color: #cccccc; }")
            
            # Disable delete button for safety
            if hasattr(self, 'button_delete'):
                self.button_delete.setDisabled(True)
                self.button_delete.setStyleSheet(self.button_delete.styleSheet() + "QPushButton:disabled { background-color: #cccccc; }")
            
            # Disable chat functionality
            if hasattr(self, 'chat_input'):
                self.chat_input.setReadOnly(True)
                self.chat_input.setStyleSheet(self.chat_input.styleSheet() + readonly_style)
            
            if hasattr(self, 'chat_send_btn'):
                self.chat_send_btn.setDisabled(True)
                self.chat_send_btn.setStyleSheet(self.chat_send_btn.styleSheet() + "QPushButton:disabled { background-color: #cccccc; }")
            
            # Keep the stato field and update button enabled
            # self.combo_stato_modifica remains enabled
            # self.button_update remains enabled
            
        except Exception as e:
            print(f"Error applying piazzalista restrictions: {e}")
            # Continue with initialization even if restrictions fail
