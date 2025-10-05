from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, 
                             QPushButton, QLabel, QTableView, QHeaderView, QMessageBox,
                             QScrollArea, QGridLayout, QFileDialog, QDialog, QFormLayout, QFrame)
from PyQt5.QtCore import Qt, QTimer, QModelIndex
from PyQt5.QtGui import QStandardItemModel, QStandardItem, QColor, QBrush
import psycopg2
import psycopg2.extras
import traceback
from datetime import datetime, timedelta
import pandas as pd
import xlsxwriter
from tooltip_manager import TooltipManager
import os
import sys
import time

# Helper Functions
def format_targa_with_days(targa, data_entrata, today_date=None):
    """
    Formats a targa with the number of working days since entrata date.
    
    Args:
        targa: The vehicle license plate
        data_entrata: The entry date string in format 'dd/mm/yyyy'
        today_date: Current date for calculation (defaults to today if None)
        
    Returns:
        str: Formatted string with targa and days, or just targa if no entry date
    """
    if not data_entrata:
        return None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        entrata_date = datetime.strptime(data_entrata, '%d/%m/%Y').date()
        
        # Calculate working days
        if entrata_date == today_date:
            days = 1
        else:
            # Ensure we're counting from earlier date to later date
            earlier_date = min(entrata_date, today_date)
            later_date = max(entrata_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            
            # Ensure we never return 0, always at least 1
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        # If there's an error parsing the date, just return the targa
        return targa

def format_targa_with_perizia_days(targa, data_incarico, today_date=None):
    """
    Formats a targa with the number of working days since incarico date for Attesa Perizia column.
    """
    if not data_incarico:
        return None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        incarico_date = datetime.strptime(data_incarico, '%d/%m/%Y').date()
        
        # Calculate working days using the same logic
        if incarico_date == today_date:
            days = 1
        else:
            earlier_date = min(incarico_date, today_date)
            later_date = max(incarico_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        return targa

def format_targa_with_autorizzazione_days(targa, data_attesa_autorizzazione, today_date=None):
    """
    Formats a targa with the number of working days since autorizzazione date for Attesa Autorizzazione column.
    """
    if not data_attesa_autorizzazione:
        return None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        autorizzazione_date = datetime.strptime(data_attesa_autorizzazione, '%d/%m/%Y').date()
        
        # Calculate working days
        if autorizzazione_date == today_date:
            days = 1
        else:
            earlier_date = min(autorizzazione_date, today_date)
            later_date = max(autorizzazione_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        return targa

def format_targa_with_ricambi_days(targa, data_attesa_ricambi, today_date=None):
    """
    Formats a targa with the number of working days since ricambi date for Attesa Ricambi column.
    """
    if not data_attesa_ricambi:
        return None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        ricambi_date = datetime.strptime(data_attesa_ricambi, '%d/%m/%Y').date()
        
        # Calculate working days
        if ricambi_date == today_date:
            days = 1
        else:
            earlier_date = min(ricambi_date, today_date)
            later_date = max(ricambi_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        return targa

def format_targa_with_iniziare_carr_days(targa, data_iniziare_carr, today_date=None):
    """
    Formats a targa with the number of working days since iniziare carr date for Iniziare Carr column.
    """
    if not data_iniziare_carr:
        return None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        iniziare_carr_date = datetime.strptime(data_iniziare_carr, '%d/%m/%Y').date()
        
        # Calculate working days
        if iniziare_carr_date == today_date:
            days = 1
        else:
            earlier_date = min(iniziare_carr_date, today_date)
            later_date = max(iniziare_carr_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        return targa

def format_targa_with_iniziare_mecc_days(targa, data_iniziare_mecc, today_date=None):
    """
    Formats a targa with the number of working days since iniziare mecc date for Iniziare Mecc column.
    """
    if not data_iniziare_mecc:
        return None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        iniziare_mecc_date = datetime.strptime(data_iniziare_mecc, '%d/%m/%Y').date()
        
        # Calculate working days
        if iniziare_mecc_date == today_date:
            days = 1
        else:
            earlier_date = min(iniziare_mecc_date, today_date)
            later_date = max(iniziare_mecc_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        return targa

def format_targa_with_casa_madre_days(targa, data_casa_madre, today_date=None):
    """
    Formats a targa with the number of working days since casa madre date for In Casa Madre column.
    """
    if not data_casa_madre:
        return None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        casa_madre_date = datetime.strptime(data_casa_madre, '%d/%m/%Y').date()
        
        # Calculate working days
        if casa_madre_date == today_date:
            days = 1
        else:
            earlier_date = min(casa_madre_date, today_date)
            later_date = max(casa_madre_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        return targa

def format_targa_with_collaudo_carr_days(targa, data_collaudo_carr, today_date=None):
    """
    Formats a targa with the number of working days since collaudo carr date for Collaudo Carr column.
    """
    if not data_collaudo_carr:
        return None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        collaudo_carr_date = datetime.strptime(data_collaudo_carr, '%d/%m/%Y').date()
        
        # Calculate working days
        if collaudo_carr_date == today_date:
            days = 1
        else:
            earlier_date = min(collaudo_carr_date, today_date)
            later_date = max(collaudo_carr_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        return targa

def format_targa_with_collaudo_mecc_days(targa, data_collaudo_mecc, today_date=None):
    """
    Formats a targa with the number of working days since collaudo mecc date for Collaudo Mecc column.
    """
    if not data_collaudo_mecc:
        return None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        collaudo_mecc_date = datetime.strptime(data_collaudo_mecc, '%d/%m/%Y').date()
        
        # Calculate working days
        if collaudo_mecc_date == today_date:
            days = 1
        else:
            earlier_date = min(collaudo_mecc_date, today_date)
            later_date = max(collaudo_mecc_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        return targa

def format_targa_with_lavaggio_days(targa, data_lavaggio, today_date=None):
    """
    Formats a targa with the number of working days since lavaggio date for Lavaggio column.
    """
    if not data_lavaggio:
        return None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        lavaggio_date = datetime.strptime(data_lavaggio, '%d/%m/%Y').date()
        
        # Calculate working days
        if lavaggio_date == today_date:
            days = 1
        else:
            earlier_date = min(lavaggio_date, today_date)
            later_date = max(lavaggio_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        return targa

def format_targa_with_controllo_finale_days(targa, data_controllo_finale, today_date=None):
    """
    Formats a targa with the number of working days since controllo finale date for Controllo Finale column.
    """
    if not data_controllo_finale:
        return None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        controllo_finale_date = datetime.strptime(data_controllo_finale, '%d/%m/%Y').date()
        
        # Calculate working days
        if controllo_finale_date == today_date:
            days = 1
        else:
            earlier_date = min(controllo_finale_date, today_date)
            later_date = max(controllo_finale_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        return targa

def format_targa_with_photoshooting_days(targa, data_photoshooting, today_date=None):
    """
    Formats a targa with the number of working days since photoshooting date for Photoshooting column.
    """
    if not data_photoshooting:
        return None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        photoshooting_date = datetime.strptime(data_photoshooting, '%d/%m/%Y').date()
        
        # Calculate working days
        if photoshooting_date == today_date:
            days = 1
        else:
            earlier_date = min(photoshooting_date, today_date)
            later_date = max(photoshooting_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        return targa

def format_targa_with_altri_lavori_days(targa, data_altri_lavori, today_date=None):
    """
    Formats a targa with the number of working days since altri lavori date for Altri Lavori column.
    """
    if not data_altri_lavori:
        return None
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        altri_lavori_date = datetime.strptime(data_altri_lavori, '%d/%m/%Y').date()
        
        # Calculate working days
        if altri_lavori_date == today_date:
            days = 1
        else:
            earlier_date = min(altri_lavori_date, today_date)
            later_date = max(altri_lavori_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        return targa

def format_targa_with_gestione_altri_reparti_days(targa, data_gestione_altri_reparti, today_date=None):
    """
    Formats a targa with the number of working days since gestione altri reparti date for Gestione Altri Reparti column.
    """
    if not data_gestione_altri_reparti:
        return targa
        
    try:
        if today_date is None:
            today_date = datetime.now().date()
            
        gestione_date = datetime.strptime(data_gestione_altri_reparti, '%d/%m/%Y').date()
        
        # Calculate working days
        if gestione_date == today_date:
            days = 1
        else:
            earlier_date = min(gestione_date, today_date)
            later_date = max(gestione_date, today_date)
            
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            days = max(1, days)
        
        return f"{targa} - {days} GG"
    except (ValueError, TypeError):
        return targa

def clean_targa_text(targa):
    """
    Remove HPS, PIBO, and RED from targa text for display in states 06, 07, 09
    
    Args:
        targa: The original targa string
        
    Returns:
        str: Cleaned targa string with HPS, PIBO, and RED removed
    """
    if not targa:
        return targa
    
    # Remove the specific strings (case insensitive)
    cleaned = str(targa)
    terms_to_remove = ['HPS', 'PIBO', 'RED', 'hps', 'pibo', 'red']
    
    for term in terms_to_remove:
        # Remove exact matches of the term
        cleaned = cleaned.replace(term, '')
        # Remove term with spaces around it
        cleaned = cleaned.replace(f' {term} ', ' ')
        cleaned = cleaned.replace(f' {term}', '')
        cleaned = cleaned.replace(f'{term} ', '')
        # Remove term with dashes
        cleaned = cleaned.replace(f'-{term}', '')
        cleaned = cleaned.replace(f'{term}-', '')
    
    # Clean up any double spaces or leading/trailing spaces
    cleaned = ' '.join(cleaned.split())
    
    return cleaned if cleaned else ""

class StatoLavorazioniSimpleTab(QWidget):
    def __init__(self, conn, main_window=None):
        super().__init__()
        self.setWindowTitle('Stato Lavorazioni')
        self.resize(1000, 600)
        self.conn = conn
        self.main_window = main_window
        self.user_role = main_window.user_role if main_window else None
        self.is_closing = False
        
        # Define the column headers in the exact order they should appear
        # These are the base headers - some will always be shown, others only if they have records
        self.always_show_headers = [
            "01 In Stock Luxardo",  # Always first column
            "02 Attesa Perizia",
            "03 Attesa Autoriz.",
            "04 Iniziare Carr."
        ]
        
        # Headers that are only shown if they contain records
        self.conditional_headers = [
            "11 Attesa Ricambi",
            "12 Collaudo Carr.",
            "13 Iniziare Mecc.",
            "14 In Meccanica",
            "15 Collaudo Mecc.",
            "16 Rettifica cerchi",
            "17 Altri lavori",
            "18 In Casa Madre",
            "19 Lavaggio",
            "20 Controllo Finale",
            "21 Photoshooting",
            "22 Pronta Oggi",
            "23 Pronta da riconsegnare",
            "27 Gestione Altri Reparti"
        ]
        
        # Special states that only show records changed today
        self.today_only_states = [
            "24 Riconsegnata lavorata",
            "25 Riconsegnata da Stock",
            "26 Non Autorizzata"
        ]
        
        # Define color mapping for states
        self.color_map = {
            # Special states with fixed colors
            "pronta": QColor(0, 128, 0),  # Darker Green
            "consegnata": QColor(0, 128, 0),  # Darker Green
            "riconsegnata da stock": QColor(0, 128, 0),  # Darker Green
            "non autorizzata": QColor(128, 128, 128),  # Gray
            
            # Default color for any other state
            "default": QColor(255, 255, 255)  # White
        }
        
        # Define colors for days-based coloring
        self.days_colors = {
            "0-5": QColor(173, 216, 230),    # Light Blue
            "6-10": QColor(255, 255, 0),     # Yellow
            "11-15": QColor(255, 165, 0),    # Orange
            "16+": QColor(255, 0, 0)         # Red
        }
        
        # Define state mapping for better matching
        self.state_mapping = {
            "01 in stock luxardo": ["01 in stock luxardo", "in stock", "stock luxardo"],
            "02 attesa perizia": ["02 attesa perizia", "attesa perizia", "perizia"],
            "03 attesa autoriz": ["03 attesa autoriz", "attesa autorizzazione", "autorizzazione"],
            "04 iniziare carr": ["04 iniziare carr", "iniziare carr"],
            "11 attesa ricambi": ["11 attesa ricambi", "attesa ricambi"],
            "12 collaudo carr": ["12 collaudo carr", "collaudo carr"],
            "13 iniziare mecc": ["13 iniziare mecc", "iniziare mecc"],
            "14 in meccanica": ["14 in meccanica", "in meccanica", "lavorazione mecc"],
            "15 collaudo mecc": ["15 collaudo mecc", "collaudo mecc"],
            "16 rettifica cerchi": ["16 rettifica cerchi", "rettifica cerchi", "lavorazione cerchi"],
            "17 altri lavori": ["17 altri lavori", "altri lavori"],
            "18 in casa madre": ["18 in casa madre", "in casa madre", "casa madre"],
            "19 lavaggio": ["19 lavaggio", "lavaggio"],
            "20 controllo finale": ["20 controllo finale", "controllo finale"],
            "21 photoshooting": ["21 photoshooting", "photoshooting"],
            "22 pronta oggi": ["22 pronta oggi", "pronta oggi", "pronta"],
            "23 pronta da riconsegnare": ["23 pronta da riconsegnare", "pronta da riconsegnare"],
            "24 riconsegnata lavorata": ["24 riconsegnata lavorata", "riconsegnata lavorata"],
            "25 riconsegnata da stock": ["25 riconsegnata da stock", "riconsegnata da stock"],
            "26 non autorizzata": ["26 non autorizzata", "non autorizzata"],
            "27 gestione altri reparti": ["27 gestione altri reparti", "gestione altri reparti"]
        }

        # Define the mapping for "In Carr." states based on ditta
        self.in_carr_mapping = {
            "1 B": "05 In Carr. 1 B",
            "2 H": "06 In Carr. 2 H",
            "3 P": "07 In Carr. 3 P",
            "4 I": "08 In Carr. 4 I",
            "5 R": "09 In Carr. 5 R",
            "6 BC": "10 In Carr. 6 BC"
        }
        
        # Extended ditta-to-number mapping for flexibility
        self.ditta_to_number = {
            "1": "1 B", "B": "1 B", "1 B": "1 B", "B2B": "1 B", 
            "2": "2 H", "H": "2 H", "2 H": "2 H", "HPSV": "2 H", "HPS": "2 H",
            "3": "3 P", "P": "3 P", "3 P": "3 P", "PIBO": "3 P",
            "4": "4 I", "I": "4 I", "4 I": "4 I", "ENTERPRISE": "4 I",
            "5": "5 R", "R": "5 R", "5 R": "5 R", "REDCAR": "5 R",
            "6": "6 BC", "BC": "6 BC", "6 BC": "6 BC", "B2C": "6 BC"
        }
        
        self.init_ui()
        
    def init_ui(self):
        layout = QVBoxLayout()

        # Search bar
        search_layout = QHBoxLayout()
        self.search_flotta = QLineEdit(self)
        self.search_flotta.setPlaceholderText("Search by Flotta or Targa...")
        self.search_flotta.setFixedSize(200, 22)  # Slightly wider for better visibility
        
        # Use a timer to debounce search input
        self.search_timer = QTimer(self)
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self.load_data)
        
        # Connect textChanged to the timer
        self.search_flotta.textChanged.connect(self.start_search_timer)
        
        self.search_flotta.setStyleSheet("""
            QLineEdit {
                border: 1px solid #CCCCCC;
                border-radius: 4px;
                padding: 2px 8px;
                background-color: #F5F5F5;
                selection-background-color: #4285F4;
            }
            QLineEdit:focus {
                border: 1px solid #4285F4;
                background-color: white;
            }
        """)
        
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.setFixedSize(100, 22)
        self.refresh_button.clicked.connect(self.load_data)
        self.refresh_button.setStyleSheet("""
            QPushButton {
                background-color: #4285F4;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 2px 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3275E4;
            }
            QPushButton:pressed {
                background-color: #2265D4;
            }
        """)
        
        self.export_button = QPushButton("Export to Excel")
        self.export_button.setFixedSize(120, 22)
        self.export_button.clicked.connect(self.export_to_excel)
        self.export_button.setStyleSheet("""
            QPushButton {
                background-color: #4285F4;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 2px 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3275E4;
            }
            QPushButton:pressed {
                background-color: #2265D4;
            }
        """)
        
        self.export_perizia_button = QPushButton("Export Attesa Perizia")
        self.export_perizia_button.setFixedSize(140, 22)
        self.export_perizia_button.clicked.connect(self.export_attesa_perizia_to_excel)
        self.export_perizia_button.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 2px 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:pressed {
                background-color: #1e7e34;
            }
        """)
        
        search_layout.addWidget(self.search_flotta)
        search_layout.addWidget(self.refresh_button)
        search_layout.addWidget(self.export_button)
        search_layout.addWidget(self.export_perizia_button)
        search_layout.addStretch()
        layout.addLayout(search_layout)

        # Table view
        self.table_view = QTableView()
        self.table_view.doubleClicked.connect(self.handle_table_double_click)
        self.table_view.setShowGrid(True)
        self.table_view.horizontalHeader().setStretchLastSection(True)
        self.table_view.verticalHeader().setVisible(False)  # Hide row numbers
        
        # Set row height to accommodate the additional text
        self.table_view.verticalHeader().setDefaultSectionSize(30)
        
        # Make the table read-only
        self.table_view.setEditTriggers(QTableView.NoEditTriggers)
        
        # Initialize tooltip manager
        self.tooltip_manager = TooltipManager(self.table_view, self.conn)
        
        layout.addWidget(self.table_view)
        
        # Status counts - use a grid layout for better alignment
        self.counts_grid = QGridLayout()
        self.counts_grid.setSpacing(0)
        layout.addLayout(self.counts_grid)
        
        # Total count
        self.total_layout = QHBoxLayout()
        layout.addLayout(self.total_layout)

        self.setLayout(layout)
        
        # Set up auto-refresh timer (refresh every 5 seconds)
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.load_data)
        self.refresh_timer.start(5000)  # 5000 milliseconds = 5 seconds
        
        # Initial data load
        self.load_data()
        
    def showEvent(self, event):
        """Called when the tab is shown"""
        super().showEvent(event)
        # Refresh data when tab is shown
        self.load_data()
        
    def hideEvent(self, event):
        """Called when the tab is hidden"""
        super().hideEvent(event)
        # No need to do anything special when hiding
        
    def closeEvent(self, event):
        """Handle cleanup when the widget is being closed"""
        self.is_closing = True
        # Stop the refresh timer
        if hasattr(self, 'refresh_timer'):
            self.refresh_timer.stop()
        # Clean up tooltip manager
        if hasattr(self, 'tooltip_manager') and self.tooltip_manager:
            self.tooltip_manager.cleanup()
        event.accept()
    
    def ensure_connection(self):
        """Ensures that the database connection is open. If closed, it reconnects silently."""
        try:
            # Don't try to reconnect if we're closing
            if self.is_closing:
                return
                
            # Check if the connection is closed or doesn't exist
            if self.conn is None or self.conn.closed != 0:
                # Reconnect logic would go here
                pass
        except Exception as e:
            if not self.is_closing:
                QMessageBox.critical(self, "Database Error", f"Error connecting to database: {e}")
    
    def match_state_to_column(self, stato, ditta=None):
        """Match a state to the appropriate column based on the state mapping"""
        stato_lower = stato.lower()
        
        # Special handling for "in carr" or "lavorazione carr" states
        if "lavorazione carr" in stato_lower:
            if ditta:
                # Map specific company names to their correct headers
                ditta_upper = ditta.upper()
                
                # Specific matches for each company
                if "B2B" in ditta_upper:
                    return "05 In Carr. B2B"
                elif any(x in ditta_upper for x in ["HPS", "HPSV"]):
                    return "06 In Carr. HPSV"
                elif "PIBO" in ditta_upper:
                    return "07 In Carr. PIBO"
                elif "ENTERPRISE" in ditta_upper or "INTER" in ditta_upper:
                    return "08 In Carr. ENTERPRISE"
                elif "REDCAR" in ditta_upper or "RED CAR" in ditta_upper:
                    return "09 In Carr. REDCAR"
                elif "B2C" in ditta_upper:
                    return "10 In Carr. B2C"
                
                # If no specific match was found, try numeric code matching
                if ditta.isdigit():
                    if ditta == "1":
                        return "05 In Carr. B2B"
                    elif ditta == "2":
                        return "06 In Carr. HPSV"
                    elif ditta == "3":
                        return "07 In Carr. PIBO"
                    elif ditta == "4":
                        return "08 In Carr. ENTERPRISE"
                    elif ditta == "5":
                        return "09 In Carr. REDCAR"
                    elif ditta == "6":
                        return "10 In Carr. B2C"
                
                # Final fallback - use first character but be more strict
                first_char = ditta[0].upper()
                if first_char == "B" and len(ditta) > 1:
                    # Check second character to differentiate B2B from B2C
                    if len(ditta) > 2 and ditta[1:3] == "2B":
                        return "05 In Carr. B2B"
                    elif len(ditta) > 2 and ditta[1:3] == "2C":
                        return "10 In Carr. B2C"
                    else:
                        # Generic B ditta goes to B2B
                        return "05 In Carr. B2B"
                elif first_char == "H":
                    return "06 In Carr. HPSV"
                elif first_char == "P":
                    return "07 In Carr. PIBO"
                elif first_char == "I" or first_char == "E":
                    return "08 In Carr. ENTERPRISE"
                elif first_char == "R":
                    return "09 In Carr. REDCAR"
                elif first_char == "C":
                    return "10 In Carr. B2C"
                
                # If still no match, use default
                return "04 Iniziare Carr."
            else:
                # No ditta specified, use default
                return "04 Iniziare Carr."
        
        # Special handling for attesa autorizzazione
        if "attesa autorizzazione" in stato_lower or "autorizzazione" in stato_lower:
            return "03 Attesa Autoriz."

        # Special handling for lavorazione cerchi / rettifica cerchi
        if "lavorazione cerchi" in stato_lower or "rettifica cerchi" in stato_lower:
            return "16 Rettifica cerchi"
            
        # Special handling for in meccanica / lavorazione mecc
        if "in meccanica" in stato_lower or "lavorazione mecc" in stato_lower:
            return "14 In Meccanica"
            
        # Special handling for in casa madre / casa madre
        if "in casa madre" in stato_lower or "casa madre" in stato_lower:
            return "18 In Casa Madre"
            
        # Special handling for iniziare carr
        if "iniziare carr" in stato_lower:
            return "04 Iniziare Carr."
            
        # Special handling for collaudo carr
        if "collaudo carr" in stato_lower:
            return "12 Collaudo Carr."
            
        # Special handling for iniziare mecc
        if "iniziare mecc" in stato_lower:
            return "13 Iniziare Mecc."
            
        # Special handling for collaudo mecc
        if "collaudo mecc" in stato_lower:
            return "15 Collaudo Mecc."
            
        # Special handling for "In Stock Luxardo"
        if "in stock" in stato_lower and "luxardo" in stato_lower:
            return "01 In Stock Luxardo"
        if "stock luxardo" in stato_lower:
            return "01 In Stock Luxardo"
        if "01" in stato and ("in stock" in stato_lower or "luxardo" in stato_lower):
            return "01 In Stock Luxardo"
            
        # Check for matches in state mapping
        for column_key, terms in self.state_mapping.items():
            # Skip today-only states in general matching
            if column_key in ["23 pronta da riconsegnare", "24 riconsegnata lavorata", "25 riconsegnata da stock", "26 non autorizzata"]:
                continue
                
            if any(term in stato_lower for term in terms):
                # Map to the appropriate column header
                for header in self.always_show_headers + self.conditional_headers + self.today_only_states:
                    if header.lower().endswith(column_key.lower()):
                        return header
        
        return None
    
    def load_data(self):
        """Load data from database and populate tables"""
        try:
            # Get the current date for filtering records
            current_date = datetime.now().date()
            today_str = datetime.now().strftime('%d/%m/%Y')
            
            # Initialize variables to avoid UnboundLocalError
            regular_rows = []
            pronta_oggi_rows = []
            pronta_da_riconsegnare_rows = []
            riconsegnata_da_stock_rows = []
            non_autorizzata_rows = []
            gestione_altri_reparti_rows = []
            
            # Fetch all vehicle records
            # Check connection before use
            if self.conn.closed:
                print("❌ Database connection is closed - cannot load data")
                self.show_connection_error()
                return
                
            with self.conn:
                cursor = self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
                
                # Add search filter if provided
                search_filter = ''
                if hasattr(self, 'search_flotta') and self.search_flotta.text():
                    search_filter = self.search_flotta.text().strip().upper()
            
                try:
                    # Get all regular (non-today-only) records, including all columns
                    # Note: We're not using DISTINCT on targa here to get all records
                    if search_filter:
                        cursor.execute('''
                            SELECT targa, flotta, stato, data_incarico, data_consegnata, ditta, entrata,
                            inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                            data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                            data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock,
                            data_attesa_autorizzazione, data_pronta_da_riconsegnare, data_attesa_perizia, attesa_ricambi_first, data_iniziare_carr, data_in_stock_luxardo, id
                    FROM dati
                            WHERE (UPPER(targa) LIKE UPPER(%s) OR UPPER(flotta) LIKE UPPER(%s))
                            AND LOWER(stato) NOT IN ('riconsegnata lavorata', '24 riconsegnata lavorata', 'riconsegnata da stock', '25 riconsegnata da stock', 'non autorizzata', '26 non autorizzata')
                        ''', (f'%{search_filter}%', f'%{search_filter}%'))
                    else:
                        cursor.execute('''
                            SELECT targa, flotta, stato, data_incarico, data_consegnata, ditta, entrata,
                            inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                            data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                            data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock,
                            data_attesa_autorizzazione, data_pronta_da_riconsegnare, data_attesa_perizia, attesa_ricambi_first, data_iniziare_carr, data_in_stock_luxardo, id
                            FROM dati
                            WHERE LOWER(stato) NOT IN ('riconsegnata lavorata', '24 riconsegnata lavorata', 'riconsegnata da stock', '25 riconsegnata da stock', 'non autorizzata', '26 non autorizzata')
                        ''')
                
                    # Fetch regular records
                    all_regular_rows = cursor.fetchall()
                    
                    # Process records with the same targa:
                    # 1. Group records by targa
                    targa_grouped_records = {}
                    for row in all_regular_rows:
                        targa = row['targa']
                        stato = row['stato'].lower() if row['stato'] else ''
                        
                        if targa not in targa_grouped_records:
                            targa_grouped_records[targa] = []
                        
                        targa_grouped_records[targa].append(row)
                    
                    # 2. For each targa, apply our rules
                    regular_rows = []
                    for targa, records in targa_grouped_records.items():
                        # Sort by ID descending (most recent first)
                        records.sort(key=lambda r: r['id'], reverse=True)
                        
                        # Check if we have multiple records and any of them are not "Consegnata"
                        non_consegnata_records = [r for r in records if r['stato'].lower() != 'consegnata']
                        
                        if non_consegnata_records:
                            # Add all in-process records
                            for record in non_consegnata_records:
                                regular_rows.append(record)
                        else:
                            # If all are consegnata, add only the most recent one
                            regular_rows.append(records[0])
                            
                except Exception as e:
                    print(f"Error fetching regular records: {e}")
                    regular_rows = []

                # Set pronta_oggi_rows to empty since they're now included in regular_rows
                pronta_oggi_rows = []

                try:
                    # Get "Riconsegnata lavorata" records for today only
                    if search_filter:
                        cursor.execute('''
                            SELECT DISTINCT targa, flotta, stato, data_incarico, data_consegnata, ditta, entrata,
                            inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                            data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                            data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock,
                            data_pronta_da_riconsegnare
                            FROM dati
                            WHERE (UPPER(targa) LIKE UPPER(%s) OR UPPER(flotta) LIKE UPPER(%s))
                            AND LOWER(stato) IN ('riconsegnata lavorata', '24 riconsegnata lavorata') AND data_consegnata = %s
                        ''', (f'%{search_filter}%', f'%{search_filter}%', today_str))
                    else:
                        cursor.execute('''
                            SELECT DISTINCT targa, flotta, stato, data_incarico, data_consegnata, ditta, entrata,
                            inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                            data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                            data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock,
                            data_pronta_da_riconsegnare
                            FROM dati
                            WHERE LOWER(stato) IN ('riconsegnata lavorata', '24 riconsegnata lavorata') AND data_consegnata = %s
                        ''', (today_str,))
                    
                    # Fetch Riconsegnata lavorata records
                    riconsegnata_lavorata_rows = [dict(row) for row in cursor.fetchall()]
                except Exception as e:
                    print(f"Error fetching riconsegnata lavorata records: {e}")
                    riconsegnata_lavorata_rows = []
                
                try:
                    # Get "Riconsegnata da Stock" records for today only
                    if search_filter:
                        cursor.execute('''
                            SELECT DISTINCT targa, flotta, stato, data_incarico, data_consegnata, ditta, entrata,
                            inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                            data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                            data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock,
                            data_pronta_da_riconsegnare
                            FROM dati
                            WHERE (UPPER(targa) LIKE UPPER(%s) OR UPPER(flotta) LIKE UPPER(%s))
                            AND LOWER(stato) IN ('riconsegnata da stock', '25 riconsegnata da stock') AND data_riconsegnata_da_stock = %s
                        ''', (f'%{search_filter}%', f'%{search_filter}%', today_str))
                    else:
                        cursor.execute('''
                            SELECT DISTINCT targa, flotta, stato, data_incarico, data_consegnata, ditta, entrata,
                            inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                            data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                            data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock,
                            data_pronta_da_riconsegnare
                            FROM dati
                            WHERE LOWER(stato) IN ('riconsegnata da stock', '25 riconsegnata da stock') AND data_riconsegnata_da_stock = %s
                        ''', (today_str,))
                    
                    # Fetch Riconsegnata da Stock records
                    riconsegnata_da_stock_rows = [dict(row) for row in cursor.fetchall()]
                except Exception as e:
                    print(f"Error fetching riconsegnata da stock records: {e}")
                    riconsegnata_da_stock_rows = []
                
                try:
                    # Get "Non Autorizzata" records for today
                    if search_filter:
                        cursor.execute('''
                            SELECT DISTINCT targa, flotta, stato, data_incarico, data_consegnata, ditta, entrata,
                            inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                            data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                            data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                        FROM dati
                            WHERE (UPPER(targa) LIKE UPPER(%s) OR UPPER(flotta) LIKE UPPER(%s))
                            AND LOWER(stato) IN ('non autorizzata', '26 non autorizzata') AND data_non_autorizzata = %s
                        ''', (f'%{search_filter}%', f'%{search_filter}%', today_str))
                    else:
                        cursor.execute('''
                            SELECT DISTINCT targa, flotta, stato, data_incarico, data_consegnata, ditta, entrata,
                            inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                            data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                            data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                            FROM dati
                            WHERE LOWER(stato) IN ('non autorizzata', '26 non autorizzata') AND data_non_autorizzata = %s
                        ''', (today_str,))
                    
                    # Fetch Non Autorizzata records
                    non_autorizzata_rows = [dict(row) for row in cursor.fetchall()]
                except Exception as e:
                    print(f"Error fetching non autorizzata records: {e}")
                    non_autorizzata_rows = []
                
                # Set gestione_altri_reparti_rows to empty since they're now included in regular_rows
                gestione_altri_reparti_rows = []
                
                # Special handling for state "Attesa Autorizzazione"
                try:
                    # Get records with "Attesa Autorizzazione" state or its variations 
                    if search_filter:
                        cursor.execute('''
                            SELECT targa, flotta, stato, data_incarico, data_consegnata, ditta, entrata,
                            inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                            data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                            data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock,
                            data_attesa_autorizzazione, data_pronta_da_riconsegnare, id
                            FROM dati
                            WHERE (UPPER(targa) LIKE UPPER(%s) OR UPPER(flotta) LIKE UPPER(%s))
                            AND (LOWER(stato) LIKE '%%attesa autoriz%%' OR LOWER(stato) LIKE '%%attesa autorizzazione%%' OR LOWER(stato) = '03 attesa autoriz.')
                        ''', (f'%{search_filter}%', f'%{search_filter}%'))
                    else:
                        cursor.execute('''
                            SELECT targa, flotta, stato, data_incarico, data_consegnata, ditta, entrata,
                            inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                            data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                            data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock,
                            data_attesa_autorizzazione, data_pronta_da_riconsegnare, id
                            FROM dati
                            WHERE (LOWER(stato) LIKE '%%attesa autoriz%%' OR LOWER(stato) LIKE '%%attesa autorizzazione%%' OR LOWER(stato) = '03 attesa autoriz.')
                        ''')
                    
                    # Add these additional records for "Attesa Autorizzazione" to the regular rows
                    attesa_autorizzazione_rows = cursor.fetchall()
                    
                    # Track IDs we already have to avoid duplications
                    existing_ids = {row['id'] for row in regular_rows if 'id' in row}
                    
                    # Only add records that aren't already in regular_rows
                    for row in attesa_autorizzazione_rows:
                        if row['id'] not in existing_ids:
                            regular_rows.append(row)
                            existing_ids.add(row['id'])
                except Exception as e:
                    print(f"Error fetching attesa autorizzazione records: {e}")
                    # Continue with what we have
                
                # Add source tracking to records to avoid redundant date checking
                # Tag records from today-only queries with their source
                for row in pronta_da_riconsegnare_rows:
                    row['_source'] = 'today_only_23'
                for row in riconsegnata_lavorata_rows:
                    row['_source'] = 'today_only_24' 
                for row in riconsegnata_da_stock_rows:
                    row['_source'] = 'today_only_25'
                for row in non_autorizzata_rows:
                    row['_source'] = 'today_only_26'
                
                # Combine all the records
                rows = (regular_rows + pronta_oggi_rows + pronta_da_riconsegnare_rows + 
                       riconsegnata_da_stock_rows + non_autorizzata_rows + gestione_altri_reparti_rows + 
                       riconsegnata_lavorata_rows)
                
                # Store all targas with their entry dates for later use
                targa_entry_dates = {}
                for row in rows:
                    targa_entry_dates[row['targa']] = row['entrata']
            
                # Define the "In Carr." headers with company names
                in_carr_headers = [
                    "05 In Carr. B2B",
                    "06 In Carr. HPSV",
                    "07 In Carr. PIBO",
                    "08 In Carr. ENTERPRISE",
                    "09 In Carr. REDCAR",
                    "10 In Carr. B2C"
                ]
                
                # Create the final column headers list - start with always shown headers
                all_headers = self.always_show_headers.copy()
                
                # Insert our In Carr. headers right after "04 Iniziare Carr."
                carr_index = -1
                for i, header in enumerate(all_headers):
                    if "04 Iniziare Carr." in header:
                        carr_index = i
                        break
                        
                if carr_index != -1:
                    # Insert in_carr_headers after Iniziare Carr.
                    for i, header in enumerate(in_carr_headers):
                        all_headers.insert(carr_index + 1 + i, header)
                    else:
                    # If not found, just append them
                        all_headers.extend(in_carr_headers)
                
                # Add the conditional headers
                all_headers.extend(self.conditional_headers)
                
                # Add the today-only states
                all_headers.extend(self.today_only_states)
                
                # Create a dictionary to store records for each column
                records_by_column = {header: [] for header in all_headers}
                
                # Process each vehicle record to determine which column it belongs in
                
                for row in rows:
                    targa = row['targa']
                    flotta = row['flotta']
                    stato = row['stato'].strip() if row['stato'] else ''
                    data_incarico = row['data_incarico']
                    ditta = row['ditta']
                    
                    # Find the appropriate column for this record
                    target_column = None
                    stato_lower = stato.lower()
                    
                    # Use source tracking instead of redundant date checking for today-only states
                    record_source = row.get('_source', '')
                    if record_source == 'today_only_24':
                        target_column = "24 Riconsegnata lavorata"
                    elif record_source == 'today_only_25':
                        target_column = "25 Riconsegnata da Stock"
                    elif record_source == 'today_only_26':
                        target_column = "26 Non Autorizzata"

                    # Handle always-show and specific states first to prevent incorrect matching
                    elif 'pronta da riconsegnare' in stato_lower:
                        target_column = "23 Pronta da riconsegnare"
                    elif 'pronta' in stato_lower: # This will catch 'pronta oggi' and 'pronta'
                        target_column = "22 Pronta Oggi"
                    elif 'gestione altri reparti' in stato_lower:
                        target_column = "27 Gestione Altri Reparti"
                        
                    # Check if any today-only states are leaking from regular records
                    elif stato.lower() in ['riconsegnata lavorata', 'riconsegnata da stock', 'non autorizzata']:
                        # Don't assign these to any column - they should come from today-only queries
                        target_column = None
                    # Special handling for specific states we need to make sure appear
                    elif stato.lower() == 'collaudo carr' or "collaudo carr" in stato.lower():
                        target_column = "12 Collaudo Carr."
                    elif stato.lower() == 'iniziare mecc' or "iniziare mecc" in stato.lower():
                        target_column = "13 Iniziare Mecc."
                    elif stato.lower() == 'collaudo mecc' or "collaudo mecc" in stato.lower():
                        target_column = "15 Collaudo Mecc."
                    elif stato.lower() == 'attesa autorizzazione' or "attesa autoriz" in stato.lower():
                        target_column = "03 Attesa Autoriz."
                    # For all other records, use the regular state matching
                    else:
                        target_column = self.match_state_to_column(stato, ditta)
                        
                        # Check if match_state_to_column is trying to assign today-only states
                        if target_column in ["24 Riconsegnata lavorata", "25 Riconsegnata da Stock", "26 Non Autorizzata"]:
                            target_column = None  # Block the assignment
                    
                    # If we found a matching column, add the record with full row data
                    if target_column and target_column in records_by_column:
                        records_by_column[target_column].append((targa, flotta, stato, data_incarico, row))
                
                # Filter the headers based on which ones have records
                active_headers = []
                for header in all_headers:
                    if header in records_by_column and records_by_column[header]:
                        if header not in active_headers:
                            active_headers.append(header)

                # Filter the records_by_column to only include active headers
                active_records = {header: records_by_column[header] for header in active_headers}
                
                # Now create the table headers and populate cells with only active headers
                self.setup_table_headers(active_headers)
                self.populate_table_cells(active_records, active_headers, targa_entry_dates)
                
                # Add color legend
                self.add_color_legend()
                
        except (psycopg2.InterfaceError, psycopg2.OperationalError, psycopg2.DatabaseError) as e:
            print(f"Error loading data: {e}")
            self.show_connection_error()
        except Exception as e:
            print(f"Error loading data: {e}")
            traceback.print_exc()
    
    def show_connection_error(self):
        """Signal main window to handle database connection loss"""
        # Delegate to main window's centralized handler to prevent duplicate dialogs
        if hasattr(self, 'main_window') and self.main_window:
            self.main_window.handle_connection_lost()
    
    def clear_layout(self, layout):
        """Clear all widgets from a layout"""
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
    
    def get_color_for_header(self, header):
        """Get the appropriate color for a header"""
        header_lower = header.lower()
        
        # Special states with fixed colors
        if header_lower == "pronta":
            return self.color_map["pronta"]
        elif header_lower == "consegnata":
            return self.color_map["consegnata"]
        elif header_lower == "riconsegnata da stock":
            return self.color_map["riconsegnata da stock"]
        elif header_lower == "non autorizzata":
            return self.color_map["non autorizzata"]
        
        # Default to yellow for other headers
        return self.days_colors["0-5"]
    
    def get_state_date(self, header, record_details):
        """Get the appropriate date for a specific state/column"""
        header_lower = header.lower()
        
        # Map headers to their corresponding date fields
        date_field_mapping = {
            "in stock luxardo": "data_in_stock_luxardo",
            "attesa perizia": "data_attesa_perizia",
            "attesa autorizzazione": "data_attesa_autorizzazione",
            "attesa ricambi": "attesa_ricambi_first",
            "iniziare carr.": "data_iniziare_carr",
            "in carr.": "inizio_carr",  # Base field for "In Carr. DITTA" columns
            "iniziare mecc.": "data_iniziare_mecc",
            "in meccanica": "inizio_mecc",
            "collaudo mecc.": "data_collaudo_mecc",
            "collaudo carr.": "data_collaudo_carr",
            "lavorazione cerchi": "data_lavorazione_cerchi",
            "in casa madre": "data_casa_madre",
            "altri lavori": "data_altri_lavori",
            "lavaggio": "data_lavaggio",
            "controllo finale": "data_controllo_finale",
            "photoshooting": "data_photoshooting",
            "pronta": "data_pronta",
            "pronta da riconsegnare": "data_pronta_da_riconsegnare",
            "riconsegnata lavorata": "data_consegnata",
            "consegnata": "data_consegnata",
            "riconsegnata da stock": "data_riconsegnata_da_stock",
            "non autorizzata": "data_non_autorizzata",
            "gestione altri reparti": "data_gestione_altri_reparti"
        }
        
        # Handle "In Carr. DITTA" columns
        if "in carr." in header_lower:
            return record_details.get("inizio_carr")
        
        # Find the matching date field
        for key, field in date_field_mapping.items():
            if key in header_lower:
                return record_details.get(field)
        
        # Default to entrata date if no specific date is found
        return record_details.get("entrata")
    
    def get_color_for_stato_days(self, header, stato, row_data, today_date):
        """Get the appropriate color for a targa based on days since put into current stato"""
        header_lower = header.lower()
        header_num = header.split()[0] if " " in header else ""
        
        # Special states with fixed colors (not time-based)
        if "pronta" in stato.lower() or "pronta" in header_lower:
            return self.color_map["pronta"]
        elif "consegnata" in stato.lower() or "consegnata" in header_lower:
            return self.color_map["consegnata"]
        elif "riconsegnata da stock" in stato.lower() or "riconsegnata da stock" in header_lower:
            return self.color_map["riconsegnata da stock"]
        elif "non autorizzata" in stato.lower() or "non autorizzata" in header_lower:
            return self.color_map["non autorizzata"]
        
        # Get the specific date field for this stato
        state_date = None
        
        # Map header/stato to specific date field
        if "attesa perizia" in header_lower:
            state_date = row_data.get('data_attesa_perizia')
        elif "attesa autoriz" in header_lower or "attesa autorizzazione" in header_lower:
            state_date = row_data.get('data_attesa_autorizzazione')
        elif "iniziare carr" in header_lower:
            state_date = row_data.get('data_iniziare_carr')
        elif "attesa ricambi" in header_lower:
            state_date = row_data.get('attesa_ricambi_first')
        elif "collaudo carr" in header_lower:
            state_date = row_data.get('data_collaudo_carr')
        elif "iniziare mecc" in header_lower:
            state_date = row_data.get('data_iniziare_mecc')
        elif "collaudo mecc" in header_lower:
            state_date = row_data.get('data_collaudo_mecc')
        elif "casa madre" in header_lower:
            state_date = row_data.get('data_casa_madre')
        elif "lavaggio" in header_lower:
            state_date = row_data.get('data_lavaggio')
        elif "controllo finale" in header_lower:
            state_date = row_data.get('data_controllo_finale')
        elif "photoshooting" in header_lower:
            state_date = row_data.get('data_photoshooting')
        elif "altri lavori" in header_lower:
            state_date = row_data.get('data_altri_lavori')
        elif "gestione altri reparti" in header_lower:
            state_date = row_data.get('data_gestione_altri_reparti')
        elif "in carr" in header_lower:
            state_date = row_data.get('inizio_carr')
        elif "in meccanica" in header_lower:
            state_date = row_data.get('inizio_mecc')
        elif "in stock luxardo" in header_lower:
            state_date = row_data.get('entrata')  # Use entrata for stock
        else:
            # Fallback to entrata for unrecognized states
            state_date = row_data.get('entrata')
        
        # If no state date, return no color (default)
        if not state_date:
            return None
            
        try:
            # Calculate working days since the record was put into this stato
            state_date_obj = datetime.strptime(state_date, '%d/%m/%Y').date()
            days_in_stato = self.calculate_working_days(state_date_obj, today_date)
            
            # Apply color based on days in current stato
            if days_in_stato <= 5:
                return self.days_colors["0-5"]    # Light blue
            elif days_in_stato <= 10:
                return self.days_colors["6-10"]   # Yellow
            elif days_in_stato <= 15:
                return self.days_colors["11-15"]  # Orange
            else:
                return self.days_colors["16+"]    # Red
                
        except (ValueError, TypeError):
            # If date parsing fails, return no color
            return None

    def get_color_for_targa(self, header, stato, state_date, today_date, record_details=None):
        """Get the appropriate color for a targa based on state and days since state change"""
        header_lower = header.lower()
        header_num = header.split()[0] if " " in header else ""
        
        # Special states with fixed colors
        if "pronta" in stato.lower() or "pronta" in header_lower:
            return self.color_map["pronta"]
        elif "consegnata" in stato.lower() or "consegnata" in header_lower:
            return self.color_map["consegnata"]
        elif "riconsegnata da stock" in stato.lower() or "riconsegnata da stock" in header_lower:
            return self.color_map["riconsegnata da stock"]
        elif "non autorizzata" in stato.lower() or "non autorizzata" in header_lower:
            return self.color_map["non autorizzata"]
        
        try:
            # Special handling for "In Carr" (Lavorazione) records
            if "in carr" in header_lower and header_num in ["05", "06", "07", "08", "09", "10"]:
                if state_date:
                    state_date_obj = datetime.strptime(state_date, '%d/%m/%Y').date()
                    actual_days = self.calculate_working_days(state_date_obj, today_date)
                    days_remaining = 5 - actual_days  # 5-day countdown for Lavorazione
                    
                    # Color logic for Lavorazione records
                    if days_remaining >= 0:
                        # Within 5-day window, show normal countdown
                        return self.days_colors["0-5"]  # Light Blue for on time
                    else:
                        # After 5 days, show overtime with red color
                        return self.days_colors["16+"]  # Red for overdue
            
            # Special handling for "In Meccanica" states (unchanged)
            elif "in meccanica" in header_lower or header_num == "14":
                if state_date:
                    state_date_obj = datetime.strptime(state_date, '%d/%m/%Y').date()
                    actual_days = self.calculate_working_days(state_date_obj, today_date)
                    days_remaining = 6 - actual_days
                    
                    # Color logic for In Meccanica based on days remaining
                    if days_remaining <= 0:
                        return self.days_colors["16+"]  # Red for overdue
                    else:
                        return self.days_colors["0-5"]  # Light Blue for on time
            
            # For all other states, calculate days since entry
            days = 1  # Default
            if state_date:
                try:
                    state_date_obj = datetime.strptime(state_date, '%d/%m/%Y').date()
                    days = self.calculate_working_days(state_date_obj, today_date)
                except (ValueError, TypeError):
                    pass
            
            # Apply color based on days
                if days <= 5:
                 return self.days_colors["0-5"]      # Light Blue for 0-5 days
                elif days <= 10:
                 return self.days_colors["6-10"]     # Yellow for 6-10 days
                elif days <= 15:
                 return self.days_colors["11-15"]    # Orange for 11-15 days
                else:
                 return self.days_colors["16+"]      # Red for 16+ days
                
        except (ValueError, TypeError):
            # If there's an error, default to light blue
            return self.days_colors["0-5"]
        
        # Default color if we somehow get here
        return self.days_colors["0-5"]
    
    def calculate_working_days(self, start_date, end_date):
        """Returns the count of weekdays between two dates."""
        # Calculate days between the dates (including the start date)
        if start_date == end_date:
            return 1
            
        # Ensure we're counting from earlier date to later date
        earlier_date = min(start_date, end_date)
        later_date = max(start_date, end_date)
        
        total_days = (later_date - earlier_date).days + 1
        day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
        days = sum(1 for d in day_gen if d.weekday() < 5)
        
        # Ensure we never return 0, always at least 1
        return max(1, days)
    
    def add_color_legend(self):
        """Add a color legend at the bottom of the tab"""
        # Clear any existing legend
        if hasattr(self, 'legend_container') and self.legend_container:
            self.legend_container.deleteLater()
        
        # Create a container widget for the legend matching the photo exactly
        self.legend_container = QWidget()
        self.legend_container.setStyleSheet("""
            border-top: 1px solid #aaaaaa; 
            background-color: #f5f5f5; 
            padding: 2px;
        """)
        self.legend_container.setFixedHeight(25)  # Fixed height for legend
        
        legend_container_layout = QHBoxLayout(self.legend_container)
        legend_container_layout.setContentsMargins(5, 2, 5, 2)
        legend_container_layout.setSpacing(5)
        
        # Add a "Legenda:" label with styling to match photo
        legend_title = QLabel("Legenda:")
        legend_title.setStyleSheet("font-weight: bold; font-size: 9pt;")
        legend_container_layout.addWidget(legend_title)
        
        # Add legend items matching the exact format in the image
        legend_items = [
            ("0-5 giorni", self.days_colors["0-5"]),
            ("6-10 giorni", self.days_colors["6-10"]),
            ("11-15 giorni", self.days_colors["11-15"]),
            ("16+ giorni", self.days_colors["16+"]),
            ("Pronta", self.color_map["pronta"]),
            ("Consegnata", self.color_map["consegnata"]),
            ("Riconsegnata da Stock", self.color_map["riconsegnata da stock"]),
            ("Non Autorizzata", self.color_map["non autorizzata"])
        ]
        
        for text, color in legend_items:
            # Create a colored square exactly like in photo
            color_label = QLabel()
            color_label.setFixedSize(14, 14)
            color_label.setStyleSheet(f"""
                background-color: {color.name()}; 
                border: 1px solid #777777;
            """)
            
            # Create a text label with matching style
            text_label = QLabel(text)
            text_label.setStyleSheet("font-size: 9pt;")
            
            # Add to layout directly
            legend_container_layout.addWidget(color_label)
            legend_container_layout.addWidget(text_label)
        
        # Add stretch to keep items to the left
        legend_container_layout.addStretch()
        
        # Add the legend container to the main layout to be fixed at bottom
        self.layout().addWidget(self.legend_container)
    
    def handle_table_double_click(self, index):
        if not index.isValid():
            return
            
        model = index.model()
        display_text = model.data(index)
        column_header = model.headerData(index.column(), Qt.Horizontal)
        
        print(f"Double-clicked cell - Header: {column_header}, Content: {display_text}")
        
        if not display_text:
            return
        
        try:
            display_text = str(display_text).strip()
            targa = None
            
            # Check if it has both targa and days format
            if " - " in display_text:
                parts = display_text.split(" - ", 1)  # Split only on first occurrence
                targa = parts[0].strip()
            # If no format with dash, just use the whole text as targa
            else:
                targa = display_text
            
            print(f"Extracted targa: {targa}")
            
            # Validate targa
            if not targa or len(targa) < 4:
                print(f"Invalid targa found: {targa}")
                return
            
            # Get the column header (stato)
            column_index = index.column()
            stato = model.headerData(column_index, Qt.Horizontal)
            
            # Special handling for state 01 (In Stock Luxardo)
            if stato and ("01" in stato or "In Stock" in stato or "in stock" in stato.lower()):
                print(f"Special handling for In Stock Luxardo state: {stato}")
                
                # Use consistent formatting for the state
                cleaned_stato = "01 In Stock Luxardo"
                
                # Make sure stato is properly formatted for redirection
                if self.user_role == 'direzione':
                    self.show_vehicle_info_dialog(targa, cleaned_stato)
                elif self.main_window is not None:
                    try:
                        print(f"Redirecting to aggiorna_dati with targa: {targa}, stato: {cleaned_stato}")
                        self.main_window.redirect_to_aggiorna_dati(targa, cleaned_stato)
                    except Exception as redirect_error:
                        print(f"Error during redirection: {str(redirect_error)}")
                        QMessageBox.warning(self, "Errore Redirezione", 
                                         f"Errore durante la redirezione: {str(redirect_error)}")
                else:
                    QMessageBox.information(self, "No Parent Method", "Cannot redirect. No main_window found.")
                return
                
            # Special handling for state 02 (Attesa Perizia)
            if stato and ("02" in stato or "Attesa Perizia" in stato or "perizia" in stato.lower()):
                print(f"Special handling for Attesa Perizia state: {stato}")
                
                # Use consistent formatting for the state
                cleaned_stato = "02 Attesa Perizia"
                
                # Make sure stato is properly formatted for redirection
                if self.user_role == 'direzione':
                    self.show_vehicle_info_dialog(targa, cleaned_stato)
                elif self.main_window is not None:
                    try:
                        print(f"Redirecting to aggiorna_dati with targa: {targa}, stato: {cleaned_stato}")
                        self.main_window.redirect_to_aggiorna_dati(targa, cleaned_stato)
                    except Exception as redirect_error:
                        print(f"Error during redirection: {str(redirect_error)}")
                        QMessageBox.warning(self, "Errore Redirezione", 
                                         f"Errore durante la redirezione: {str(redirect_error)}")
                else:
                    QMessageBox.information(self, "No Parent Method", "Cannot redirect. No main_window found.")
                return
            
            # Special handling for states 05-10 (In Carr.)
            if stato and "In Carr." in stato:
                print(f"Special handling for In Carr. state: {stato}")
                
                # Clean up the column header if it's in the format of "07 In Carr. DITTA"
                # First check if it starts with a number
                cleaned_stato = stato
                if stato[0].isdigit() and " " in stato:
                    # Extract the parts after the number
                    parts = stato.split(" ", 1)
                    if len(parts) > 1:
                        # Keep the "In Carr. DITTA" part
                        cleaned_stato = parts[1]
                
                # Make sure stato is properly formatted for redirection
                if self.user_role == 'direzione':
                    self.show_vehicle_info_dialog(targa, cleaned_stato)
                elif self.main_window is not None:
                    try:
                        print(f"Redirecting to aggiorna_dati with targa: {targa}, stato: {cleaned_stato}")
                        self.main_window.redirect_to_aggiorna_dati(targa, cleaned_stato)
                    except Exception as redirect_error:
                        print(f"Error during redirection: {str(redirect_error)}")
                        QMessageBox.warning(self, "Errore Redirezione", 
                                         f"Errore durante la redirezione: {str(redirect_error)}")
                else:
                    QMessageBox.information(self, "No Parent Method", "Cannot redirect. No main_window found.")
                return
            
            # Special handling for state 04 (Iniziare Carr.)
            elif stato and ("04" in stato or "Iniziare Carr" in stato):
                print(f"Special handling for Iniziare Carr. state: {stato}")
                
                # Use consistent formatting for the state
                cleaned_stato = "04 Iniziare Carr."
                
                # Make sure stato is properly formatted for redirection
                if self.user_role == 'direzione':
                    self.show_vehicle_info_dialog(targa, cleaned_stato)
                elif self.main_window is not None:
                    try:
                        print(f"Redirecting to aggiorna_dati with targa: {targa}, stato: {cleaned_stato}")
                        self.main_window.redirect_to_aggiorna_dati(targa, cleaned_stato)
                    except Exception as redirect_error:
                        print(f"Error during redirection: {str(redirect_error)}")
                        QMessageBox.warning(self, "Errore Redirezione", 
                                         f"Errore durante la redirezione: {str(redirect_error)}")
                else:
                    QMessageBox.information(self, "No Parent Method", "Cannot redirect. No main_window found.")
                return
            
            # Special handling for state 03 (Attesa Autoriz.)
            elif stato and ("03" in stato or "Attesa Autoriz" in stato or "Attesa Autorizz" in stato or "attesa autorizzazione" in stato.lower()):
                print(f"Special handling for Attesa Autoriz. state: {stato}")
                
                # Use consistent formatting for the state - with two z's as requested
                cleaned_stato = "03 Attesa Autorizz."
                
                # Make sure stato is properly formatted for redirection
                if self.user_role == 'direzione':
                    self.show_vehicle_info_dialog(targa, cleaned_stato)
                elif self.main_window is not None:
                    try:
                        print(f"Redirecting to aggiorna_dati with targa: {targa}, stato: {cleaned_stato}")
                        self.main_window.redirect_to_aggiorna_dati(targa, cleaned_stato)
                    except Exception as redirect_error:
                        print(f"Error during redirection: {str(redirect_error)}")
                        QMessageBox.warning(self, "Errore Redirezione", 
                                         f"Errore durante la redirezione: {str(redirect_error)}")
                else:
                    QMessageBox.information(self, "No Parent Method", "Cannot redirect. No main_window found.")
                return
            
            # Normal handling for other states
            if self.user_role == 'direzione':
                self.show_vehicle_info_dialog(targa, stato)
            elif self.main_window is not None:
                self.main_window.redirect_to_aggiorna_dati(targa, stato)
            else:
                QMessageBox.information(self, "No Parent Method", "Cannot redirect. No main_window found.")
                
        except Exception as e:
            print(f"Error processing double click: {str(e)}\nDisplay text was: {display_text}")
            QMessageBox.warning(self, "Errore", f"Errore nel processare il click: {str(e)}")
    
    def show_vehicle_info_dialog(self, targa, stato):
        """Show a read-only dialog with vehicle information for direzione role"""
        try:
            with self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                cursor.execute("""
                    SELECT id, flotta, modello, entrata, data_incarico, ditta,
                           stato, note, prev_uscita, data_consegnata,
                           attesa_ricambi_first, attesa_ricambi_recent, ricambi_ricevuti,
                           telaio, km, provenienza, incarico_filiale, venduta,
                           inizio_mecc, fine_mecc, inizio_carr, fine_carr,
                           data_autorizzazione, data_pronta, data_attesa_perizia,
                           data_attesa_autorizzazione, data_iniziare_carr, data_iniziare_mecc
                    FROM dati
                    WHERE targa = %s
                    ORDER BY id DESC
                    LIMIT 1
                """, (targa,))
                
                record = cursor.fetchone()
                
                if record:
                    # Create enhanced dialog with photos and downtime calculation
                    dialog = QDialog(self)
                    dialog.setWindowTitle(f"Informazioni Veicolo - {targa}")
                    dialog.setMinimumWidth(800)
                    dialog.setMinimumHeight(600)
                    
                    # Set dialog stylesheet for better readability
                    dialog.setStyleSheet("""
                        QDialog {
                            background-color: white;
                            color: #333333;
                        }
                        QLabel {
                            color: #333333;
                            font-size: 10pt;
                            padding: 2px;
                        }
                        QPushButton {
                            background-color: #4a90e2;
                            color: white;
                            border: none;
                            border-radius: 4px;
                            padding: 6px 12px;
                            font-weight: bold;
                            min-width: 80px;
                        }
                        QPushButton:hover {
                            background-color: #3a80d2;
                        }
                        QPushButton:pressed {
                            background-color: #2a70c2;
                        }
                        QScrollArea {
                            border: 1px solid #cccccc;
                            background-color: #f9f9f9;
                        }
                        QListWidget {
                            background-color: white;
                            border: 1px solid #cccccc;
                            border-radius: 4px;
                        }
                    """)
                    
                    # Main layout
                    main_layout = QHBoxLayout()
                    
                    # Left side - Vehicle information
                    left_layout = QVBoxLayout()
                    left_widget = QWidget()
                    left_widget.setLayout(left_layout)
                    left_widget.setMinimumWidth(400)
                    
                    # Header
                    header_label = QLabel(f"Veicolo: {targa}")
                    header_label.setStyleSheet("""
                        font-size: 14pt;
                        font-weight: bold;
                        color: #333333;
                        border-bottom: 1px solid #cccccc;
                        padding-bottom: 8px;
                        margin-bottom: 10px;
                    """)
                    left_layout.addWidget(header_label)
                    
                    # Calculate downtime if data_autorizzazione exists
                    downtime_info = ""
                    if record['data_autorizzazione']:
                        try:
                            from datetime import datetime
                            auth_date = datetime.strptime(record['data_autorizzazione'], '%d/%m/%Y')
                            
                            if record['data_pronta']:
                                end_date = datetime.strptime(record['data_pronta'], '%d/%m/%Y')
                                downtime_label = "Downtime (Autorizzazione → Pronta)"
                            else:
                                end_date = datetime.now()
                                downtime_label = "Downtime (Autorizzazione → Oggi)"
                            
                            # Calculate working days (excluding weekends)
                            working_days = 0
                            current_date = auth_date
                            while current_date <= end_date:
                                if current_date.weekday() < 5:  # Monday=0, Friday=4
                                    working_days += 1
                                current_date += timedelta(days=1)
                            
                            downtime_info = f"{downtime_label}: {working_days} giorni lavorativi"
                            
                            # Add downtime info with highlighting
                            downtime_widget = QLabel(downtime_info)
                            downtime_widget.setStyleSheet("""
                                font-size: 12pt;
                                font-weight: bold;
                                color: #d9534f;
                                background-color: #f9f2f4;
                                border: 1px solid #ebcccc;
                                border-radius: 4px;
                                padding: 8px;
                                margin-bottom: 10px;
                            """)
                            left_layout.addWidget(downtime_widget)
                        except Exception as e:
                            print(f"Error calculating downtime: {e}")
                    
                    # Create scroll area for the form
                    scroll_area = QScrollArea()
                    scroll_widget = QWidget()
                    form = QFormLayout()
                    form.setVerticalSpacing(8)
                    form.setHorizontalSpacing(15)
                    
                    # Enhanced fields list with more date information
                    fields = [
                        ('Targa', targa),
                        ('Flotta', record['flotta']),
                        ('Modello', record['modello']),
                        ('Stato', record['stato']),
                        ('Data Entrata', record['entrata']),
                        ('Data Incarico', record['data_incarico']),
                        ('Data Autorizzazione', record['data_autorizzazione']),
                        ('Data Attesa Perizia', record['data_attesa_perizia']),
                        ('Data Attesa Autorizzazione', record['data_attesa_autorizzazione']),
                        ('Data Iniziare Carrozzeria', record['data_iniziare_carr']),
                        ('Data Iniziare Meccanica', record['data_iniziare_mecc']),
                        ('Inizio Meccanica', record['inizio_mecc']),
                        ('Fine Meccanica', record['fine_mecc']),
                        ('Inizio Carrozzeria', record['inizio_carr']),
                        ('Fine Carrozzeria', record['fine_carr']),
                        ('Data Pronta', record['data_pronta']),
                        ('Ditta', record['ditta']),
                        ('Note', record['note']),
                        ('Previsione Uscita', record['prev_uscita']),
                        ('Data Consegna', record['data_consegnata']),
                        ('Prima Attesa Ricambi', record['attesa_ricambi_first']),
                        ('Ultima Attesa Ricambi', record['attesa_ricambi_recent']),
                        ('Ricambi Ricevuti', record['ricambi_ricevuti']),
                        ('Telaio', record['telaio']),
                        ('KM', record['km']),
                        ('Provenienza', record['provenienza']),
                        ('Incarico Filiale', record['incarico_filiale']),
                        ('Venduta', 'Sì' if record['venduta'] else 'No')
                    ]
                    
                    for label, value in fields:
                        if value:  # Only show non-empty fields
                            label_widget = QLabel(label + ":")
                            label_widget.setStyleSheet("""
                                font-weight: bold;
                                color: #333333;
                                padding-right: 10px;
                            """)
                            value_widget = QLabel(str(value))
                            value_widget.setTextInteractionFlags(Qt.TextSelectableByMouse)
                            value_widget.setStyleSheet("color: #333333;")
                            form.addRow(label_widget, value_widget)
                    
                    scroll_widget.setLayout(form)
                    scroll_area.setWidget(scroll_widget)
                    scroll_area.setWidgetResizable(True)
                    left_layout.addWidget(scroll_area)
                    
                    # Right side - Photos
                    right_layout = QVBoxLayout()
                    right_widget = QWidget()
                    right_widget.setLayout(right_layout)
                    right_widget.setMinimumWidth(350)
                    
                    # Photo header
                    photo_header = QLabel("Foto")
                    photo_header.setStyleSheet("""
                        font-size: 12pt;
                        font-weight: bold;
                        color: #333333;
                        border-bottom: 1px solid #cccccc;
                        padding-bottom: 8px;
                        margin-bottom: 10px;
                    """)
                    right_layout.addWidget(photo_header)
                    
                    # Load and display photos
                    photo_widget = self.create_photo_widget(record['id'])
                    right_layout.addWidget(photo_widget)
                    
                    # Add both sides to main layout
                    main_layout.addWidget(left_widget, 1)
                    main_layout.addWidget(right_widget, 1)
                    
                    # Button layout
                    button_layout = QHBoxLayout()
                    close_button = QPushButton("Chiudi")
                    close_button.clicked.connect(dialog.accept)
                    close_button.setFixedWidth(100)
                    
                    button_layout.addStretch()
                    button_layout.addWidget(close_button)
                    button_layout.addStretch()
                    
                    # Final layout assembly
                    dialog_layout = QVBoxLayout()
                    dialog_layout.addLayout(main_layout, 1)
                    
                    # Add separator line
                    line = QFrame()
                    line.setFrameShape(QFrame.HLine)
                    line.setFrameShadow(QFrame.Sunken)
                    line.setStyleSheet("background-color: #cccccc; margin: 10px 0;")
                    dialog_layout.addWidget(line)
                    
                    dialog_layout.addLayout(button_layout)
                    
                    dialog.setLayout(dialog_layout)
                    dialog.exec_()
                else:
                    QMessageBox.warning(self, "Record Non Trovato", 
                                     f"Nessuna informazione trovata per la targa {targa}")
                    
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Errore nel recupero delle informazioni: {str(e)}")
    
    def create_photo_widget(self, record_id):
        """Create a widget to display photos for the given record"""
        try:
            from PyQt5.QtWidgets import QListWidget, QListWidgetItem, QScrollArea
            from PyQt5.QtGui import QPixmap, QIcon
            from PyQt5.QtCore import QSize
            import io
            
            # Create scroll area for photos
            scroll_area = QScrollArea()
            scroll_area.setWidgetResizable(True)
            
            # Create list widget for photos
            photo_list = QListWidget()
            photo_list.setViewMode(QListWidget.IconMode)
            photo_list.setResizeMode(QListWidget.Adjust)
            photo_list.setMovement(QListWidget.Static)
            photo_list.setWrapping(True)
            photo_list.setSpacing(5)
            photo_list.setIconSize(QSize(120, 120))
            photo_list.setGridSize(QSize(130, 130))
            
            # Fetch photos for this record
            with self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                cursor.execute("""
                    SELECT filename, photo_data, mime_type, photo_path
                    FROM photos 
                    WHERE record_id = %s
                    ORDER BY id
                """, (record_id,))
                
                photos = cursor.fetchall()
                
                if photos:
                    for idx, photo in enumerate(photos):
                        try:
                            # Create list item
                            item = QListWidgetItem()
                            
                            # Try to create pixmap from binary data first
                            if photo['photo_data']:
                                try:
                                    # Handle memoryview if present
                                    if isinstance(photo['photo_data'], memoryview):
                                        photo_bytes = photo['photo_data'].tobytes()
                                    else:
                                        photo_bytes = photo['photo_data']
                                    
                                    pixmap = QPixmap()
                                    pixmap.loadFromData(photo_bytes)
                                    
                                    if not pixmap.isNull():
                                        # Scale pixmap to fit icon size while maintaining aspect ratio
                                        scaled_pixmap = pixmap.scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                                        item.setIcon(QIcon(scaled_pixmap))
                                    
                                except Exception as e:
                                    print(f"Error loading photo from binary data: {e}")
                            
                            # If binary data failed, try loading from file path
                            if photo['photo_path'] and (not photo['photo_data'] or item.icon().isNull()):
                                try:
                                    photo_path = photo['photo_path'].replace('\\', '/')
                                    if os.path.exists(photo_path):
                                        pixmap = QPixmap(photo_path)
                                        if not pixmap.isNull():
                                            scaled_pixmap = pixmap.scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                                            item.setIcon(QIcon(scaled_pixmap))
                                except Exception as e:
                                    print(f"Error loading photo from file path: {e}")
                            
                            # Set item text and tooltip
                            filename = photo['filename'] if photo['filename'] else f"Foto {idx + 1}"
                            item.setText(filename)
                            item.setToolTip(filename)
                            
                            # If still no icon, set a placeholder
                            if item.icon().isNull():
                                item.setText(f"Foto non disponibile\n{filename}")
                                
                            photo_list.addItem(item)
                            
                        except Exception as e:
                            print(f"Error processing photo {idx}: {e}")
                            # Add error item
                            error_item = QListWidgetItem(f"Errore foto {idx + 1}")
                            photo_list.addItem(error_item)
                else:
                    # No photos found
                    no_photo_item = QListWidgetItem("Nessuna foto disponibile")
                    no_photo_item.setTextAlignment(Qt.AlignCenter)
                    photo_list.addItem(no_photo_item)
            
            # Add double-click handler for enhanced photo viewer
            def show_full_size_photo(item):
                try:
                    if not item.icon().isNull():
                        # Get the current photo index
                        current_index = photo_list.row(item)
                        self.show_photo_gallery(record_id, current_index)
                        
                except Exception as e:
                    print(f"Error showing full size photo: {e}")
            
            photo_list.itemDoubleClicked.connect(show_full_size_photo)
            
            return photo_list
            
        except Exception as e:
            print(f"Error creating photo widget: {e}")
            # Return a simple label with error message
            error_label = QLabel(f"Errore nel caricamento foto: {str(e)}")
            error_label.setAlignment(Qt.AlignCenter)
            return error_label
    
    def show_photo_gallery(self, record_id, start_index=0):
        """Show an enhanced photo gallery with navigation for all photos of the record"""
        try:
            from PyQt5.QtWidgets import QScrollArea
            from PyQt5.QtGui import QPixmap
            from PyQt5.QtCore import QSize
            
            # Fetch all photos for this record
            with self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                cursor.execute("""
                    SELECT filename, photo_data, mime_type, photo_path
                    FROM photos 
                    WHERE record_id = %s
                    ORDER BY id
                """, (record_id,))
                
                photos = cursor.fetchall()
                
                if not photos:
                    QMessageBox.information(self, "Foto", "Nessuna foto disponibile per questo veicolo.")
                    return
                
                # Create photo gallery dialog
                gallery_dialog = QDialog(self)
                gallery_dialog.setWindowTitle(f"Galleria Foto - Record ID: {record_id}")
                gallery_dialog.setMinimumSize(900, 700)
                gallery_dialog.resize(1000, 800)
                
                # Dialog stylesheet
                gallery_dialog.setStyleSheet("""
                    QDialog {
                        background-color: #f0f0f0;
                    }
                    QPushButton {
                        background-color: #4a90e2;
                        color: white;
                        border: none;
                        border-radius: 6px;
                        padding: 8px 16px;
                        font-weight: bold;
                        font-size: 11pt;
                    }
                    QPushButton:hover {
                        background-color: #3a80d2;
                    }
                    QPushButton:pressed {
                        background-color: #2a70c2;
                    }
                    QPushButton:disabled {
                        background-color: #cccccc;
                        color: #888888;
                    }
                    QLabel {
                        color: #333333;
                        font-size: 11pt;
                    }
                """)
                
                # Main layout
                main_layout = QVBoxLayout()
                
                # Header with photo counter
                header_layout = QHBoxLayout()
                self.photo_counter = QLabel()
                self.photo_counter.setStyleSheet("""
                    font-size: 14pt;
                    font-weight: bold;
                    color: #333333;
                    padding: 10px;
                """)
                header_layout.addWidget(self.photo_counter)
                header_layout.addStretch()
                main_layout.addLayout(header_layout)
                
                # Photo display area with scroll
                photo_scroll = QScrollArea()
                photo_scroll.setWidgetResizable(True)
                photo_scroll.setAlignment(Qt.AlignCenter)
                photo_scroll.setStyleSheet("""
                    QScrollArea {
                        background-color: white;
                        border: 2px solid #cccccc;
                        border-radius: 8px;
                    }
                """)
                
                self.photo_label = QLabel()
                self.photo_label.setAlignment(Qt.AlignCenter)
                self.photo_label.setStyleSheet("""
                    QLabel {
                        background-color: white;
                        border: none;
                        padding: 20px;
                    }
                """)
                self.photo_label.setMinimumSize(600, 400)
                photo_scroll.setWidget(self.photo_label)
                main_layout.addWidget(photo_scroll, 1)
                
                # Navigation controls
                nav_layout = QHBoxLayout()
                
                self.prev_btn = QPushButton("◀ Precedente")
                self.prev_btn.setMinimumWidth(120)
                
                # Photo info label
                self.photo_info = QLabel()
                self.photo_info.setAlignment(Qt.AlignCenter)
                self.photo_info.setStyleSheet("""
                    font-size: 12pt;
                    color: #555555;
                    padding: 5px;
                """)
                
                self.next_btn = QPushButton("Successiva ▶")
                self.next_btn.setMinimumWidth(120)
                
                nav_layout.addWidget(self.prev_btn)
                nav_layout.addStretch()
                nav_layout.addWidget(self.photo_info)
                nav_layout.addStretch()
                nav_layout.addWidget(self.next_btn)
                main_layout.addLayout(nav_layout)
                
                # Control buttons
                control_layout = QHBoxLayout()
                
                # Zoom controls
                zoom_out_btn = QPushButton("Zoom -")
                zoom_fit_btn = QPushButton("Adatta")
                zoom_in_btn = QPushButton("Zoom +")
                
                close_btn = QPushButton("Chiudi")
                close_btn.setMinimumWidth(100)
                
                control_layout.addWidget(zoom_out_btn)
                control_layout.addWidget(zoom_fit_btn)
                control_layout.addWidget(zoom_in_btn)
                control_layout.addStretch()
                control_layout.addWidget(close_btn)
                main_layout.addLayout(control_layout)
                
                gallery_dialog.setLayout(main_layout)
                
                # Photo gallery state
                self.current_photo_index = max(0, min(start_index, len(photos) - 1))
                self.gallery_photos = photos
                self.current_pixmap = None
                self.zoom_factor = 1.0
                
                # Navigation functions
                def show_photo(index):
                    try:
                        if 0 <= index < len(self.gallery_photos):
                            photo = self.gallery_photos[index]
                            self.current_photo_index = index
                            
                            # Update counter
                            self.photo_counter.setText(f"Foto {index + 1} di {len(self.gallery_photos)}")
                            
                            # Load photo
                            pixmap = None
                            
                            # Try loading from binary data first
                            if photo['photo_data']:
                                try:
                                    if isinstance(photo['photo_data'], memoryview):
                                        photo_bytes = photo['photo_data'].tobytes()
                                    else:
                                        photo_bytes = photo['photo_data']
                                    
                                    pixmap = QPixmap()
                                    pixmap.loadFromData(photo_bytes)
                                    
                                except Exception as e:
                                    print(f"Error loading photo from binary data: {e}")
                            
                            # Try loading from file path if binary failed
                            if not pixmap or pixmap.isNull():
                                if photo['photo_path']:
                                    try:
                                        photo_path = photo['photo_path'].replace('\\', '/')
                                        if os.path.exists(photo_path):
                                            pixmap = QPixmap(photo_path)
                                    except Exception as e:
                                        print(f"Error loading photo from file: {e}")
                            
                            if pixmap and not pixmap.isNull():
                                self.current_pixmap = pixmap
                                # Start with fit-to-window zoom
                                fit_to_window()
                                
                                # Update photo info
                                filename = photo['filename'] if photo['filename'] else f"foto_{index + 1}.jpg"
                                size_text = f"{pixmap.width()}x{pixmap.height()}"
                                self.photo_info.setText(f"{filename} • {size_text}")
                            else:
                                self.photo_label.setText("Impossibile caricare l'immagine")
                                self.photo_info.setText("Errore nel caricamento")
                            
                            # Update navigation buttons
                            self.prev_btn.setEnabled(index > 0)
                            self.next_btn.setEnabled(index < len(self.gallery_photos) - 1)
                    
                    except Exception as e:
                        print(f"Error showing photo: {e}")
                        self.photo_label.setText(f"Errore: {e}")
                
                def next_photo():
                    if self.current_photo_index < len(self.gallery_photos) - 1:
                        show_photo(self.current_photo_index + 1)
                
                def prev_photo():
                    if self.current_photo_index > 0:
                        show_photo(self.current_photo_index - 1)
                
                def zoom_in():
                    if self.current_pixmap:
                        self.zoom_factor = min(self.zoom_factor * 1.2, 5.0)
                        update_zoom()
                
                def zoom_out():
                    if self.current_pixmap:
                        self.zoom_factor = max(self.zoom_factor / 1.2, 0.1)
                        update_zoom()
                
                def fit_to_window():
                    if self.current_pixmap:
                        # Calculate zoom to fit in scroll area
                        scroll_size = photo_scroll.size()
                        pixmap_size = self.current_pixmap.size()
                        
                        # Account for scrollbars and padding
                        available_width = scroll_size.width() - 50
                        available_height = scroll_size.height() - 50
                        
                        width_ratio = available_width / pixmap_size.width()
                        height_ratio = available_height / pixmap_size.height()
                        
                        self.zoom_factor = min(width_ratio, height_ratio, 1.0)
                        update_zoom()
                
                def update_zoom():
                    if self.current_pixmap:
                        scaled_size = self.current_pixmap.size() * self.zoom_factor
                        scaled_pixmap = self.current_pixmap.scaled(
                            scaled_size, Qt.KeepAspectRatio, Qt.SmoothTransformation
                        )
                        self.photo_label.setPixmap(scaled_pixmap)
                        self.photo_label.resize(scaled_pixmap.size())
                
                # Connect buttons
                self.prev_btn.clicked.connect(prev_photo)
                self.next_btn.clicked.connect(next_photo)
                zoom_in_btn.clicked.connect(zoom_in)
                zoom_out_btn.clicked.connect(zoom_out)
                zoom_fit_btn.clicked.connect(fit_to_window)
                close_btn.clicked.connect(gallery_dialog.accept)
                
                # Keyboard navigation
                def keyPressEvent(event):
                    from PyQt5.QtCore import Qt
                    if event.key() == Qt.Key_Left or event.key() == Qt.Key_A:
                        prev_photo()
                    elif event.key() == Qt.Key_Right or event.key() == Qt.Key_D:
                        next_photo()
                    elif event.key() == Qt.Key_Plus or event.key() == Qt.Key_Equal:
                        zoom_in()
                    elif event.key() == Qt.Key_Minus:
                        zoom_out()
                    elif event.key() == Qt.Key_F or event.key() == Qt.Key_0:
                        fit_to_window()
                    elif event.key() == Qt.Key_Escape:
                        gallery_dialog.accept()
                    else:
                        QDialog.keyPressEvent(gallery_dialog, event)
                
                gallery_dialog.keyPressEvent = keyPressEvent
                
                # Show initial photo
                show_photo(self.current_photo_index)
                
                # Show dialog
                gallery_dialog.exec_()
                
        except Exception as e:
            print(f"Error in show_photo_gallery: {e}")
            QMessageBox.critical(self, "Errore", f"Errore nella visualizzazione della galleria foto: {str(e)}")
    
    def is_special_state(self, stato, header):
        """Check if a state is one of the special states with fixed colors"""
        header_lower = header.lower()
        return (("pronta" in stato or header_lower == "pronta") or 
                ("consegnata" in stato or header_lower == "consegnata") or 
                ("riconsegnata da stock" in stato or header_lower == "riconsegnata da stock") or 
                ("non autorizzata" in stato or header_lower == "non autorizzata")) 
    
    def export_to_excel(self):
        """Export currently filtered and visible data to Excel"""
        try:
            self.ensure_connection()
            
            # Get the search filter text
            search_filter = self.search_flotta.text().strip() if self.search_flotta.text().strip() else "All_Vehicles"
            formatted_datetime = datetime.now().strftime('%d-%m-%Y %H-%M')
            default_filename = f"{search_filter} {formatted_datetime}.xlsx"
            
            # Ask user where to save the file
            options = QFileDialog.Options()
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Save Excel File",
                default_filename,
                "Excel Files (*.xlsx);;All Files (*)",
                options=options
            )
            if not file_path:
                return
            
            # Get the model from the table view
            model = self.table_view.model()
            if not model:
                QMessageBox.information(self, "Nessun Dato", "Nessun dato disponibile per l'esportazione.")
                return
            
            # Get headers from the table model
            column_count = model.columnCount()
            row_count = model.rowCount()
            
            if column_count == 0:
                QMessageBox.information(self, "Nessun Dato", "Nessun dato disponibile per l'esportazione.")
                return
            
            # Extract headers and data from the model
            headers = []
            for col in range(column_count):
                header_item = model.headerData(col, Qt.Horizontal, Qt.DisplayRole)
                headers.append(str(header_item) if header_item else f"Colonna {col + 1}")
            
            # Extract data considering search filter
            visible_data = {header: [] for header in headers}
            total_vehicles = 0
            
            # Apply search filter if it exists
            search_term = search_filter.upper() if search_filter != "All_Vehicles" else None
            
            for col in range(column_count):
                header = headers[col]
                for row in range(row_count):
                    item = model.item(row, col)
                    if item and item.text().strip():
                        cell_text = item.text().strip()
                        
                        # Extract just the targa part (before " - ") for clean export
                        # Remove the days count to show only the license plate
                        clean_targa = cell_text.split(" - ")[0] if " - " in cell_text else cell_text
                        
                        # Apply search filter if exists
                        include_cell = True
                        if search_term:
                            # Check if this cell matches the search term
                            # Use the clean targa for filtering
                            targa_part = clean_targa
                            
                            # Query database to get flotta for this targa
                            try:
                                with self.conn.cursor() as cursor:
                                    cursor.execute("""
                                        SELECT flotta FROM dati 
                                        WHERE targa = %s 
                                        ORDER BY id DESC LIMIT 1
                                    """, (targa_part,))
                                    result = cursor.fetchone()
                                    flotta = result[0] if result else ""
                                    
                                    # Check if search term matches targa or flotta
                                    include_cell = (search_term in targa_part.upper() or 
                                                  (flotta and search_term in flotta.upper()))
                            except Exception as e:
                                print(f"Error checking search filter for {targa_part}: {e}")
                                # If there's an error, include the cell by default
                                include_cell = True
                        
                        if include_cell:
                            # Add the clean targa (without days) to the export data
                            visible_data[header].append(clean_targa)
            
            # Count total vehicles
            total_vehicles = sum(len(data) for data in visible_data.values())
            
            # Check if we have any data to export after filtering
            if total_vehicles == 0:
                QMessageBox.information(self, "Nessun Dato", 
                                      f"Nessun dato disponibile per l'esportazione con il filtro '{search_filter}'.")
                return
            
            # Get today's date for the title
            today_date = datetime.now()
            
            # Find the maximum number of rows needed
            max_rows = max(len(data) for data in visible_data.values()) if visible_data else 0
            
            # Pad shorter columns with empty strings
            for header in visible_data:
                while len(visible_data[header]) < max_rows:
                    visible_data[header].append("")
            
            # Create DataFrame for Excel export
            df = pd.DataFrame(visible_data)
            
            # Export to Excel with formatting
            with pd.ExcelWriter(file_path, engine='xlsxwriter') as writer:
                df.to_excel(writer, sheet_name='Stato Lavorazioni', startrow=4, index=False, header=False)
                workbook = writer.book
                worksheet = writer.sheets['Stato Lavorazioni']
                
                # Define formats
                title_format = workbook.add_format({
                    'bold': True, 
                    'font_size': 14, 
                    'align': 'center', 
                    'valign': 'vcenter', 
                    'border': 1,
                    'bg_color': '#E8E8E8'
                })
                
                header_format = workbook.add_format({
                    'bold': True, 
                    'align': 'center', 
                    'valign': 'vcenter', 
                    'border': 1,
                    'bg_color': '#D9D9D9',
                    'font_size': 11
                })
                
                cell_format = workbook.add_format({
                    'border': 1,
                    'align': 'center',
                    'valign': 'vcenter',
                    'font_size': 10
                })
                
                count_format = workbook.add_format({
                    'bold': True, 
                    'border': 1, 
                    'align': 'center',
                    'valign': 'vcenter',
                    'bg_color': '#F0F0F0'
                })
                
                # Add title
                if len(visible_data) > 0:
                    last_col_index = len(visible_data) - 1
                    last_col_letter = xlsxwriter.utility.xl_col_to_name(last_col_index)
                    worksheet.merge_range(
                        f'A2:{last_col_letter}2',
                        f'Stato Lavorazioni - Filtro: {search_filter} | Generato: {today_date.strftime("%d/%m/%Y Ore %H:%M")}',
                        title_format
                    )
                
                # Write headers
                for i, header in enumerate(visible_data.keys()):
                    worksheet.write(4, i, header, header_format)
                
                # Write data
                for row in range(max_rows):
                    for col, header in enumerate(visible_data.keys()):
                        cell_value = visible_data[header][row] if row < len(visible_data[header]) else ""
                        worksheet.write(row + 5, col, cell_value, cell_format)
                
                # Add column counts
                for i, header in enumerate(visible_data.keys()):
                    count = len([x for x in visible_data[header] if x.strip()])
                    worksheet.write(max_rows + 5, i, count, count_format)
                
                # Add total
                worksheet.write(max_rows + 6, 0, 'Totale Veicoli:', count_format)
                worksheet.write(max_rows + 6, 1, total_vehicles, count_format)
                
                # Add export info
                worksheet.write(max_rows + 8, 0, f'Esportato da: {getattr(self.main_window, "logged_in_user", "Sistema")}', cell_format)
                worksheet.write(max_rows + 9, 0, f'Data Esportazione: {today_date.strftime("%d/%m/%Y %H:%M:%S")}', cell_format)
                
                # Auto-fit column widths
                for i, header in enumerate(visible_data.keys()):
                    # Set width based on header length and content
                    max_width = max(len(header), 15)
                    worksheet.set_column(i, i, max_width)
            
            # Log the export activity
            try:
                if hasattr(self, 'main_window') and hasattr(self.main_window, 'logged_in_user'):
                    try:
                        from config_tab import add_log_entry
                        add_log_entry(
                            self.conn, 
                            self.main_window.logged_in_user, 
                            "Excel Export", 
                            f"Esportati {total_vehicles} veicoli da Stato Lavorazioni. Filtro: {search_filter}"
                        )
                    except ImportError:
                        print("Could not import add_log_entry function for logging")
            except Exception as e:
                print(f"Failed to log export activity: {e}")
                
            QMessageBox.information(self, "Esportazione Completata", 
                                  f"Dati esportati con successo in {file_path}\n"
                                  f"Totale veicoli esportati: {total_vehicles}")
        
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "Errore Esportazione", 
                               f"Si è verificato un errore durante l'esportazione:\n{str(e)}")
    
    def get_records(self, header, current_date=None):
        """Get records for a specific state"""
        matching_records = []
        
        # Special handling for "In Carr." display states
        if "In Carr." in header:
            # Extract the company name from the header
            company = None
            if "B2B" in header:
                company = "B2B"
            elif "HPSV" in header:
                company = "HPSV"
            elif "PIBO" in header:
                company = "PIBO"
            elif "ENTERPRISE" in header:
                company = "ENTERPRISE"
            elif "REDCAR" in header:
                company = "REDCAR"
            elif "B2C" in header:
                company = "B2C"
                
            if company:
                # Query for records with the specified ditta
                try:
                    with self.conn:
                        cursor = self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
                        query = '''
                            SELECT targa, flotta, stato, ditta, data_incarico, entrata, inizio_carr
                            FROM dati
                            WHERE LOWER(stato) LIKE %s
                        '''
                        params = ['%lavorazione carr%']
                        
                        # Add company-specific matching conditions
                        if company == "B2B":
                            query += " AND (UPPER(ditta) LIKE %s OR ditta = %s)"
                            params.extend(['%B2B%', '1'])
                        elif company == "HPSV":
                            query += " AND (UPPER(ditta) LIKE %s OR UPPER(ditta) LIKE %s OR ditta = %s)"
                            params.extend(['%HPS%', '%HPSV%', '2'])
                        elif company == "PIBO":
                            query += " AND (UPPER(ditta) LIKE %s OR ditta = %s)"
                            params.extend(['%PIBO%', '3'])
                        elif company == "ENTERPRISE":
                            query += " AND (UPPER(ditta) LIKE %s OR UPPER(ditta) LIKE %s OR ditta = %s)"
                            params.extend(['%ENTERPRISE%', '%INTER%', '4'])
                        elif company == "REDCAR":
                            query += " AND (UPPER(ditta) LIKE %s OR UPPER(ditta) LIKE %s OR ditta = %s)"
                            params.extend(['%REDCAR%', '%RED CAR%', '5'])
                        elif company == "B2C":
                            query += " AND (UPPER(ditta) LIKE %s OR ditta = %s)"
                            params.extend(['%B2C%', '6'])
                        
                        cursor.execute(query, params)
                        rows = cursor.fetchall()
                        
                        for row in rows:
                            targa = row['targa']
                            flotta = row['flotta']
                            stato = row['stato']
                            ditta = row['ditta']
                            data_incarico = row['data_incarico']
                            inizio_carr = row['inizio_carr']
                            
                            # For display, we want to show "Lavorazione Carr." with the ditta
                            display_stato = f"Lavorazione Carr. {ditta}" if ditta else "Lavorazione Carr."
                            matching_records.append((targa, flotta, display_stato, data_incarico, inizio_carr))
                except Exception as e:
                    print(f"Error getting records for {header}: {e}")
                return matching_records
            
        # For all other states, use the state mapping
        for search_term, terms in self.state_mapping.items():
            # Remove numbers from the header for matching
            header_text = ''.join([c for c in header.lower() if not (c.isdigit() or c == '.')])
            header_text = header_text.strip()
            
            if header_text in search_term.lower().replace("0", "").replace("1", "").replace("2", "").strip():
                try:
                    with self.conn:
                        cursor = self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
                        
                        # Build query conditions for matching this state
                        conditions = []
                        params = []
                        
                        for term in terms:
                            # Remove numbers for matching against database
                            term_without_numbers = ''.join([c for c in term.lower() if not (c.isdigit() or c == '.')])
                            term_without_numbers = term_without_numbers.strip()
                            conditions.append("LOWER(stato) LIKE %s")
                            params.append(f"%{term_without_numbers}%")
                        
                        query_condition = " OR ".join(conditions)
                        
                        # Special date handling for today-only states
                        if header in self.today_only_states and current_date:
                            if "22" in header or "pronta oggi" in header.lower():
                                date_condition = "AND DATE(data_pronta) = %s"
                            elif "23" in header or "pronta da riconsegnare" in header.lower():
                                date_condition = "AND DATE(data_pronta_da_riconsegnare) = %s"
                            elif "24" in header or "riconsegnata lavorata" in header.lower():
                                date_condition = "AND DATE(data_consegnata) = %s"
                            elif "25" in header or "riconsegnata da stock" in header.lower():
                                date_condition = "AND DATE(data_riconsegnata_da_stock) = %s"
                            elif "26" in header or "non autorizzata" in header.lower():
                                date_condition = "AND DATE(data_non_autorizzata) = %s"
                            elif "27" in header or "gestione altri reparti" in header.lower():
                                date_condition = "AND DATE(data_gestione_altri_reparti) = %s"
                            else:
                                date_condition = "AND DATE(data_consegnata) = %s"
                            params.append(current_date.strftime('%Y-%m-%d'))
                        else:
                            date_condition = ""
                        
                        query = f'''
                            SELECT targa, flotta, stato, data_incarico, entrata, inizio_carr, inizio_mecc
                            FROM dati
                            WHERE ({query_condition}) {date_condition}
                        '''
                        
                        cursor.execute(query, params)
                        rows = cursor.fetchall()
                        
                        for row in rows:
                            targa = row['targa']
                            flotta = row['flotta']
                            stato = row['stato']
                            data_incarico = row['data_incarico']
                            
                            # Use the appropriate date for display
                            if "iniziare carr" in header.lower():
                                relevant_date = row['inizio_carr']
                            elif "iniziare mecc" in header.lower():
                                relevant_date = row['inizio_mecc']
                            else:
                                relevant_date = None
                                
                            matching_records.append((targa, flotta, stato, data_incarico, relevant_date))
                except Exception as e:
                    print(f"Error getting records for {header}: {e}")
                break
        
        return matching_records

    def setup_table_headers(self, headers):
        """Set up the table headers and clear the previous content"""
        # Create a model for the table
        model = QStandardItemModel()
        
        # Set the horizontal headers
        model.setHorizontalHeaderLabels(headers)
        
        # Set the model to the table view
        self.table_view.setModel(model)
        
        # Set column widths - use Stretch for equal sizing
        table_header = self.table_view.horizontalHeader()
        for col in range(len(headers)):
            table_header.setSectionResizeMode(col, QHeaderView.Stretch)
            
        # Set a header color based on state
        for col, header in enumerate(headers):
            color = self.get_color_for_header(header)
            if color:
                self.table_view.horizontalHeader().model().setData(
                    model.index(0, col, QModelIndex()),
                    QBrush(color),
                    Qt.BackgroundRole
                )
        
        return model

    def populate_table_cells(self, status_dict, headers, targa_entry_dates):
        """Populate the table cells with the vehicle data"""
        model = self.table_view.model()
        
        # Get today's date for color calculations
        today_date = datetime.now().date()
        
        # Process each column
        for col, header in enumerate(headers):
            vehicles = status_dict[header]
            
            # Sort vehicles by days since entry date (from data_entrata)
            sorted_vehicles = []
            for vehicle_data in vehicles:
                if len(vehicle_data) >= 5:  # We expect (targa, flotta, stato, data_incarico, row)
                    targa = vehicle_data[0]
                    entrata = targa_entry_dates.get(targa)
                    days = 0
                    
                    # Calculate days since entry
                    if entrata:
                        try:
                            entrata_date = datetime.strptime(entrata, '%d/%m/%Y').date()
                            days = self.calculate_working_days(entrata_date, today_date)
                        except (ValueError, TypeError):
                            pass
                            
                    # Add days as sorting key with the vehicle data
                    sorted_vehicles.append((days, vehicle_data))
            
            # Sort by days (descending - more days at top)
            sorted_vehicles.sort(reverse=True, key=lambda x: x[0])
            
            # Update the status_dict with sorted vehicles
            status_dict[header] = [v[1] for v in sorted_vehicles]
        
        # Find the maximum number of vehicles in any column
        max_rows = max((len(status_dict[header]) for header in headers), default=0)
        
        # Set the number of rows
        model.setRowCount(max_rows)
        
        # Fill the table with sorted vehicle data
        for col, header in enumerate(headers):
            vehicles = status_dict[header]
            
            for row, vehicle_data in enumerate(vehicles):
                if len(vehicle_data) >= 4:  # We expect at least (targa, flotta, stato, data_incarico)
                    if len(vehicle_data) >= 5:
                        targa, flotta, stato, data_incarico, row_data = vehicle_data[:5]
                    else:
                        # Backward compatibility: create empty row_data
                        targa, flotta, stato, data_incarico = vehicle_data[:4]
                        row_data = {}
                    
                    # Format the targa with working days instead of flotta
                    # Get relevant date for this record and column
                    entrata = targa_entry_dates.get(targa)
                    relevant_date = None
                    
                    # Use format_targa_with_*_days functions based on header
                    header_lower = header.lower()
                    header_num = header.split()[0] if " " in header else ""
                    
                    # Handle state 01 - In Stock Luxardo
                    if header_num == "01" or "in stock luxardo" in header_lower:
                        display_text = format_targa_with_days(targa, entrata, today_date)
                    # Handle state 02 - Attesa Perizia
                    elif "attesa perizia" in header_lower:
                        # Get data_attesa_perizia from row data
                        data_attesa_perizia = row_data.get('data_attesa_perizia')
                        display_text = format_targa_with_perizia_days(targa, data_attesa_perizia, today_date)
                    # Handle state 03 - Attesa Autorizzazione
                    elif header_num == "03" or "attesa autoriz" in header_lower or "attesa autorizzazione" in header_lower:
                        # Get data_attesa_autorizzazione from row data
                        data_attesa_autorizzazione = row_data.get('data_attesa_autorizzazione')
                        display_text = format_targa_with_autorizzazione_days(targa, data_attesa_autorizzazione, today_date)
                    # Handle state 04 - Iniziare Carr
                    elif "iniziare carr" in header_lower:
                        # Get data_iniziare_carr from row data
                        data_iniziare_carr = row_data.get('data_iniziare_carr')
                        display_text = format_targa_with_iniziare_carr_days(targa, data_iniziare_carr, today_date)
                    # Handle states 05-10 - In Carr with countdown
                    elif "in carr" in header_lower and header_num in ["05", "06", "07", "08", "09", "10"]:
                        # Get inizio_carr date for this record
                        inizio_carr = None
                        ditta_value = None
                        
                        # Get inizio_carr date from full record data
                        inizio_carr = row_data.get('inizio_carr')
                        ditta_value = row_data.get('ditta', '')
                        
                        # If no inizio_carr from record details, get it from db
                        if not inizio_carr:
                            try:
                                with self.conn.cursor() as cursor:
                                    cursor.execute("""
                                        SELECT inizio_carr, ditta FROM dati WHERE targa = %s 
                                        ORDER BY id DESC LIMIT 1
                                    """, (targa,))
                                    record = cursor.fetchone()
                                    if record:
                                        inizio_carr = record[0]
                                        ditta_value = record[1] or ''
                            except Exception as e:
                                print(f"Error fetching inizio_carr for {targa}: {e}")
                        
                        # Clean targa for states 06, 07, 09 to remove HPS, PIBO, RED
                        display_targa = targa
                        if header_num in ["06", "07", "09"]:
                            display_targa = clean_targa_text(targa)
                        
                        if inizio_carr:
                            try:
                                # Parse the inizio_carr date
                                inizio_carr_date = datetime.strptime(inizio_carr, '%d/%m/%Y').date()
                                # Calculate working days since inizio_carr
                                actual_days = self.calculate_working_days(inizio_carr_date, today_date)
                                
                                # If within 5-day window, show countdown
                                if actual_days <= 5:
                                    days_remaining = 5 - actual_days
                                    display_text = f"{display_targa} - {days_remaining}"
                                else:
                                    # After 5 days, show overtime with ditta
                                    days_over = actual_days - 5
                                    ditta_display = ditta_value if ditta_value else ""
                                    
                                    # Clean ditta_display for states 06, 07, 09 to remove HPS, PIBO, RED
                                    if header_num in ["06", "07", "09"]:
                                        ditta_display = clean_targa_text(ditta_display)
                                    
                                    display_text = f"{display_targa} - +{days_over} {ditta_display}"
                            except (ValueError, TypeError) as e:
                                print(f"Error formatting inizio_carr date for {targa}: {e}")
                                display_text = display_targa
                        else:
                            # If no inizio_carr date, just show cleaned targa
                            display_text = display_targa
                    # Handle Attesa Ricambi
                    elif "attesa ricambi" in header_lower:
                        # Get attesa_ricambi_first from row data
                        attesa_ricambi_first = row_data.get('attesa_ricambi_first')
                        display_text = format_targa_with_ricambi_days(targa, attesa_ricambi_first, today_date)
                    # Handle Collaudo Carr
                    elif "collaudo carr" in header_lower:
                        # Get data_collaudo_carr from row data
                        data_collaudo_carr = row_data.get('data_collaudo_carr')
                        display_text = format_targa_with_collaudo_carr_days(targa, data_collaudo_carr, today_date)
                    # Handle Iniziare Mecc
                    elif "iniziare mecc" in header_lower:
                        # Get data_iniziare_mecc from row data
                        data_iniziare_mecc = row_data.get('data_iniziare_mecc')
                        display_text = format_targa_with_iniziare_mecc_days(targa, data_iniziare_mecc, today_date)
                    # Handle state 14 - In Meccanica with countdown
                    elif "in meccanica" in header_lower or header_num == "14":
                        # Format with countdown (5,4,3,2,1,-1,-2,-3...)
                        if entrata:
                            try:
                                # Parse the entrata date
                                entrata_date = datetime.strptime(entrata, '%d/%m/%Y').date()
                                # Calculate working days
                                actual_days = self.calculate_working_days(entrata_date, today_date)
                                # Calculate countdown: start with 6, subtract actual days
                                countdown = 6 - actual_days
                                # Format with countdown
                                display_text = f"{targa} - {countdown}"
                            except (ValueError, TypeError):
                                # If date parsing fails, just show the targa
                                display_text = targa
                        else:
                            display_text = targa
                    # Handle Collaudo Mecc
                    elif "collaudo mecc" in header_lower:
                        # Get data_collaudo_mecc from row data
                        data_collaudo_mecc = row_data.get('data_collaudo_mecc')
                        display_text = format_targa_with_collaudo_mecc_days(targa, data_collaudo_mecc, today_date)
                    # Handle Lavorazione Cerchi / Rettifica Cerchi
                    elif "lavorazione cerchi" in header_lower or "rettifica cerchi" in header_lower:
                        display_text = format_targa_with_days(targa, entrata, today_date)
                    # Handle Casa Madre
                    elif "casa madre" in header_lower:
                        # Get data_casa_madre from row data
                        data_casa_madre = row_data.get('data_casa_madre')
                        display_text = format_targa_with_casa_madre_days(targa, data_casa_madre, today_date)
                    # Handle Lavaggio
                    elif "lavaggio" in header_lower:
                        # Get data_lavaggio from row data
                        data_lavaggio = row_data.get('data_lavaggio')
                        display_text = format_targa_with_lavaggio_days(targa, data_lavaggio, today_date)
                    # Handle Controllo Finale
                    elif "controllo finale" in header_lower:
                        # Get data_controllo_finale from row data
                        data_controllo_finale = row_data.get('data_controllo_finale')
                        display_text = format_targa_with_controllo_finale_days(targa, data_controllo_finale, today_date)
                    # Handle Photoshooting
                    elif "photoshooting" in header_lower:
                        # Get data_photoshooting from row data
                        data_photoshooting = row_data.get('data_photoshooting')
                        display_text = format_targa_with_photoshooting_days(targa, data_photoshooting, today_date)
                    # Handle Altri Lavori
                    elif "altri lavori" in header_lower:
                        # Get data_altri_lavori from row data
                        data_altri_lavori = row_data.get('data_altri_lavori')
                        display_text = format_targa_with_altri_lavori_days(targa, data_altri_lavori, today_date)
                    # Handle Gestione Altri Reparti
                    elif "gestione altri reparti" in header_lower:
                        # Get data_gestione_altri_reparti from row data
                        data_gestione_altri_reparti = row_data.get('data_gestione_altri_reparti')
                        display_text = format_targa_with_gestione_altri_reparti_days(targa, data_gestione_altri_reparti, today_date)
                    else:
                        # Default to just targa for other states like pronta, consegnata, etc.
                        display_text = targa
                    
                    # Ensure display_text is never None or empty
                    if not display_text or display_text is None:
                        display_text = targa
                    
                    # Create an item for the cell
                    item = QStandardItem(display_text)
                    
                    # Set text alignment to center
                    item.setTextAlignment(Qt.AlignCenter)
                    
                    # Get the appropriate color for this vehicle based on days in current stato
                    color = self.get_color_for_stato_days(header, stato, row_data, today_date)
                    
                    if color:
                        item.setBackground(QBrush(color))
                    
                    # Add the item to the model
                    model.setItem(row, col, item)
        
        # Update column counts
        self.update_column_counts(status_dict, headers)
        
    def update_column_counts(self, status_dict, headers):
        """Update the column count display"""
        # Clear previous counts
        self.clear_layout(self.counts_grid)
        
        # Add count labels in a single row
        for col, header in enumerate(headers):
            count = len(status_dict[header])
            count_label = QLabel(f"{count}")
            count_label.setAlignment(Qt.AlignCenter)
            count_label.setStyleSheet("font-weight: bold; font-size: 10pt; padding: 5px;")
            self.counts_grid.addWidget(count_label, 0, col)
        
        # Update total count
        self.clear_layout(self.total_layout)
        total_count = sum(len(status_dict[header]) for header in headers)
        total_label = QLabel(f"Total: {total_count}")
        total_label.setAlignment(Qt.AlignLeft)
        total_label.setStyleSheet("font-weight: bold; font-size: 10pt; padding: 5px;")
        self.total_layout.addWidget(total_label) 

    def start_search_timer(self):
        """Start a timer to debounce search input"""
        self.search_timer.stop()
        self.search_timer.start(300)  # 300ms delay before triggering search
    
    def export_attesa_perizia_to_excel(self):
        """Export 'Attesa Perizia' vehicles with their models to Excel"""
        try:
            self.ensure_connection()
            
            # Get the search filter text
            search_filter = self.search_flotta.text().strip() if self.search_flotta.text().strip() else ""
            formatted_datetime = datetime.now().strftime('%d-%m-%Y %H-%M')
            
            if search_filter:
                default_filename = f"Attesa_Perizia_{search_filter}_{formatted_datetime}.xlsx"
            else:
                default_filename = f"Attesa_Perizia_All_{formatted_datetime}.xlsx"
            
            # Ask user where to save the file
            options = QFileDialog.Options()
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Save Attesa Perizia Excel File",
                default_filename,
                "Excel Files (*.xlsx);;All Files (*)",
                options=options
            )
            if not file_path:
                return
            
            # Query database for "Attesa Perizia" vehicles
            with self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                try:
                    # Build the query with optional search filter
                    if search_filter:
                        # Clean the search filter to prevent SQL injection and handle special chars
                        clean_filter = search_filter.strip().replace("'", "''")
                        
                        # Use a different approach - safer parameter binding
                        query = """
                            SELECT DISTINCT 
                                d.targa,
                                d.flotta,
                                d.modello,
                                d.data_incarico,
                                d.entrata,
                                d.ditta,
                                d.stato,
                                d.note,
                                d.telaio,
                                d.km,
                                d.n_chiave,
                                d.provenienza
                            FROM dati d
                            WHERE (
                                LOWER(d.stato) LIKE %s OR 
                                LOWER(d.stato) LIKE %s OR
                                LOWER(d.stato) = %s
                            )
                            AND (
                                UPPER(COALESCE(d.targa, '')) LIKE UPPER(%s) OR 
                                UPPER(COALESCE(d.flotta, '')) LIKE UPPER(%s)
                            )
                            ORDER BY d.data_incarico DESC, d.targa
                        """
                        
                        # Create parameter list explicitly
                        search_param = f'%{clean_filter}%'
                        params = [
                            '%attesa perizia%',     # for first LIKE
                            '%02 attesa perizia%',  # for second LIKE  
                            'perizia',              # for exact match
                            search_param,           # for targa search
                            search_param            # for flotta search
                        ]
                        
                        cursor.execute(query, params)
                    else:
                        # Query without search filter
                        query = """
                            SELECT DISTINCT 
                                d.targa,
                                d.flotta,
                                d.modello,
                                d.data_incarico,
                                d.entrata,
                                d.ditta,
                                d.stato,
                                d.note,
                                d.telaio,
                                d.km,
                                d.n_chiave,
                                d.provenienza
                            FROM dati d
                            WHERE (
                                LOWER(d.stato) LIKE '%attesa perizia%' OR 
                                LOWER(d.stato) LIKE '%02 attesa perizia%' OR
                                LOWER(d.stato) = 'perizia'
                            )
                            ORDER BY d.data_incarico DESC, d.targa
                        """
                        cursor.execute(query)
                    
                    perizia_records = cursor.fetchall()
                    
                except psycopg2.Error as db_error:
                    print(f"Database error: {db_error}")
                    QMessageBox.critical(
                        self, "Errore Database", 
                        f"Errore nella query del database:\n{str(db_error)}\n\nProva a semplificare il filtro di ricerca."
                    )
                    return
                except Exception as general_error:
                    print(f"General error in query: {general_error}")
                    QMessageBox.critical(
                        self, "Errore Query", 
                        f"Errore durante la ricerca:\n{str(general_error)}"
                    )
                    return
            
            if not perizia_records:
                QMessageBox.information(
                    self, "Nessun Dato", 
                    f"Nessun veicolo in 'Attesa Perizia' trovato{' con il filtro specificato' if search_filter else ''}."
                )
                return
            
            # Prepare data for Excel
            excel_data = []
            today_date = datetime.now().date()
            
            for record in perizia_records:
                # Calculate days since incarico (removed from output but keep for potential future use)
                days_since_incarico = ""
                if record['data_incarico']:
                    try:
                        incarico_date = datetime.strptime(record['data_incarico'], '%d/%m/%Y').date()
                        days = self.calculate_working_days(incarico_date, today_date)
                        days_since_incarico = f"{days} giorni"
                    except (ValueError, TypeError):
                        days_since_incarico = "N/A"
                
                # Calculate days since entry (removed from output but keep for potential future use)
                days_since_entry = ""
                if record['entrata']:
                    try:
                        entry_date = datetime.strptime(record['entrata'], '%d/%m/%Y').date()
                        days = self.calculate_working_days(entry_date, today_date)
                        days_since_entry = f"{days} giorni"
                    except (ValueError, TypeError):
                        days_since_entry = "N/A"
                
                row_data = {
                    'Targa': record['targa'] or '',
                    'Flotta': record['flotta'] or '',
                    'Modello': record['modello'] or '',
                    'Data Incarico': record['data_incarico'] or '',
                    'Data Entrata': record['entrata'] or '',
                    'Telaio': record['telaio'] or '',
                    'KM': record['km'] or '',
                    'Nr. Chiave': record['n_chiave'] or '',
                    'Provenienza': record['provenienza'] or '',
                    'Note': record['note'] or ''
                }
                excel_data.append(row_data)
            
            # Create DataFrame
            df = pd.DataFrame(excel_data)
            
            # Export to Excel with formatting
            with pd.ExcelWriter(file_path, engine='xlsxwriter') as writer:
                df.to_excel(writer, sheet_name='Attesa Perizia', startrow=3, index=False)
                workbook = writer.book
                worksheet = writer.sheets['Attesa Perizia']
                
                # Define formats
                title_format = workbook.add_format({
                    'bold': True, 
                    'font_size': 16, 
                    'align': 'center', 
                    'valign': 'vcenter',
                    'bg_color': '#28a745',
                    'font_color': 'white',
                    'border': 1
                })
                
                header_format = workbook.add_format({
                    'bold': True, 
                    'align': 'center', 
                    'valign': 'vcenter', 
                    'border': 1,
                    'bg_color': '#E8F5E8',
                    'font_size': 11
                })
                
                cell_format = workbook.add_format({
                    'border': 1,
                    'align': 'center',
                    'valign': 'vcenter',
                    'font_size': 10
                })
                
                text_cell_format = workbook.add_format({
                    'border': 1,
                    'align': 'left',
                    'valign': 'vcenter',
                    'font_size': 10
                })
                
                # Add title
                title_text = f"Veicoli in Attesa Perizia"
                if search_filter:
                    title_text += f" - Filtro: {search_filter}"
                title_text += f" | Generato: {datetime.now().strftime('%d/%m/%Y ore %H:%M')}"
                
                last_col = len(df.columns) - 1
                last_col_letter = xlsxwriter.utility.xl_col_to_name(last_col)
                worksheet.merge_range(f'A1:{last_col_letter}1', title_text, title_format)
                
                # Format headers
                for col_num, column_title in enumerate(df.columns):
                    worksheet.write(3, col_num, column_title, header_format)
                
                # Format data cells
                for row_num in range(len(df)):
                    for col_num, column_name in enumerate(df.columns):
                        value = df.iloc[row_num, col_num]
                        # Use text format for certain columns
                        if column_name in ['Note', 'Telaio', 'Modello']:
                            worksheet.write(row_num + 4, col_num, value, text_cell_format)
                        else:
                            worksheet.write(row_num + 4, col_num, value, cell_format)
                
                # Auto-fit column widths
                column_widths = {
                    'Targa': 12,
                    'Flotta': 15,
                    'Modello': 25,
                    'Data Incarico': 15,
                    'Data Entrata': 15,
                    'Telaio': 20,
                    'KM': 10,
                    'Provenienza': 15,
                    'Note': 30
                }
                
                for col_num, column_name in enumerate(df.columns):
                    width = column_widths.get(column_name, 15)
                    worksheet.set_column(col_num, col_num, width)
                
                # Add summary at the bottom
                summary_row = len(df) + 6
                worksheet.write(summary_row, 0, 'Totale Veicoli:', header_format)
                worksheet.write(summary_row, 1, len(df), cell_format)
                
                worksheet.write(summary_row + 1, 0, 'Data Esportazione:', header_format)
                worksheet.write(summary_row + 1, 1, datetime.now().strftime('%d/%m/%Y %H:%M:%S'), cell_format)
                
                if hasattr(self, 'main_window') and hasattr(self.main_window, 'logged_in_user'):
                    worksheet.write(summary_row + 2, 0, 'Esportato da:', header_format)
                    worksheet.write(summary_row + 2, 1, self.main_window.logged_in_user, cell_format)
            
            # Log the export activity
            try:
                if hasattr(self, 'main_window') and hasattr(self.main_window, 'logged_in_user'):
                    try:
                        from config_tab import add_log_entry
                        add_log_entry(
                            self.conn, 
                            self.main_window.logged_in_user, 
                            "Attesa Perizia Export", 
                            f"Esportati {len(df)} veicoli in Attesa Perizia. Filtro: {search_filter if search_filter else 'Tutti'}"
                        )
                    except ImportError:
                        print("Could not import add_log_entry function for logging")
            except Exception as e:
                print(f"Failed to log export activity: {e}")
            
            QMessageBox.information(
                self, "Esportazione Completata", 
                f"Veicoli in 'Attesa Perizia' esportati con successo!\n\n"
                f"File: {file_path}\n"
                f"Totale veicoli: {len(df)}\n"
                f"Include: Targa, Flotta, Modello, Date, Giorni di attesa"
            )
        
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(
                self, "Errore Esportazione", 
                f"Si è verificato un errore durante l'esportazione Attesa Perizia:\n{str(e)}"
            )
    
    def closeEvent(self, event):
        """Handle cleanup when the widget is being closed"""
        self.is_closing = True
        # Stop the refresh timer
        if hasattr(self, 'refresh_timer'):
            self.refresh_timer.stop()
        # Clean up tooltip manager
        if hasattr(self, 'tooltip_manager') and self.tooltip_manager:
            self.tooltip_manager.cleanup()
        event.accept()