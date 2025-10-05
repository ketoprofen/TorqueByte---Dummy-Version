import os
from PyQt5 import QtGui
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, QTableWidgetItem,
    QSizePolicy, QMessageBox, QPushButton, QFileDialog, QTabWidget, QDateEdit, QHeaderView, QFrame,
    QScrollArea, QGroupBox
)
from PyQt5.QtCore import Qt, QSize, QDate, QTimer
from datetime import datetime, timedelta
import pandas as pd
import calendar
from PyQt5 import QtWidgets
import psycopg2
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter


class Statistiche2Tab(QWidget):
    def __init__(self, conn, main_window=None):
        super().__init__()
        self.conn = conn
        self.main_window = main_window
        self._is_shutting_down = False
        self.setWindowTitle("Statistiche 2")
        self.init_ui()
        self.setup_timer()
        self.adjust_window_size()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(10, 10, 10, 10)

        # Custom stylesheet matching existing app design
        self.setStyleSheet("""
            QWidget {
                font-family: 'Roboto', sans-serif;
                color: #333333;
            }
            QPushButton {
                background-color: #4d9fff;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 15px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3d8fee;
            }
            QPushButton:pressed {
                background-color: #2d7fdd;
            }
            QTableWidget {
                background-color: white;
                color: #333333;
                gridline-color: #e0e0e0;
                border: 1px solid #cccccc;
            }
            QTableWidget::item {
                padding: 5px;
            }
            QTableWidget::item:selected {
                background-color: #e6f3ff;
                color: #333333;
            }
            QHeaderView::section {
                background-color: #f5f5f5;
                color: #333333;
                padding: 5px;
                border: none;
                border-right: 1px solid #cccccc;
                border-bottom: 1px solid #cccccc;
            }
            QDateEdit {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 5px;
                background-color: white;
                color: #333333;
            }
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 6px;
                margin-top: 12px;
                padding: 15px;
                background-color: white;
            }
            QGroupBox::title {
                color: #333333;
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)

        self.tab_widget = QTabWidget()
        
        # Production tab (keep as-is)
        self.tab_production = QWidget()
        self.init_tab_production()
        self.tab_widget.addTab(self.tab_production, "Produzione Giornaliera")
        
        # New comprehensive statistics tab
        self.tab_comprehensive = QWidget()
        self.init_tab_comprehensive()
        self.tab_widget.addTab(self.tab_comprehensive, "Statistiche Complete")

        layout.addWidget(self.tab_widget)
        self.setLayout(layout)

        # Load data initially
        self.load_data()

    def init_tab_production(self):
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(0, 0, 0, 0)  # No margins to maximize space

        # Header section
        header_layout = QHBoxLayout()
        title_label = QLabel("Statistiche Produzione Giornaliera")
        title_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #1c1e21;")
        header_layout.addWidget(title_label)

        # Date selector
        date_layout = QHBoxLayout()
        date_label = QLabel("Seleziona Mese:")
        self.date_selector_production = QDateEdit()
        self.date_selector_production.setCalendarPopup(True)
        self.date_selector_production.setDate(QDate.currentDate())
        self.date_selector_production.setDisplayFormat('MM/yyyy')
        self.date_selector_production.dateChanged.connect(self.load_data_production)
        date_layout.addWidget(date_label)
        date_layout.addWidget(self.date_selector_production)
        date_layout.addStretch()  # Push content to the left

        header_layout.addLayout(date_layout)

        # Export button
        self.export_button_production = QPushButton("Esporta Excel")
        self.export_button_production.clicked.connect(self.export_to_excel_production)
        header_layout.addWidget(self.export_button_production)

        layout.addLayout(header_layout)

        # Production table
        self.production_table = QTableWidget()
        self.production_table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.production_table.setAlternatingRowColors(True)
        self.production_table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.production_table)

        # Make table stretch
        self.production_table.horizontalHeader().setStretchLastSection(True)
        self.production_table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
        self.production_table.verticalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)

        self.tab_production.setLayout(layout)

    def init_tab_comprehensive(self):
        """Initialize the comprehensive statistics tab with all statistics in one view"""
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(15, 15, 15, 15)

        # Header with controls
        header_layout = QHBoxLayout()
        
        # Title
        title_label = QLabel("Statistiche Complete")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #333333;")
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        # Date controls
        date_label = QLabel("Seleziona Mese:")
        date_label.setStyleSheet("font-weight: bold; color: #333333;")
        self.date_selector_comprehensive = QDateEdit()
        self.date_selector_comprehensive.setCalendarPopup(True)
        self.date_selector_comprehensive.setDate(QDate.currentDate())
        self.date_selector_comprehensive.setDisplayFormat('MM/yyyy')
        self.date_selector_comprehensive.setMinimumDate(QDate(2000, 1, 1))
        self.date_selector_comprehensive.setMaximumDate(QDate.currentDate())
        self.date_selector_comprehensive.dateChanged.connect(self.load_comprehensive_data)
        
        header_layout.addWidget(date_label)
        header_layout.addWidget(self.date_selector_comprehensive)
        
        # Export button
        self.export_comprehensive_button = QPushButton("Esporta Tutto Excel")
        self.export_comprehensive_button.clicked.connect(self.export_comprehensive_excel)
        header_layout.addWidget(self.export_comprehensive_button)
        
        main_layout.addLayout(header_layout)

        # Create a scroll area for the content
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("QScrollArea { border: none; }")
        
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setSpacing(20)

        # Top row: Fleet statistics (50% each)
        top_row_layout = QHBoxLayout()
        
        # Fleet Monthly Statistics
        flotta_group = QGroupBox("Statistiche Mensili per Flotta")
        flotta_layout = QVBoxLayout()
        
        self.statistiche_table_flotta = QTableWidget()
        self.statistiche_table_flotta.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.statistiche_table_flotta.setAlternatingRowColors(True)
        self.statistiche_table_flotta.setEditTriggers(QTableWidget.NoEditTriggers)
        self.statistiche_table_flotta.setMaximumHeight(250)
        
        flotta_layout.addWidget(self.statistiche_table_flotta)
        flotta_group.setLayout(flotta_layout)
        
        # Fleet Weekly Statistics  
        flotta_weekly_group = QGroupBox("Statistiche Settimanali per Flotta")
        flotta_weekly_layout = QVBoxLayout()
        
        # Week selector for this section
        week_selector_layout = QHBoxLayout()
        week_label = QLabel("Seleziona Settimana:")
        week_label.setStyleSheet("font-weight: bold; color: #333333; font-size: 10pt;")
        self.date_selector_weekly = QDateEdit()
        self.date_selector_weekly.setCalendarPopup(True)
        self.date_selector_weekly.setDate(QDate.currentDate())
        self.date_selector_weekly.setDisplayFormat('dd/MM/yyyy')
        self.date_selector_weekly.dateChanged.connect(self.load_comprehensive_data)
        
        week_selector_layout.addWidget(week_label)
        week_selector_layout.addWidget(self.date_selector_weekly)
        week_selector_layout.addStretch()
        flotta_weekly_layout.addLayout(week_selector_layout)
        
        self.statistiche_table_flotta_weekly = QTableWidget()
        self.statistiche_table_flotta_weekly.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.statistiche_table_flotta_weekly.setAlternatingRowColors(True)
        self.statistiche_table_flotta_weekly.setEditTriggers(QTableWidget.NoEditTriggers)
        self.statistiche_table_flotta_weekly.setMaximumHeight(250)
        
        flotta_weekly_layout.addWidget(self.statistiche_table_flotta_weekly)
        flotta_weekly_group.setLayout(flotta_weekly_layout)
        
        top_row_layout.addWidget(flotta_group)
        top_row_layout.addWidget(flotta_weekly_group)
        
        scroll_layout.addLayout(top_row_layout)

        # Bottom row: Company statistics (full width)
        ditta_group = QGroupBox("Statistiche Mensili per Ditta")
        ditta_layout = QVBoxLayout()
        
        self.statistiche_table_ditta = QTableWidget()
        self.statistiche_table_ditta.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.statistiche_table_ditta.setAlternatingRowColors(True)
        self.statistiche_table_ditta.setEditTriggers(QTableWidget.NoEditTriggers)
        self.statistiche_table_ditta.setMaximumHeight(300)
        
        ditta_layout.addWidget(self.statistiche_table_ditta)
        ditta_group.setLayout(ditta_layout)
        
        scroll_layout.addWidget(ditta_group)

        scroll_area.setWidget(scroll_widget)
        main_layout.addWidget(scroll_area)
        
        self.tab_comprehensive.setLayout(main_layout)

    def load_data_production(self):
        if self._is_shutting_down:
            return
        try:
            selected_date = self.date_selector_production.date().toPyDate()
            year = selected_date.year
            month = selected_date.month
            
            # Check connection before use
            if self.conn.closed:
                print("❌ Database connection is closed - cannot load production data")
                self.show_connection_error()
                return
                
            # Get active dittas for the selected month
            with self.conn.cursor() as cursor:
                cursor.execute("""
                SELECT DISTINCT TRIM(UPPER(ditta)) as ditta
                FROM dati
                WHERE ditta IS NOT NULL 
                AND ditta != ''
                AND fine_carr LIKE %s
                ORDER BY ditta
            """, (f'%/{selected_date.strftime("%m/%Y")}',))
            
                active_dittas = [row[0] for row in cursor.fetchall()]
            
            if not active_dittas:
                self.production_table.setRowCount(0)
                self.production_table.setColumnCount(0)
                return

            # Calculate column count: Date + (2 columns per ditta) + 3 total columns
            col_count = 1 + (len(active_dittas) * 2) + 3
            
            # Get all dates in the month
            month_dates = []
            current_date = datetime(year, month, 1)
            while current_date.month == month:
                if current_date.weekday() < 5:  # Monday to Friday only
                    month_dates.append(current_date)
                current_date += timedelta(days=1)

            # Group dates by week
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

            # Calculate row count: dates + weekly averages and totals
            row_count = sum(len(week) + 2 for week in weeks) + 1  # +1 for monthly total

            self.production_table.setRowCount(row_count)
            self.production_table.setColumnCount(col_count)

            # Set headers
            headers = ["Data Consegna"]
            for ditta in active_dittas:
                headers.extend([f"{ditta} VETT", f"{ditta} PZZ."])
            headers.extend(["TOTALE VETTURE", "TOTALE PEZZI", "MEDIA PEZZI"])
            self.production_table.setHorizontalHeaderLabels(headers)

            current_row = 0
            
            # For each week
            for week in weeks:
                weekly_totals = {ditta: {'vett': 0, 'pzz': 0} for ditta in active_dittas}
                weekly_total_vett = 0
                weekly_total_pzz = 0
                
                # For each day in week
                for date in week:
                    date_str = date.strftime('%d/%m/%Y')
                    self.production_table.setItem(current_row, 0, QTableWidgetItem(date_str))
                    
                    daily_total_vett = 0
                    daily_total_pzz = 0
                    
                    col_idx = 1
                    for ditta in active_dittas:
                        # Get data for this ditta and date
                        with self.conn.cursor() as cursor:
                            cursor.execute("""
                                SELECT COUNT(*), COALESCE(SUM(pezzi_carr), 0)
                                FROM dati
                                WHERE TRIM(UPPER(ditta)) = %s
                                AND fine_carr = %s
                            """, (ditta, date_str))
                            
                            vett, pzz = cursor.fetchone()
                        pzz = pzz or 0  # Convert None to 0
                        
                        weekly_totals[ditta]['vett'] += vett
                        weekly_totals[ditta]['pzz'] += pzz
                        daily_total_vett += vett
                        daily_total_pzz += pzz
                        
                        self.production_table.setItem(current_row, col_idx, QTableWidgetItem(str(vett)))
                        self.production_table.setItem(current_row, col_idx + 1, QTableWidgetItem(str(pzz)))
                        col_idx += 2
                    
                    # Add daily totals (for this specific day only)
                    self.production_table.setItem(current_row, col_idx, QTableWidgetItem(str(daily_total_vett)))
                    self.production_table.setItem(current_row, col_idx + 1, QTableWidgetItem(str(daily_total_pzz)))
                    avg_pzz = daily_total_pzz / daily_total_vett if daily_total_vett > 0 else 0
                    self.production_table.setItem(current_row, col_idx + 2, QTableWidgetItem(f"{avg_pzz:.1f}"))
                    
                    current_row += 1
                
                # Calculate weekly totals after processing all days
                weekly_total_vett = sum(ditta_data['vett'] for ditta_data in weekly_totals.values())
                weekly_total_pzz = sum(ditta_data['pzz'] for ditta_data in weekly_totals.values())
                
                # Add weekly average row
                self.production_table.setItem(current_row, 0, QTableWidgetItem("MEDIA"))
                col_idx = 1
                for ditta in active_dittas:
                    avg_vett = weekly_totals[ditta]['vett'] / len(week)
                    avg_pzz = weekly_totals[ditta]['pzz'] / len(week)
                    self.production_table.setItem(current_row, col_idx, QTableWidgetItem(f"{avg_vett:.1f}"))
                    self.production_table.setItem(current_row, col_idx + 1, QTableWidgetItem(f"{avg_pzz:.1f}"))
                    col_idx += 2
                
                # Add weekly average totals
                avg_total_vett = weekly_total_vett / len(week)
                avg_total_pzz = weekly_total_pzz / len(week)
                self.production_table.setItem(current_row, col_idx, QTableWidgetItem(f"{avg_total_vett:.1f}"))
                self.production_table.setItem(current_row, col_idx + 1, QTableWidgetItem(f"{avg_total_pzz:.1f}"))
                avg_pzz = avg_total_pzz / avg_total_vett if avg_total_vett > 0 else 0
                self.production_table.setItem(current_row, col_idx + 2, QTableWidgetItem(f"{avg_pzz:.1f}"))
                current_row += 1
                
                # Add weekly total row
                self.production_table.setItem(current_row, 0, QTableWidgetItem("TOT"))
                col_idx = 1
                for ditta in active_dittas:
                    self.production_table.setItem(current_row, col_idx, QTableWidgetItem(str(weekly_totals[ditta]['vett'])))
                    self.production_table.setItem(current_row, col_idx + 1, QTableWidgetItem(str(weekly_totals[ditta]['pzz'])))
                    col_idx += 2
                
                # Add weekly totals
                self.production_table.setItem(current_row, col_idx, QTableWidgetItem(str(weekly_total_vett)))
                self.production_table.setItem(current_row, col_idx + 1, QTableWidgetItem(str(weekly_total_pzz)))
                avg_pzz = weekly_total_pzz / weekly_total_vett if weekly_total_vett > 0 else 0
                self.production_table.setItem(current_row, col_idx + 2, QTableWidgetItem(f"{avg_pzz:.1f}"))
                current_row += 1

            # Style the table
            for row in range(self.production_table.rowCount()):
                item = self.production_table.item(row, 0)
                if item:
                    if item.text() == "MEDIA":
                        self._style_row(row, "#fff9c4")  # Light yellow for average rows
                    elif item.text() == "TOT":
                        self._style_row(row, "#e3f2fd")  # Light blue for total rows

            self.production_table.resizeColumnsToContents()
            self.production_table.resizeRowsToContents()
            
            self.production_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            self.production_table.verticalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        except (psycopg2.InterfaceError, psycopg2.OperationalError, psycopg2.DatabaseError) as e:
            if not self._is_shutting_down:
                print(f"Database connection error in load_data_production: {e}")
                self.show_connection_error()
        except Exception as e:
            if not self._is_shutting_down:
                try:
                    if self.conn and not self.conn.closed:
                        self.conn.rollback()  # Reset the connection state
                except:
                    pass
                QMessageBox.critical(self, "Errore", f"Errore durante il caricamento dei dati di produzione: {e}")

    def _style_row(self, row, color):
        """Helper method to style a complete row"""
        for col in range(self.production_table.columnCount()):
            item = self.production_table.item(row, col)
            if item:
                item.setBackground(QtGui.QColor(color))

    def show_connection_error(self):
        """Signal main window to handle database connection loss"""
        # Delegate to main window's centralized handler to prevent duplicate dialogs
        if hasattr(self, 'main_window') and self.main_window:
            self.main_window.handle_connection_lost()

    def export_to_excel_production(self):
        """Export production data to Excel with professional formatting"""
        try:
            options = QFileDialog.Options()
            selected_date = self.date_selector_production.date().toPyDate()
            month_year = selected_date.strftime('%m_%Y')
            
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salva Statistiche Produzione Giornaliera",
                f"Statistiche_Produzione_Giornaliera_{month_year}_{datetime.today().strftime('%Y_%m_%d')}.xlsx",
                "Excel Files (*.xlsx);;All Files (*)",
                options=options
            )
            if file_path:
                self._create_production_excel(file_path, selected_date)
                QMessageBox.information(self, "Successo", f"Statistiche produzione giornaliera esportate con successo in: {file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Errore durante l'esportazione: {e}")

    def setup_timer(self):
        """Sets up a timer to refresh data every 2 seconds."""
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_data)
        self.timer.start(2000)  # Refresh every 2000 ms (2 seconds)

    def adjust_window_size(self):
        """Adjusts the window size to fit the table."""
        self.resize(QSize(1000, 600))

    def closeEvent(self, event):
        """Handle cleanup when the widget is being closed"""
        self._is_shutting_down = True
        # Stop the refresh timer
        if hasattr(self, 'timer') and self.timer:
            self.timer.stop()
        event.accept()

    def load_data(self):
        """Loads data for all tabs."""
        if self._is_shutting_down:
            return
        self.load_data_production()
        self.load_comprehensive_data()

    def get_working_days_in_month(self, year, month):
        """Calculates the number of working days in a given month."""
        total_days = calendar.monthrange(year, month)[1]
        working_days = sum(1 for day in range(1, total_days + 1)
                           if datetime(year, month, day).weekday() < 5)
        return working_days

    def load_comprehensive_data(self):
        """Load data for the comprehensive statistics view"""
        if self._is_shutting_down:
            return
        self.load_data_flotta()
        self.load_data_flotta_weekly()
        self.load_data_ditta()

    def load_data_flotta(self):
        """Loads and displays monthly statistics for the fleet by 'flotta'."""
        if self._is_shutting_down:
            return
        try:
            # Use comprehensive date selector if available, otherwise fall back to individual selector
            if hasattr(self, 'date_selector_comprehensive'):
                selected_date = self.date_selector_comprehensive.date().toPyDate()
            else:
                selected_date = self.date_selector_flotta.date().toPyDate()
            year = selected_date.year
            month = selected_date.month
            selected_month_year = selected_date.strftime('%m/%Y')

            with self.conn.cursor() as cursor:
                cursor.execute("""
                    SELECT TRIM(UPPER(flotta)) AS normalized_flotta,
                        COUNT(CASE WHEN entrata LIKE %s THEN 1 END) AS entrate,
                        COUNT(CASE WHEN data_consegnata LIKE %s THEN 1 END) AS uscite_consegnate
                    FROM dati
                    WHERE flotta IS NOT NULL AND flotta != ''
                    GROUP BY normalized_flotta
                """, (f'%/{selected_month_year}', f'%/{selected_month_year}'))

                records = cursor.fetchall()

            # Set the number of rows and columns in the table
            self.statistiche_table_flotta.setRowCount(len(records))
            self.statistiche_table_flotta.setColumnCount(3)
            self.statistiche_table_flotta.setHorizontalHeaderLabels([
                "Flotta", f"Entrate ({selected_month_year})", f"Uscite/Consegnate ({selected_month_year})"
            ])

            # Populate the table with aggregated data
            for row_index, record in enumerate(records):
                normalized_flotta, entrate, uscite_consegnate = record

                self.statistiche_table_flotta.setItem(row_index, 0, QTableWidgetItem(normalized_flotta))
                self.statistiche_table_flotta.setItem(row_index, 1, QTableWidgetItem(str(entrate)))
                self.statistiche_table_flotta.setItem(row_index, 2, QTableWidgetItem(str(uscite_consegnate)))

            # Adjust column widths
            self.statistiche_table_flotta.resizeColumnsToContents()

        except Exception as e:
            if not self._is_shutting_down:
                try:
                    self.conn.rollback()  # Reset the connection state
                except:
                    pass
                QMessageBox.critical(self, "Errore", f"Errore durante il caricamento dei dati di produttività mensile: {e}")

    def load_data_flotta_weekly(self):
        if self._is_shutting_down:
            return
        try:
            # Use comprehensive weekly date selector if available
            if hasattr(self, 'date_selector_weekly'):
                selected_date = self.date_selector_weekly.date().toPyDate()
            else:
                selected_date = self.date_selector.date().toPyDate()
            # Find the Monday of the week containing the selected date
            week_start = selected_date - timedelta(days=selected_date.weekday())
            week_end = week_start + timedelta(days=4)  # Include only Monday to Friday

            week_start_str = week_start.strftime('%d/%m/%Y')
            week_end_str = week_end.strftime('%d/%m/%Y')

            # Create a list of dates in the week range
            week_dates = []
            current_date = week_start
            while current_date <= week_end:
                week_dates.append(current_date.strftime('%d/%m/%Y'))
                current_date += timedelta(days=1)
            
            # Adjust the SQL query to fetch data for the selected week
            date_placeholders = ','.join(['%s'] * len(week_dates))
            entrata_conditions = ' OR '.join([f'entrata = %s' for _ in week_dates])
            consegnata_conditions = ' OR '.join([f'data_consegnata = %s' for _ in week_dates])
            
            with self.conn.cursor() as cursor:
                cursor.execute(f"""
                    SELECT TRIM(UPPER(flotta)) AS normalized_flotta,
                        COUNT(CASE WHEN {entrata_conditions} THEN 1 END) AS entrate,
                        COUNT(CASE WHEN {consegnata_conditions} THEN 1 END) AS uscite_consegnate
                    FROM dati
                    WHERE flotta IS NOT NULL AND flotta != ''
                    GROUP BY normalized_flotta
                """, week_dates + week_dates)

                records = cursor.fetchall()

            self.statistiche_table_flotta_weekly.setRowCount(len(records))
            self.statistiche_table_flotta_weekly.setColumnCount(3)
            self.statistiche_table_flotta_weekly.setHorizontalHeaderLabels([
                "Flotta", f"Entrate ({week_start_str} - {week_end_str})", f"Uscite ({week_start_str} - {week_end_str})"
            ])

            for row_index, record in enumerate(records):
                normalized_flotta, entrate, uscite_consegnate = record

                self.statistiche_table_flotta_weekly.setItem(row_index, 0, QTableWidgetItem(normalized_flotta))
                self.statistiche_table_flotta_weekly.setItem(row_index, 1, QTableWidgetItem(str(entrate)))
                self.statistiche_table_flotta_weekly.setItem(row_index, 2, QTableWidgetItem(str(uscite_consegnate)))

            self.statistiche_table_flotta_weekly.resizeColumnsToContents()

        except Exception as e:
            if not self._is_shutting_down:
                try:
                    self.conn.rollback()  # Reset the connection state
                except:
                    pass
                QMessageBox.critical(self, "Errore", f"Errore durante il caricamento dei dati settimanali: {e}")

    def load_data_ditta(self):
        """Loads and displays monthly statistics for 'ditta'."""
        if self._is_shutting_down:
            return
        try:
            # Use comprehensive date selector if available
            if hasattr(self, 'date_selector_comprehensive'):
                selected_date = self.date_selector_comprehensive.date().toPyDate()
            else:
                selected_date = self.date_selector_ditta.date().toPyDate()
            year = selected_date.year
            month = selected_date.month
            selected_month_year = selected_date.strftime('%m/%Y')

            with self.conn.cursor() as cursor:
                cursor.execute("""
                    SELECT TRIM(UPPER(ditta)) AS normalized_ditta,
                        COUNT(CASE WHEN fine_carr LIKE %s THEN 1 END) AS cars_out,
                        SUM(CASE WHEN fine_carr LIKE %s THEN pezzi_carr ELSE 0 END) AS total_pezzi_carr
                    FROM dati
                    WHERE ditta IS NOT NULL AND ditta != ''
                    GROUP BY normalized_ditta
                """, (f'%/{selected_month_year}', f'%/{selected_month_year}'))

                records = cursor.fetchall()

            total_cars = sum([record[1] for record in records])
            total_pezzi_carr = sum([record[2] if record[2] else 0 for record in records])

            working_days_in_month = self.get_working_days_in_month(year, month)
            avg_cars_per_day = (total_cars / working_days_in_month) if working_days_in_month > 0 else 0
            avg_pezzi_per_car_monthly = (total_pezzi_carr / total_cars) if total_cars > 0 else 0

            self.statistiche_table_ditta.setRowCount(len(records) + 1)
            self.statistiche_table_ditta.setColumnCount(5)
            self.statistiche_table_ditta.setHorizontalHeaderLabels([
                "Ditta", f"Auto Uscite ({selected_month_year})", "Pezzi Carr", "Media Auto Giornaliera", "Media Pezzi per Auto Mensile"
            ])

            for row_index, record in enumerate(records):
                normalized_ditta, cars_out, pezzi_carr = record

                self.statistiche_table_ditta.setItem(row_index, 0, QTableWidgetItem(normalized_ditta))
                self.statistiche_table_ditta.setItem(row_index, 1, QTableWidgetItem(str(cars_out)))
                self.statistiche_table_ditta.setItem(row_index, 2, QTableWidgetItem(str(pezzi_carr if pezzi_carr else 0)))
                self.statistiche_table_ditta.setItem(row_index, 3, QTableWidgetItem(""))
                self.statistiche_table_ditta.setItem(row_index, 4, QTableWidgetItem(""))

            # Add average row
            avg_row = len(records)
            self.statistiche_table_ditta.setItem(avg_row, 0, QTableWidgetItem("Media"))
            self.statistiche_table_ditta.setItem(avg_row, 1, QTableWidgetItem(""))
            self.statistiche_table_ditta.setItem(avg_row, 2, QTableWidgetItem(""))
            self.statistiche_table_ditta.setItem(avg_row, 3, QTableWidgetItem(str(round(avg_cars_per_day, 2))))
            self.statistiche_table_ditta.setItem(avg_row, 4, QTableWidgetItem(str(round(avg_pezzi_per_car_monthly, 2))))

            self.statistiche_table_ditta.resizeColumnsToContents()

        except Exception as e:
            if not self._is_shutting_down:
                try:
                    self.conn.rollback()  # Reset the connection state
                except:
                    pass
                QMessageBox.critical(self, "Errore", f"Errore durante il caricamento dei dati per Ditta: {e}")

    def export_to_excel_flotta(self):
        self.export_table_to_excel(self.statistiche_table_flotta, "Statistiche_Flotta")

    def export_to_excel_flotta_weekly(self):
        self.export_table_to_excel(self.statistiche_table_flotta_weekly, "Statistiche_Flotta_Settimanali")

    def export_to_excel_ditta(self):
        self.export_table_to_excel(self.statistiche_table_ditta, "Statistiche_Ditta")

    def export_comprehensive_excel(self):
        """Export all comprehensive statistics to a single Excel file with multiple sheets and professional formatting"""
        try:
            options = QFileDialog.Options()
            selected_date = self.date_selector_comprehensive.date().toPyDate()
            month_year = selected_date.strftime('%m_%Y')
            
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salva Statistiche Complete",
                f"Statistiche_Complete_{month_year}_{datetime.today().strftime('%Y_%m_%d')}.xlsx",
                "Excel Files (*.xlsx);;All Files (*)",
                options=options
            )
            if file_path:
                self._create_comprehensive_excel(file_path, selected_date)
                QMessageBox.information(self, "Successo", f"Statistiche complete esportate con successo in: {file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Errore durante l'esportazione: {e}")

    def _export_table_to_sheet(self, table_widget, writer, sheet_name):
        """Helper method to export a table to an Excel sheet"""
        data = []
        headers = []
        for column in range(table_widget.columnCount()):
            header_item = table_widget.horizontalHeaderItem(column)
            headers.append(header_item.text() if header_item else f"Column {column}")
        
        for row in range(table_widget.rowCount()):
            row_data = []
            for column in range(table_widget.columnCount()):
                item = table_widget.item(row, column)
                row_data.append(item.text() if item else '')
            data.append(row_data)

        df = pd.DataFrame(data, columns=headers)
        df.to_excel(writer, sheet_name=sheet_name, index=False)

    def export_table_to_excel(self, table_widget, default_filename):
        try:
            options = QFileDialog.Options()
            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Salva File",
                f"{default_filename}_{datetime.today().strftime('%Y_%m_%d')}.xlsx",
                "Excel Files (*.xlsx);;All Files (*)",
                options=options
            )
            if file_path:
                data = []
                headers = []
                for column in range(table_widget.columnCount()):
                    header_item = table_widget.horizontalHeaderItem(column)
                    headers.append(header_item.text() if header_item else f"Column {column}")
                for row in range(table_widget.rowCount()):
                    row_data = []
                    for column in range(table_widget.columnCount()):
                        item = table_widget.item(row, column)
                        row_data.append(item.text() if item else '')
                    data.append(row_data)

                df = pd.DataFrame(data, columns=headers)
                df.to_excel(file_path, index=False)

                QMessageBox.information(self, "Successo", f"File salvato con successo in {file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Errore", f"Errore durante l'esportazione dei dati: {e}")

    def _create_production_excel(self, file_path, selected_date):
        """Create a beautifully formatted Excel file for production statistics"""
        workbook = openpyxl.Workbook()
        worksheet = workbook.active
        worksheet.title = 'Statistiche Produzione'
        
        # Create title
        current_date = datetime.now().strftime('%d/%m/%Y')
        current_time = datetime.now().strftime('%H:%M')
        # Get current user from main window if available, otherwise fallback to Windows user
        current_user = 'Utente'
        if hasattr(self, 'main_window') and hasattr(self.main_window, 'current_user'):
            current_user = self.main_window.current_user
        elif hasattr(self, 'main_window') and hasattr(self.main_window, 'username'):
            current_user = self.main_window.username
        else:
            current_user = os.getenv('USERNAME', 'Utente')
        
        title = f"Statistiche Produzione Giornaliera - {selected_date.strftime('%B %Y')}"
        subtitle = f"Generato in Data: {current_date} Ore {current_time} | Estratto da: {current_user}"
        
        # Merge cells for title (A1 to the last column of the table)
        last_col = self.production_table.columnCount()
        last_col_letter = get_column_letter(last_col)
        worksheet.merge_cells(f'A1:{last_col_letter}1')
        worksheet.merge_cells(f'A2:{last_col_letter}2')
        
        # Set title
        title_cell = worksheet['A1']
        title_cell.value = title
        title_cell.font = Font(bold=True, size=16, color="1F4E78")
        title_cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Set subtitle
        subtitle_cell = worksheet['A2']
        subtitle_cell.value = subtitle
        subtitle_cell.font = Font(size=12, color="666666")
        subtitle_cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Define styling
        header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=11)
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Add headers starting from row 4
        header_row = 4
        for col_idx in range(self.production_table.columnCount()):
            header_item = self.production_table.horizontalHeaderItem(col_idx)
            header_text = header_item.text() if header_item else f"Column {col_idx}"
            
            cell = worksheet.cell(row=header_row, column=col_idx + 1)
            cell.value = header_text
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            cell.border = border
        
        # Add data starting from row 5 and collect rows for formula calculations
        data_start_row = 5
        week_data_ranges = []  # To track data ranges for formula calculations
        current_week_start = None
        
        for row_idx in range(self.production_table.rowCount()):
            for col_idx in range(self.production_table.columnCount()):
                item = self.production_table.item(row_idx, col_idx)
                cell_value = item.text() if item else ''
                
                cell = worksheet.cell(row=data_start_row + row_idx, column=col_idx + 1)
                cell.border = border
                
                # Handle first column (dates or summary text)
                if col_idx == 0:
                    if cell_value in ["MEDIA", "TOT"]:
                        # Keep text for summary rows
                        cell.value = cell_value
                        # Track week ranges for formulas
                        if current_week_start is not None:
                            week_data_ranges.append((current_week_start, data_start_row + row_idx - 1))
                            current_week_start = None
                    else:
                        # Try to parse as date
                        try:
                            date_obj = datetime.strptime(cell_value, '%d/%m/%Y')
                            cell.value = date_obj
                            cell.number_format = 'dd/mm/yyyy'
                            if current_week_start is None:
                                current_week_start = data_start_row + row_idx
                        except ValueError:
                            # If not a date, keep as text
                            cell.value = cell_value
                    
                    # Apply special formatting for summary rows
                    if cell_value == "MEDIA":
                        # Style average rows with light yellow and add formulas
                        for c in range(self.production_table.columnCount()):
                            summary_cell = worksheet.cell(row=data_start_row + row_idx, column=c + 1)
                            summary_cell.fill = PatternFill(start_color="FFF9C4", end_color="FFF9C4", fill_type="solid")
                            
                            # Add average formulas for data columns (not first column)
                            if c > 0 and week_data_ranges:
                                week_start, week_end = week_data_ranges[-1]
                                col_letter = get_column_letter(c + 1)
                                formula = f'=AVERAGE({col_letter}{week_start}:{col_letter}{week_end})'
                                summary_cell.value = formula
                                summary_cell.data_type = 'f'  # Force as formula
                                
                    elif cell_value == "TOT":
                        # Style total rows with light blue and add formulas
                        for c in range(self.production_table.columnCount()):
                            summary_cell = worksheet.cell(row=data_start_row + row_idx, column=c + 1)
                            summary_cell.fill = PatternFill(start_color="E3F2FD", end_color="E3F2FD", fill_type="solid")
                            
                            # Add sum formulas for data columns (not first column)
                            if c > 0 and week_data_ranges:
                                week_start, week_end = week_data_ranges[-1]
                                col_letter = get_column_letter(c + 1)
                                formula = f'=SUM({col_letter}{week_start}:{col_letter}{week_end})'
                                summary_cell.value = formula
                                summary_cell.data_type = 'f'  # Force as formula
                else:
                    # For non-summary rows, use the original value or add formulas for total columns
                    if not (item and self.production_table.item(row_idx, 0) and 
                           self.production_table.item(row_idx, 0).text() in ["MEDIA", "TOT"]):
                        # Check if this is a total column that needs formulas
                        header_item = self.production_table.horizontalHeaderItem(col_idx)
                        header_text = header_item.text() if header_item else ""
                        
                        if "TOTALE VETTURE" in header_text:
                            # Sum all VETT columns for this row
                            vett_columns = []
                            for c in range(1, col_idx):  # Look at columns before this one
                                h_item = self.production_table.horizontalHeaderItem(c)
                                if h_item and "VETT" in h_item.text() and "TOTALE" not in h_item.text():
                                    vett_columns.append(get_column_letter(c + 1))
                            
                            if vett_columns:
                                formula = f'={"+".join([f"{col}{data_start_row + row_idx}" for col in vett_columns])}'
                                cell.value = formula
                                cell.data_type = 'f'  # Force as formula
                            else:
                                # Convert to number
                                try:
                                    cell.value = int(cell_value) if cell_value.isdigit() else 0
                                    cell.data_type = 'n'  # Force as number
                                except:
                                    cell.value = 0
                                    cell.data_type = 'n'
                                
                        elif "TOTALE PEZZI" in header_text:
                            # Sum all PZZ columns for this row
                            pzz_columns = []
                            for c in range(1, col_idx):  # Look at columns before this one
                                h_item = self.production_table.horizontalHeaderItem(c)
                                if h_item and "PZZ" in h_item.text() and "TOTALE" not in h_item.text():
                                    pzz_columns.append(get_column_letter(c + 1))
                            
                            if pzz_columns:
                                formula = f'={"+".join([f"{col}{data_start_row + row_idx}" for col in pzz_columns])}'
                                cell.value = formula
                                cell.data_type = 'f'  # Force as formula
                            else:
                                # Convert to number
                                try:
                                    cell.value = int(cell_value) if cell_value.isdigit() else 0
                                    cell.data_type = 'n'  # Force as number
                                except:
                                    cell.value = 0
                                    cell.data_type = 'n'
                                
                        elif "MEDIA PEZZI" in header_text:
                            # Calculate average pieces per vehicle for this row
                            # Find the TOTALE PEZZI and TOTALE VETTURE columns
                            totale_pezzi_col = None
                            totale_vetture_col = None
                            
                            for c in range(self.production_table.columnCount()):
                                h_item = self.production_table.horizontalHeaderItem(c)
                                if h_item:
                                    if "TOTALE PEZZI" in h_item.text():
                                        totale_pezzi_col = get_column_letter(c + 1)
                                    elif "TOTALE VETTURE" in h_item.text():
                                        totale_vetture_col = get_column_letter(c + 1)
                            
                            if totale_pezzi_col and totale_vetture_col:
                                formula = f'=IF({totale_vetture_col}{data_start_row + row_idx}=0,0,{totale_pezzi_col}{data_start_row + row_idx}/{totale_vetture_col}{data_start_row + row_idx})'
                                cell.value = formula
                                cell.data_type = 'f'  # Force as formula
                                cell.number_format = '0.0'
                            else:
                                # Convert to number
                                try:
                                    cell.value = float(cell_value) if cell_value else 0.0
                                    cell.data_type = 'n'  # Force as number
                                    cell.number_format = '0.0'
                                except:
                                    cell.value = 0.0
                                    cell.data_type = 'n'
                                    cell.number_format = '0.0'
                        else:
                            # Convert regular data to proper numbers
                            try:
                                if cell_value.replace('.', '').replace(',', '').isdigit():
                                    # It's a number
                                    num_value = float(cell_value.replace(',', '.')) if ',' in cell_value or '.' in cell_value else int(cell_value)
                                    cell.value = num_value
                                    cell.data_type = 'n'  # Force as number
                                else:
                                    cell.value = cell_value  # Keep as text
                            except:
                                cell.value = cell_value  # Keep as text if conversion fails
                    else:
                        # This is handled in the summary row logic above
                        pass
                
                # Center align certain columns
                if col_idx == 0 or "VETT" in (self.production_table.horizontalHeaderItem(col_idx).text() if self.production_table.horizontalHeaderItem(col_idx) else ""):
                    cell.alignment = Alignment(horizontal='center', vertical='center')
                elif "PZZ" in (self.production_table.horizontalHeaderItem(col_idx).text() if self.production_table.horizontalHeaderItem(col_idx) else ""):
                    cell.alignment = Alignment(horizontal='right', vertical='center')
        
        # Auto-adjust column widths
        for col_idx in range(1, self.production_table.columnCount() + 1):
            col_letter = get_column_letter(col_idx)
            worksheet.column_dimensions[col_letter].width = 12
        
        # Add productivity analysis tables on the right (monthly and weekly)
        self._add_productivity_analysis_tables(worksheet, selected_date)
        
        # Removed freeze panes as requested
        
        # Set row heights
        worksheet.row_dimensions[1].height = 25
        worksheet.row_dimensions[2].height = 20
        worksheet.row_dimensions[4].height = 20
        
        workbook.save(file_path)

    def _add_productivity_analysis_tables(self, worksheet, selected_date):
        """Add weekly and monthly productivity analysis tables - weekly at top, monthly on the right"""
        # Find the last column of production data + 2 for spacing
        last_production_col = self.production_table.columnCount() + 2
        weekly_analysis_start_col = last_production_col + 1
        
        # Get weeks in the month for weekly analysis
        year = selected_date.year
        month = selected_date.month
        weeks = self._get_weeks_for_analysis(year, month)
        
        # Add weekly analysis tables starting from row 4 (after title rows 1-2)
        current_row = 4
        weekly_tables_info = []  # Store info about weekly tables for monthly calculations
        
        for week_idx, week in enumerate(weeks, 1):
            week_start = week[0].strftime('%d/%m')
            week_end = week[-1].strftime('%d/%m')
            title = f"SETTIMANA {week_idx} ({week_start} - {week_end})"
            
            week_end_row = self._add_single_analysis_table(
                worksheet, selected_date, weekly_analysis_start_col, current_row, title, "week", week
            )
            
            # Store weekly table info for monthly calculations
            weekly_tables_info.append({
                'week_idx': week_idx,
                'start_row': current_row + 2,  # +2 for title and header
                'end_row': week_end_row - 1,   # -1 for totals row
                'people_col': weekly_analysis_start_col + 1
            })
            
            current_row = week_end_row + 2  # Space between weekly tables
        
        # Calculate where to place monthly analysis (far right)
        monthly_analysis_start_col = weekly_analysis_start_col + 8  # 5 for weekly + 3 spacing
        
        # Add monthly analysis table on the far right
        self._add_single_analysis_table(
            worksheet, selected_date, monthly_analysis_start_col, 4, 
            "ANALISI PRODUTTIVITÀ MENSILE", "month", None, weekly_tables_info
        )

    def _get_weeks_for_analysis(self, year, month):
        """Get list of weeks in the month for analysis"""
        from datetime import datetime, timedelta
        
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

    def _add_single_analysis_table(self, worksheet, selected_date, analysis_start_col, start_row, title, period_type, week_dates=None, weekly_tables_info=None):
        """Add a single productivity analysis table"""
        
        # Get active dittas for the month
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT DISTINCT TRIM(UPPER(ditta)) as ditta
                FROM dati
                WHERE ditta IS NOT NULL 
                AND ditta != ''
                AND fine_carr LIKE %s
                ORDER BY ditta
            """, (f'%/{selected_date.strftime("%m/%Y")}',))
            active_dittas = [row[0] for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error getting active dittas: {e}")
            active_dittas = []
        finally:
            if 'cursor' in locals():
                cursor.close()
        
        if not active_dittas:
            return start_row
        
        # Define styling
        header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=11)
        input_fill = PatternFill(start_color="E8F4FD", end_color="E8F4FD", fill_type="solid")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Title for analysis table
        title_cell = worksheet.cell(row=start_row, column=analysis_start_col)
        title_cell.value = title
        title_cell.font = Font(bold=True, size=12, color="1F4E78")
        title_cell.alignment = Alignment(horizontal='center', vertical='center')
        worksheet.merge_cells(f'{get_column_letter(analysis_start_col)}{start_row}:{get_column_letter(analysis_start_col + 4)}{start_row}')
        
        # Headers for analysis table
        headers = ["Ditta", "N° Persone", "Peso (%)", "Vett/Persona", "Pzz/Persona"]
        header_row = start_row + 1
        for idx, header in enumerate(headers):
            cell = worksheet.cell(row=header_row, column=analysis_start_col + idx)
            cell.value = header
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            cell.border = border
        
        # Add rows for each ditta
        current_row = header_row + 1
        for ditta in active_dittas:
            # Ditta name
            ditta_cell = worksheet.cell(row=current_row, column=analysis_start_col)
            ditta_cell.value = ditta
            ditta_cell.border = border
            ditta_cell.alignment = Alignment(horizontal='center', vertical='center')
            
            # N° Persone - different logic for monthly vs weekly
            people_cell = worksheet.cell(row=current_row, column=analysis_start_col + 1)
            people_cell.border = border
            people_cell.alignment = Alignment(horizontal='center', vertical='center')
            
            if period_type == "month" and weekly_tables_info:
                # For monthly: calculate average of weekly values for this ditta
                ditta_index = active_dittas.index(ditta)
                weekly_people_refs = []
                
                for week_info in weekly_tables_info:
                    # Reference the people cell for this ditta in each weekly table
                    week_people_row = week_info['start_row'] + ditta_index
                    week_people_col = get_column_letter(week_info['people_col'])
                    weekly_people_refs.append(f"{week_people_col}{week_people_row}")
                
                if weekly_people_refs:
                    people_formula = f'=AVERAGE({",".join(weekly_people_refs)})'
                    people_cell.value = people_formula
                    people_cell.data_type = 'f'  # Force as formula
                    people_cell.number_format = '0.0'  # Decimal format for averages
                else:
                    people_cell.value = 1
                    people_cell.data_type = 'n'
                    people_cell.number_format = '0'
            else:
                # For weekly: input field for user
                people_cell.value = 1  # Set as integer
                people_cell.data_type = 'n'  # Force as number data type
                people_cell.fill = input_fill
                people_cell.number_format = '0'  # Integer format
            
            # Peso (%) - calculate based on number of people
            peso_cell = worksheet.cell(row=current_row, column=analysis_start_col + 2)
            data_start_row = start_row + 2  # +2 for title and header
            data_end_row = data_start_row + len(active_dittas) - 1
            peso_formula = f'={get_column_letter(analysis_start_col + 1)}{current_row}/SUM({get_column_letter(analysis_start_col + 1)}${data_start_row}:{get_column_letter(analysis_start_col + 1)}${data_end_row})'
            peso_cell.value = peso_formula
            peso_cell.data_type = 'f'  # Force as formula
            peso_cell.border = border
            peso_cell.alignment = Alignment(horizontal='center', vertical='center')
            peso_cell.number_format = '0.0%'
            
            # Find column indexes for this ditta's data
            ditta_pieces_col = None
            ditta_vehicles_col = None
            for col_idx in range(self.production_table.columnCount()):
                header_item = self.production_table.horizontalHeaderItem(col_idx)
                if header_item and ditta in header_item.text():
                    if "PZZ" in header_item.text():
                        ditta_pieces_col = get_column_letter(col_idx + 1)
                    elif "VETT" in header_item.text():
                        ditta_vehicles_col = get_column_letter(col_idx + 1)
            
            # Calculate productivity based on period type
            if period_type == "month":
                # For monthly: use average of all days in month
                last_data_row = 5 + self.production_table.rowCount() - 1
                while last_data_row > 5:
                    try:
                        cell_value = worksheet.cell(row=last_data_row, column=1).value
                        if isinstance(cell_value, datetime) or (isinstance(cell_value, str) and '/' in str(cell_value)):
                            break
                    except:
                        pass
                    last_data_row -= 1
                
                # Monthly averages
                vehicles_formula = f'=AVERAGE({ditta_vehicles_col}5:{ditta_vehicles_col}{last_data_row})/{get_column_letter(analysis_start_col + 1)}{current_row}' if ditta_vehicles_col else None
                pieces_formula = f'=AVERAGE({ditta_pieces_col}5:{ditta_pieces_col}{last_data_row})/{get_column_letter(analysis_start_col + 1)}{current_row}' if ditta_pieces_col else None
                
            else:  # weekly
                # For weekly: find specific week rows and calculate average for that week
                week_start_date = week_dates[0].strftime('%d/%m/%Y')
                week_end_date = week_dates[-1].strftime('%d/%m/%Y')
                
                # Find the rows that correspond to this week
                week_rows = []
                for row in range(5, 5 + self.production_table.rowCount()):
                    try:
                        cell_value = worksheet.cell(row=row, column=1).value
                        if isinstance(cell_value, datetime):
                            date_str = cell_value.strftime('%d/%m/%Y')
                            if any(d.strftime('%d/%m/%Y') == date_str for d in week_dates):
                                week_rows.append(row)
                    except:
                        pass
                
                if week_rows and ditta_vehicles_col:
                    week_range = ','.join([f'{ditta_vehicles_col}{row}' for row in week_rows])
                    vehicles_formula = f'=AVERAGE({week_range})/{get_column_letter(analysis_start_col + 1)}{current_row}'
                else:
                    vehicles_formula = None
                    
                if week_rows and ditta_pieces_col:
                    week_range = ','.join([f'{ditta_pieces_col}{row}' for row in week_rows])
                    pieces_formula = f'=AVERAGE({week_range})/{get_column_letter(analysis_start_col + 1)}{current_row}'
                else:
                    pieces_formula = None
            
            # Vett/Persona - calculate vehicles per person per day
            vehicles_productivity_cell = worksheet.cell(row=current_row, column=analysis_start_col + 3)
            if vehicles_formula:
                vehicles_productivity_cell.value = vehicles_formula
                vehicles_productivity_cell.data_type = 'f'  # Force as formula
            else:
                vehicles_productivity_cell.value = 0
                vehicles_productivity_cell.data_type = 'n'  # Force as number
            vehicles_productivity_cell.border = border
            vehicles_productivity_cell.alignment = Alignment(horizontal='center', vertical='center')
            vehicles_productivity_cell.number_format = '0.0'
            
            # Pzz/Persona - calculate pieces per person per day
            pieces_productivity_cell = worksheet.cell(row=current_row, column=analysis_start_col + 4)
            if pieces_formula:
                pieces_productivity_cell.value = pieces_formula
                pieces_productivity_cell.data_type = 'f'  # Force as formula
            else:
                pieces_productivity_cell.value = 0
                pieces_productivity_cell.data_type = 'n'  # Force as number
            pieces_productivity_cell.border = border
            pieces_productivity_cell.alignment = Alignment(horizontal='center', vertical='center')
            pieces_productivity_cell.number_format = '0.0'
            
            current_row += 1
        
        # Add totals row
        total_cell = worksheet.cell(row=current_row, column=analysis_start_col)
        total_cell.value = "TOTALE"
        total_cell.font = Font(bold=True)
        total_cell.border = border
        total_cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Total people
        total_people_cell = worksheet.cell(row=current_row, column=analysis_start_col + 1)
        data_start_row = start_row + 2  # +2 for title and header
        total_people_formula = f'=SUM({get_column_letter(analysis_start_col + 1)}{data_start_row}:{get_column_letter(analysis_start_col + 1)}{current_row - 1})'
        total_people_cell.value = total_people_formula
        total_people_cell.data_type = 'f'  # Force as formula
        total_people_cell.font = Font(bold=True)
        total_people_cell.border = border
        total_people_cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Total percentage (should be 100%)
        total_peso_cell = worksheet.cell(row=current_row, column=analysis_start_col + 2)
        total_peso_cell.value = "100%"
        total_peso_cell.font = Font(bold=True)
        total_peso_cell.border = border
        total_peso_cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Average vehicles productivity
        avg_vehicles_cell = worksheet.cell(row=current_row, column=analysis_start_col + 3)
        avg_vehicles_formula = f'=AVERAGE({get_column_letter(analysis_start_col + 3)}6:{get_column_letter(analysis_start_col + 3)}{current_row - 1})'
        avg_vehicles_cell.value = avg_vehicles_formula
        avg_vehicles_cell.data_type = 'f'  # Force as formula
        avg_vehicles_cell.font = Font(bold=True)
        avg_vehicles_cell.border = border
        avg_vehicles_cell.alignment = Alignment(horizontal='center', vertical='center')
        avg_vehicles_cell.number_format = '0.0'
        
        # Average pieces productivity
        avg_pieces_cell = worksheet.cell(row=current_row, column=analysis_start_col + 4)
        avg_pieces_formula = f'=AVERAGE({get_column_letter(analysis_start_col + 4)}6:{get_column_letter(analysis_start_col + 4)}{current_row - 1})'
        avg_pieces_cell.value = avg_pieces_formula
        avg_pieces_cell.data_type = 'f'  # Force as formula
        avg_pieces_cell.font = Font(bold=True)
        avg_pieces_cell.border = border
        avg_pieces_cell.alignment = Alignment(horizontal='center', vertical='center')
        avg_pieces_cell.number_format = '0.0'
        
        # Set column widths for analysis table
        for col_offset in range(5):
            col_letter = get_column_letter(analysis_start_col + col_offset)
            worksheet.column_dimensions[col_letter].width = 15
        
        # Add instructions only for the first (monthly) table
        if period_type == "month":
            instruction_start_row = current_row + 2
            instruction_text = [
                "ISTRUZIONI PER L'ANALISI PRODUTTIVITÀ:",
                "1. Modificare i valori nella colonna 'N° Persone' inserendo il numero reale di operatori",
                "2. I valori di Peso (%) si aggiorneranno automaticamente mostrando la distribuzione del personale",
                "3. Vett/Persona e Pzz/Persona mostrano la produttività media per operatore (mensile o settimanale)"
            ]
            
            for i, text in enumerate(instruction_text):
                instruction_cell = worksheet.cell(row=instruction_start_row + i, column=analysis_start_col)
                instruction_cell.value = text
                instruction_cell.font = Font(italic=True, size=10, color="666666", bold=(i==0))
                instruction_cell.alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)
                worksheet.merge_cells(f'{get_column_letter(analysis_start_col)}{instruction_start_row + i}:{get_column_letter(analysis_start_col + 4)}{instruction_start_row + i}')
                # Set row height for better readability
                worksheet.row_dimensions[instruction_start_row + i].height = 20
            
            return instruction_start_row + len(instruction_text)  # Return end of instructions
        else:
            return current_row  # Return end of table for weekly tables

    def _create_comprehensive_excel(self, file_path, selected_date):
        """Create a beautifully formatted Excel file for comprehensive statistics"""
        workbook = openpyxl.Workbook()
        
        # Remove default sheet
        workbook.remove(workbook.active)
        
        current_date = datetime.now().strftime('%d/%m/%Y')
        current_time = datetime.now().strftime('%H:%M')
        # Get current user from main window if available, otherwise fallback to Windows user
        current_user = 'Utente'
        if hasattr(self, 'main_window') and hasattr(self.main_window, 'current_user'):
            current_user = self.main_window.current_user
        elif hasattr(self, 'main_window') and hasattr(self.main_window, 'username'):
            current_user = self.main_window.username
        else:
            current_user = os.getenv('USERNAME', 'Utente')
        
        # Create Flotta Monthly Statistics sheet
        if hasattr(self, 'statistiche_table_flotta'):
            sheet = workbook.create_sheet("Statistiche Flotta Mensili")
            self._format_comprehensive_sheet(
                sheet, 
                self.statistiche_table_flotta,
                f"Statistiche Mensili per Flotta - {selected_date.strftime('%B %Y')}",
                f"Generato in Data: {current_date} Ore {current_time} | Estratto da: {current_user}"
            )
        
        # Create Flotta Weekly Statistics sheet  
        if hasattr(self, 'statistiche_table_flotta_weekly'):
            sheet = workbook.create_sheet("Statistiche Flotta Settimanali")
            week_date = self.date_selector_weekly.date().toPyDate() if hasattr(self, 'date_selector_weekly') else selected_date
            self._format_comprehensive_sheet(
                sheet,
                self.statistiche_table_flotta_weekly,
                f"Statistiche Settimanali per Flotta - Settimana del {week_date.strftime('%d/%m/%Y')}",
                f"Generato in Data: {current_date} Ore {current_time} | Estratto da: {current_user}"
            )
        
        # Create Company Statistics sheet
        if hasattr(self, 'statistiche_table_ditta'):
            sheet = workbook.create_sheet("Statistiche Ditta")
            self._format_comprehensive_sheet(
                sheet,
                self.statistiche_table_ditta,
                f"Statistiche Mensili per Ditta - {selected_date.strftime('%B %Y')}",
                f"Generato in Data: {current_date} Ore {current_time} | Estratto da: {current_user}"
            )
        
        workbook.save(file_path)

    def _format_comprehensive_sheet(self, worksheet, table_widget, title, subtitle):
        """Format a comprehensive statistics sheet with professional styling"""
        # Get table dimensions
        rows = table_widget.rowCount()
        cols = table_widget.columnCount()
        
        if cols == 0:
            return
            
        last_col_letter = get_column_letter(cols)
        
        # Merge cells for title and subtitle
        worksheet.merge_cells(f'A1:{last_col_letter}1')
        worksheet.merge_cells(f'A2:{last_col_letter}2')
        
        # Set title
        title_cell = worksheet['A1']
        title_cell.value = title
        title_cell.font = Font(bold=True, size=16, color="1F4E78")
        title_cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Set subtitle
        subtitle_cell = worksheet['A2']
        subtitle_cell.value = subtitle
        subtitle_cell.font = Font(size=12, color="666666")
        subtitle_cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Define styling
        header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=11)
        average_fill = PatternFill(start_color="FFF9C4", end_color="FFF9C4", fill_type="solid")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # Add headers starting from row 4
        header_row = 4
        for col_idx in range(cols):
            header_item = table_widget.horizontalHeaderItem(col_idx)
            header_text = header_item.text() if header_item else f"Column {col_idx}"
            
            cell = worksheet.cell(row=header_row, column=col_idx + 1)
            cell.value = header_text
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            cell.border = border
        
        # Add data starting from row 5
        data_start_row = 5
        for row_idx in range(rows):
            for col_idx in range(cols):
                item = table_widget.item(row_idx, col_idx)
                cell_value = item.text() if item else ''
                
                cell = worksheet.cell(row=data_start_row + row_idx, column=col_idx + 1)
                cell.value = cell_value
                cell.border = border
                
                # Apply special formatting for "Media" rows
                if item and col_idx == 0 and cell_value == "Media":
                    for c in range(cols):
                        worksheet.cell(row=data_start_row + row_idx, column=c + 1).fill = average_fill
                
                # Center align first column and numeric columns
                if col_idx == 0:
                    cell.alignment = Alignment(horizontal='center', vertical='center')
                else:
                    # Try to determine if it's a number
                    try:
                        float(cell_value.replace(',', '.'))
                        cell.alignment = Alignment(horizontal='right', vertical='center')
                    except:
                        cell.alignment = Alignment(horizontal='center', vertical='center')
        
        # Auto-adjust column widths
        for col_idx in range(1, cols + 1):
            col_letter = get_column_letter(col_idx)
            max_length = 0
            
            # Check header length
            header_item = table_widget.horizontalHeaderItem(col_idx - 1)
            if header_item:
                max_length = max(max_length, len(header_item.text()))
            
            # Check data lengths
            for row_idx in range(rows):
                item = table_widget.item(row_idx, col_idx - 1)
                if item:
                    max_length = max(max_length, len(item.text()))
            
            # Set width with some padding, min 10, max 30
            worksheet.column_dimensions[col_letter].width = min(max(max_length + 2, 10), 30)
        
        # Removed freeze panes as requested
        
        # Set row heights
        worksheet.row_dimensions[1].height = 25
        worksheet.row_dimensions[2].height = 20
        worksheet.row_dimensions[4].height = 20