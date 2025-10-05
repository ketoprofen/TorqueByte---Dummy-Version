from PyQt5.QtWidgets import QVBoxLayout, QDateEdit, QTableWidgetItem, QMessageBox, QFileDialog
from PyQt5.QtCore import QDate
from datetime import datetime, timedelta
import pandas as pd
from base_widgets import BaseTab, BaseTableWidget, get_calendar_stylesheet
import calendar

class FlottaTab(BaseTab):
    """Tab for displaying monthly fleet statistics"""
    def __init__(self, conn, parent=None):
        self.table = BaseTableWidget()
        super().__init__(conn, parent)
        
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Create header with date selector
        self.date_selector = QDateEdit()
        self.date_selector.setCalendarPopup(True)
        self.date_selector.setDate(QDate.currentDate())
        self.date_selector.setDisplayFormat('MM/yyyy')
        self.date_selector.setMinimumDate(QDate(2000, 1, 1))
        self.date_selector.setMaximumDate(QDate.currentDate())
        self.date_selector.dateChanged.connect(self.load_data)
        # Apply calendar styling
        self.date_selector.setStyleSheet(get_calendar_stylesheet())
        
        header_layout, export_button = self.create_header_layout(
            "Statistiche Mensili: Entrate e Consegnate per Flotta",
            self.date_selector
        )
        export_button.clicked.connect(self.export_to_excel)
        layout.addLayout(header_layout)
        
        # Add table
        layout.addWidget(self.table)
        self.setLayout(layout)
        
    def load_data(self):
        try:
            selected_date = self.date_selector.date().toPyDate()
            selected_month_year = selected_date.strftime('%m/%Y')
            
            # Get data from database
            records = self._get_fleet_data(selected_month_year)
            
            # Setup table
            self.table.setRowCount(len(records))
            self.table.setColumnCount(3)
            self.table.setHorizontalHeaderLabels([
                "Flotta", f"Entrate ({selected_month_year})", f"Uscite/Consegnate ({selected_month_year})"
            ])
            
            # Fill table with data
            for row_index, record in enumerate(records):
                normalized_flotta, entrate, uscite_consegnate = record
                self.table.setItem(row_index, 0, QTableWidgetItem(normalized_flotta))
                self.table.setItem(row_index, 1, QTableWidgetItem(str(entrate)))
                self.table.setItem(row_index, 2, QTableWidgetItem(str(uscite_consegnate)))
                
            self.table.resize_table()
            
        except Exception as e:
            print(f"Error in load_data_flotta: {e}")
            QMessageBox.critical(self, "Errore", f"Errore durante il caricamento dei dati di produttività mensile: {e}")
            
    def _get_fleet_data(self, selected_month_year):
        """Get fleet statistics from database"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT TRIM(UPPER(flotta)) AS normalized_flotta,
                    SUM(CASE WHEN TO_CHAR(entrata_date, 'MM/YYYY') = %s AND EXTRACT(DOW FROM entrata_date) BETWEEN 1 AND 5 THEN 1 ELSE 0 END) AS entrate,
                    SUM(CASE WHEN TO_CHAR(data_consegnata_date, 'MM/YYYY') = %s AND EXTRACT(DOW FROM data_consegnata_date) BETWEEN 1 AND 5 THEN 1 ELSE 0 END) AS uscite_consegnate
                FROM (
                    SELECT *,
                        TO_DATE(entrata, 'DD/MM/YYYY') AS entrata_date,
                        TO_DATE(data_consegnata, 'DD/MM/YYYY') AS data_consegnata_date
                    FROM dati
                ) sub
                WHERE flotta IS NOT NULL AND flotta != ''
                GROUP BY normalized_flotta
            """, (selected_month_year, selected_month_year))
            
            return cursor.fetchall()
        finally:
            cursor.close()
            
    def export_to_excel(self):
        """Export table data to Excel"""
        try:
            options = QFileDialog.Options()
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salva File",
                f"Statistiche_Flotta_{datetime.today().strftime('%Y_%m_%d')}.xlsx",
                "Excel Files (*.xlsx);;All Files (*)",
                options=options
            )
            if file_path:
                data = []
                headers = []
                for column in range(self.table.columnCount()):
                    header_item = self.table.horizontalHeaderItem(column)
                    headers.append(header_item.text() if header_item else f"Column {column}")
                for row in range(self.table.rowCount()):
                    row_data = []
                    for column in range(self.table.columnCount()):
                        item = self.table.item(row, column)
                        row_data.append(item.text() if item else '')
                    data.append(row_data)

                df = pd.DataFrame(data, columns=headers)
                df.to_excel(file_path, index=False)

                QMessageBox.information(self, "Successo", f"File salvato con successo in {file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Errore durante l'esportazione dei dati: {e}") 