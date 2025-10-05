from PyQt5.QtWidgets import QVBoxLayout, QDateEdit, QTableWidgetItem, QMessageBox, QFileDialog
from PyQt5.QtCore import QDate
from datetime import datetime, timedelta
import pandas as pd
from base_widgets import BaseTab, BaseTableWidget, get_calendar_stylesheet
import calendar

class FlottaWeeklyTab(BaseTab):
    """Tab for displaying weekly fleet statistics"""
    def __init__(self, conn, parent=None):
        self.table = BaseTableWidget()
        super().__init__(conn, parent)
        
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Create header with date selector
        self.date_selector = QDateEdit()
        self.date_selector.setCalendarPopup(True)
        self.date_selector.setDate(QDate.currentDate())
        self.date_selector.setDisplayFormat('dd/MM/yyyy')
        self.date_selector.dateChanged.connect(self.load_data)
        # Apply calendar styling
        self.date_selector.setStyleSheet(get_calendar_stylesheet())
        
        header_layout, export_button = self.create_header_layout(
            "Statistiche Settimanali: Entrate e Uscite per Flotta",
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
            # Find the Monday of the week containing the selected date
            week_start = selected_date - timedelta(days=selected_date.weekday())
            week_end = week_start + timedelta(days=4)  # Include only Monday to Friday
            
            # Format dates for PostgreSQL (YYYY-MM-DD)
            week_start_str = week_start.strftime('%Y-%m-%d')
            week_end_str = week_end.strftime('%Y-%m-%d')
            
            # Get data from database
            records = self._get_weekly_fleet_data(week_start_str, week_end_str)
            
            # Setup table
            self.table.setRowCount(len(records))
            self.table.setColumnCount(3)
            self.table.setHorizontalHeaderLabels([
                "Flotta", 
                f"Entrate ({week_start.strftime('%d/%m/%Y')} - {week_end.strftime('%d/%m/%Y')})", 
                f"Uscite ({week_start.strftime('%d/%m/%Y')} - {week_end.strftime('%d/%m/%Y')})"
            ])
            
            # Fill table with data
            for row_index, record in enumerate(records):
                normalized_flotta, entrate, uscite_consegnate = record
                self.table.setItem(row_index, 0, QTableWidgetItem(normalized_flotta))
                self.table.setItem(row_index, 1, QTableWidgetItem(str(entrate)))
                self.table.setItem(row_index, 2, QTableWidgetItem(str(uscite_consegnate)))
                
            self.table.resize_table()
            
        except Exception as e:
            print(f"Error in load_data_flotta_weekly: {e}")
            QMessageBox.critical(self, "Errore", f"Errore durante il caricamento dei dati settimanali: {e}")
            
    def _get_weekly_fleet_data(self, week_start_str, week_end_str):
        """Get weekly fleet statistics from database"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT TRIM(UPPER(flotta)) AS normalized_flotta,
                    SUM(CASE WHEN entrata_date BETWEEN %s::date AND %s::date AND EXTRACT(DOW FROM entrata_date) BETWEEN 1 AND 5 THEN 1 ELSE 0 END) AS entrate,
                    SUM(CASE WHEN data_consegnata_date BETWEEN %s::date AND %s::date AND EXTRACT(DOW FROM data_consegnata_date) BETWEEN 1 AND 5 THEN 1 ELSE 0 END) AS uscite_consegnate
                FROM (
                    SELECT *,
                        TO_DATE(entrata, 'DD/MM/YYYY') AS entrata_date,
                        TO_DATE(data_consegnata, 'DD/MM/YYYY') AS data_consegnata_date
                    FROM dati
                ) sub
                WHERE flotta IS NOT NULL AND flotta != ''
                GROUP BY normalized_flotta
            """, (week_start_str, week_end_str, week_start_str, week_end_str))
            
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
                f"Statistiche_Flotta_Settimanali_{datetime.today().strftime('%Y_%m_%d')}.xlsx",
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