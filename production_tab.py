from PyQt5.QtWidgets import QVBoxLayout, QDateEdit, QTableWidgetItem, QMessageBox, QFileDialog
from PyQt5.QtCore import QDate
from datetime import datetime, timedelta
import pandas as pd
from base_widgets import BaseTab, BaseTableWidget, get_calendar_stylesheet
import calendar

class ProductionTab(BaseTab):
    """Tab for displaying daily production statistics"""
    def __init__(self, conn, parent=None):
        self.table = BaseTableWidget()
        super().__init__(conn, parent)
        
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Create header with date selector
        self.date_selector = QDateEdit()
        self.date_selector.setCalendarPopup(True)
        self.date_selector.setDate(QDate.currentDate())
        self.date_selector.setDisplayFormat('MM/yyyy')
        self.date_selector.dateChanged.connect(self.load_data)
        # Apply calendar styling
        self.date_selector.setStyleSheet(get_calendar_stylesheet())
        
        header_layout, export_button = self.create_header_layout(
            "Statistiche Produzione Giornaliera",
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
            
            # Get active dittas for the selected month
            active_dittas = self._get_active_dittas(selected_date)
            if not active_dittas:
                self.table.setRowCount(0)
                self.table.setColumnCount(0)
                return
                
            # Get dates and weeks
            weeks = self._get_weeks(year, month)
            
            # Setup table
            self._setup_table(active_dittas, weeks)
            
            # Fill data
            self._fill_table_data(active_dittas, weeks)
            
            # Style the table
            self._style_table()
            
        except Exception as e:
            print(f"Error in load_data_production: {e}")
            QMessageBox.critical(self, "Errore", f"Errore durante il caricamento dei dati di produzione: {e}")
            
    def _get_active_dittas(self, selected_date):
        """Get list of active dittas for the selected month"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT DISTINCT TRIM(UPPER(ditta)) as ditta
                FROM dati
                WHERE ditta IS NOT NULL 
                AND ditta != ''
                AND TO_CHAR(TO_DATE(fine_carr, 'DD/MM/YYYY'), 'MM/YYYY') = %s
                ORDER BY ditta
            """, (selected_date.strftime('%m/%Y'),))
            
            return [row[0] for row in cursor.fetchall()]
        finally:
            cursor.close()
            
    def _get_weeks(self, year, month):
        """Get list of weeks in the month"""
        month_dates = []
        current_date = datetime(year, month, 1)
        while current_date.month == month:
            if current_date.weekday() < 5:  # Monday to Friday only
                month_dates.append(current_date)
            current_date += timedelta(days=1)
            
        weeks = []
        current_week = []
        for date in month_dates:
            if not current_week or date.weekday() >= current_week[-1].weekday():
                current_week.append(date)
            else:
                weeks.append(current_week)
                current_week = [date]
        if current_week:
            weeks.append(current_week)
            
        return weeks
        
    def _setup_table(self, active_dittas, weeks):
        """Setup table structure"""
        col_count = 1 + (len(active_dittas) * 2) + 3
        row_count = sum(len(week) + 2 for week in weeks) + 1
        
        self.table.setRowCount(row_count)
        self.table.setColumnCount(col_count)
        
        # Set headers
        headers = ["Data Consegna"]
        for ditta in active_dittas:
            headers.extend([f"{ditta} VETT", f"{ditta} PZZ."])
        headers.extend(["TOTALE VETTURE", "TOTALE PEZZI", "MEDIA PEZZI"])
        self.table.setHorizontalHeaderLabels(headers)
        
    def _fill_table_data(self, active_dittas, weeks):
        """Fill table with data"""
        current_row = 0
        
        for week in weeks:
            weekly_totals = {ditta: {'vett': 0, 'pzz': 0} for ditta in active_dittas}
            weekly_total_vett = 0
            weekly_total_pzz = 0
            
            # Fill daily data
            for date in week:
                self._fill_daily_data(date, active_dittas, weekly_totals, current_row)
                current_row += 1
                
            # Add weekly average row
            self._add_weekly_average_row(week, active_dittas, weekly_totals, current_row)
            current_row += 1
            
            # Add weekly total row
            self._add_weekly_total_row(active_dittas, weekly_totals, current_row)
            current_row += 1
            
    def _fill_daily_data(self, date, active_dittas, weekly_totals, row):
        """Fill data for a single day"""
        date_str = date.strftime('%d/%m/%Y')
        self.table.setItem(row, 0, QTableWidgetItem(date_str))
        
        col_idx = 1
        daily_total_vett = 0
        daily_total_pzz = 0
        
        for ditta in active_dittas:
            vett, pzz = self._get_daily_stats(ditta, date_str)
            weekly_totals[ditta]['vett'] += vett
            weekly_totals[ditta]['pzz'] += pzz
            daily_total_vett += vett
            daily_total_pzz += pzz
            
            self.table.setItem(row, col_idx, QTableWidgetItem(str(vett)))
            self.table.setItem(row, col_idx + 1, QTableWidgetItem(str(pzz)))
            col_idx += 2
            
        # Add daily totals
        self._add_daily_totals(row, col_idx, daily_total_vett, daily_total_pzz)
        
    def _get_daily_stats(self, ditta, date_str):
        """Get daily statistics for a ditta"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT COUNT(*), COALESCE(SUM(pezzi_carr), 0)
                FROM dati
                WHERE TRIM(UPPER(ditta)) = %s
                AND fine_carr = %s
            """, (ditta, date_str))
            
            vett, pzz = cursor.fetchone()
            return vett, pzz or 0
        except Exception as e:
            print(f"Error getting daily stats for {ditta} on {date_str}: {e}")
            return 0, 0
        finally:
            cursor.close()
            
    def _add_daily_totals(self, row, col_idx, total_vett, total_pzz):
        """Add daily totals to the table"""
        self.table.setItem(row, col_idx, QTableWidgetItem(str(total_vett)))
        self.table.setItem(row, col_idx + 1, QTableWidgetItem(str(total_pzz)))
        avg_pzz = total_pzz / total_vett if total_vett > 0 else 0
        self.table.setItem(row, col_idx + 2, QTableWidgetItem(f"{avg_pzz:.1f}"))
        
    def _add_weekly_average_row(self, week, active_dittas, weekly_totals, row):
        """Add weekly average row to the table"""
        self.table.setItem(row, 0, QTableWidgetItem("MEDIA"))
        col_idx = 1
        
        for ditta in active_dittas:
            avg_vett = weekly_totals[ditta]['vett'] / len(week)
            avg_pzz = weekly_totals[ditta]['pzz'] / len(week)
            self.table.setItem(row, col_idx, QTableWidgetItem(f"{avg_vett:.1f}"))
            self.table.setItem(row, col_idx + 1, QTableWidgetItem(f"{avg_pzz:.1f}"))
            col_idx += 2
            
        # Add weekly average totals
        avg_total_vett = sum(t['vett'] for t in weekly_totals.values()) / len(week)
        avg_total_pzz = sum(t['pzz'] for t in weekly_totals.values()) / len(week)
        self.table.setItem(row, col_idx, QTableWidgetItem(f"{avg_total_vett:.1f}"))
        self.table.setItem(row, col_idx + 1, QTableWidgetItem(f"{avg_total_pzz:.1f}"))
        avg_pzz = avg_total_pzz / avg_total_vett if avg_total_vett > 0 else 0
        self.table.setItem(row, col_idx + 2, QTableWidgetItem(f"{avg_pzz:.1f}"))
        
    def _add_weekly_total_row(self, active_dittas, weekly_totals, row):
        """Add weekly total row to the table"""
        self.table.setItem(row, 0, QTableWidgetItem("TOT"))
        col_idx = 1
        
        for ditta in active_dittas:
            self.table.setItem(row, col_idx, QTableWidgetItem(str(weekly_totals[ditta]['vett'])))
            self.table.setItem(row, col_idx + 1, QTableWidgetItem(str(weekly_totals[ditta]['pzz'])))
            col_idx += 2
            
        # Add weekly totals
        weekly_total_vett = sum(t['vett'] for t in weekly_totals.values())
        weekly_total_pzz = sum(t['pzz'] for t in weekly_totals.values())
        self.table.setItem(row, col_idx, QTableWidgetItem(str(weekly_total_vett)))
        self.table.setItem(row, col_idx + 1, QTableWidgetItem(str(weekly_total_pzz)))
        avg_pzz = weekly_total_pzz / weekly_total_vett if weekly_total_vett > 0 else 0
        self.table.setItem(row, col_idx + 2, QTableWidgetItem(f"{avg_pzz:.1f}"))
        
    def _style_table(self):
        """Style the table rows"""
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item:
                if item.text() == "MEDIA":
                    self.table.style_row(row, "#fff9c4")  # Light yellow for average rows
                elif item.text() == "TOT":
                    self.table.style_row(row, "#e3f2fd")  # Light blue for total rows
                    
        self.table.resize_table()
        
    def export_to_excel(self):
        """Export table data to Excel"""
        try:
            options = QFileDialog.Options()
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salva File",
                f"Statistiche_Produzione_{datetime.today().strftime('%Y_%m_%d')}.xlsx",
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