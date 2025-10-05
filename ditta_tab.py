from PyQt5.QtWidgets import QVBoxLayout, QDateEdit, QTableWidgetItem, QMessageBox, QFileDialog
from PyQt5.QtCore import QDate
from datetime import datetime, timedelta
import pandas as pd
import calendar
from base_widgets import BaseTab, BaseTableWidget, get_calendar_stylesheet

class DittaTab(BaseTab):
    """Tab for displaying monthly company statistics"""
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
            "Statistiche Mensili: Dati per Ditta",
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
            year = selected_date.year
            month = selected_date.month
            selected_month_year = selected_date.strftime('%m/%Y')
            
            # Get data from database
            records = self._get_company_data(selected_month_year)
            
            # Calculate totals and averages
            total_cars = sum([record[1] for record in records])
            total_pezzi_carr = sum([record[2] if record[2] else 0 for record in records])
            working_days_in_month = self._get_working_days_in_month(year, month)
            avg_cars_per_day = (total_cars / working_days_in_month) if working_days_in_month > 0 else 0
            avg_pezzi_per_car_monthly = (total_pezzi_carr / total_cars) if total_cars > 0 else 0
            
            # Setup table
            self.table.setRowCount(len(records) + 1)
            self.table.setColumnCount(5)
            self.table.setHorizontalHeaderLabels([
                "Ditta", f"Auto Uscite ({selected_month_year})", "Pezzi Carr", 
                "Media Auto Giornaliera", "Media Pezzi per Auto Mensile"
            ])
            
            # Fill table with data
            for row_index, record in enumerate(records):
                normalized_ditta, cars_out, pezzi_carr = record
                self.table.setItem(row_index, 0, QTableWidgetItem(normalized_ditta))
                self.table.setItem(row_index, 1, QTableWidgetItem(str(cars_out)))
                self.table.setItem(row_index, 2, QTableWidgetItem(str(pezzi_carr if pezzi_carr else 0)))
                self.table.setItem(row_index, 3, QTableWidgetItem(""))
                self.table.setItem(row_index, 4, QTableWidgetItem(""))
                
            # Add average row
            avg_row = len(records)
            self.table.setItem(avg_row, 0, QTableWidgetItem("Media"))
            self.table.setItem(avg_row, 1, QTableWidgetItem(""))
            self.table.setItem(avg_row, 2, QTableWidgetItem(""))
            self.table.setItem(avg_row, 3, QTableWidgetItem(str(round(avg_cars_per_day, 2))))
            self.table.setItem(avg_row, 4, QTableWidgetItem(str(round(avg_pezzi_per_car_monthly, 2))))
            
            self.table.resize_table()
            
        except Exception as e:
            print(f"Error in load_data_ditta: {e}")
            QMessageBox.critical(self, "Errore", f"Errore durante il caricamento dei dati per Ditta: {e}")
            
    def _get_company_data(self, selected_month_year):
        """Get company statistics from database"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT TRIM(UPPER(ditta)) AS normalized_ditta,
                    COUNT(*) FILTER (WHERE TO_CHAR(fine_carr_date, 'MM/YYYY') = %s AND EXTRACT(DOW FROM fine_carr_date) BETWEEN 1 AND 5) AS cars_out,
                    SUM(pezzi_carr) FILTER (WHERE TO_CHAR(fine_carr_date, 'MM/YYYY') = %s AND EXTRACT(DOW FROM fine_carr_date) BETWEEN 1 AND 5) AS total_pezzi_carr
                FROM (
                    SELECT *,
                        TO_DATE(fine_carr, 'DD/MM/YYYY') AS fine_carr_date
                    FROM dati
                    WHERE fine_carr IS NOT NULL AND fine_carr != ''
                ) sub
                WHERE ditta IS NOT NULL AND ditta != ''
                GROUP BY normalized_ditta
            """, (selected_month_year, selected_month_year))
            
            return cursor.fetchall()
        finally:
            cursor.close()
            
    def _get_working_days_in_month(self, year, month):
        """Calculate the number of working days in a given month"""
        total_days = calendar.monthrange(year, month)[1]
        working_days = sum(1 for day in range(1, total_days + 1)
                           if datetime(year, month, day).weekday() < 5)
        return working_days
            
    def export_to_excel(self):
        """Export table data to Excel"""
        try:
            options = QFileDialog.Options()
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salva File",
                f"Statistiche_Ditta_{datetime.today().strftime('%Y_%m_%d')}.xlsx",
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