from PyQt5 import QtGui
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, QTableWidgetItem,
    QSizePolicy, QPushButton, QHeaderView, QTableView, QDateEdit
)
from PyQt5.QtCore import QDate, Qt, pyqtSignal
import psycopg2
import psycopg2.extras
from PyQt5.QtGui import QStandardItemModel, QStandardItem, QColor, QBrush
from datetime import datetime

class BaseTableWidget(QTableWidget):
    """Base class for table widgets with common functionality"""
    def __init__(self):
        super().__init__()
        self.setShowGrid(True)
        self.horizontalHeader().setStretchLastSection(True)
        self.verticalHeader().setVisible(True)
        self.verticalHeader().setDefaultSectionSize(30)
        self.setEditTriggers(QTableWidget.NoEditTriggers)
        
    def set_model(self, model):
        """Set the model for the table"""
        self.setModel(model)
        
    def get_model(self):
        """Get the current model"""
        return self.model()
        
    def get_selected_items(self):
        """Get all selected items"""
        return self.selectedItems()
        
    def clear_selection(self):
        """Clear the current selection"""
        self.clearSelection()
        
    def set_column_width(self, column, width):
        """Set the width of a specific column"""
        self.setColumnWidth(column, width)
        
    def set_row_height(self, row, height):
        """Set the height of a specific row"""
        self.setRowHeight(row, height)
        
    def get_item_at(self, row, column):
        """Get the item at the specified row and column"""
        return self.item(row, column)
        
    def set_item_at(self, row, column, item):
        """Set the item at the specified row and column"""
        self.setItem(row, column, item)
            
    def get_header_data(self, section, orientation):
        """Get the header data for a section"""
        if orientation == Qt.Horizontal:
            header_item = self.horizontalHeaderItem(section)
            return header_item.text() if header_item else None
        else:
            header_item = self.verticalHeaderItem(section)
            return header_item.text() if header_item else None
        
    def set_header_data(self, section, orientation, value):
        """Set the header data for a section"""
        if orientation == Qt.Horizontal:
            self.setHorizontalHeaderItem(section, QTableWidgetItem(str(value)))
        else:
            self.setVerticalHeaderItem(section, QTableWidgetItem(str(value)))
            
    def get_row_count(self):
        """Get the number of rows in the table"""
        return self.rowCount()
        
    def get_column_count(self):
        """Get the number of columns in the table"""
        return self.columnCount()
        
    def set_row_count(self, count):
        """Set the number of rows in the table"""
        self.setRowCount(count)
            
    def set_column_count(self, count):
        """Set the number of columns in the table"""
        self.setColumnCount(count)
            
    def create_item(self, text, color=None, alignment=Qt.AlignCenter):
        """Create a new table item with optional color and alignment"""
        item = QTableWidgetItem(text)
        if color:
            item.setBackground(QBrush(color))
        item.setTextAlignment(alignment)
        return item

class BaseTab(QWidget):
    """Base class for all tabs in the application"""
    date_changed = pyqtSignal(str)  # Signal to emit when date changes
    
    def __init__(self, conn, parent=None):
        super().__init__(parent)
        self.conn = conn
        self.setWindowTitle('Base Tab')
        self.resize(1000, 600)
        
        # Initialize date selector immediately
        self.date_selector = QDateEdit()
        self.date_selector.setCalendarPopup(True)
        self.date_selector.setDate(QDate.currentDate())
        self.date_selector.setDisplayFormat("dd/MM/yyyy")
        self.date_selector.dateChanged.connect(self._on_date_changed)
        # Apply calendar styling
        self.date_selector.setStyleSheet(get_calendar_stylesheet())
        
    def ensure_connection(self):
        """Ensures that the database connection is open"""
        try:
            if self.conn is None or self.conn.closed != 0:
                pass
        except Exception as e:
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Database Error", f"Error connecting to database: {e}")
            
    def clear_layout(self, layout):
        """Clear all widgets from a layout"""
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def init_ui(self):
        """Initialize the UI - to be implemented by subclasses"""
        raise NotImplementedError
        
    def create_header_layout(self, title, use_date_selector=True):
        """Create a header layout with title and optional date selector"""
        header_layout = QHBoxLayout()
        
        # Title label
        title_label = QLabel(title)
        title_label.setFont(QtGui.QFont("Roboto", 18, QtGui.QFont.Bold))
        header_layout.addWidget(title_label)
        
        # Date selector if requested
        if use_date_selector:
            header_layout.addWidget(QLabel("Data:"))
            header_layout.addWidget(self.date_selector)
            
        # Export button
        export_button = QPushButton("Esporta Excel")
        export_button.setMaximumWidth(100)
        header_layout.addStretch()
        header_layout.addWidget(export_button)
        
        return header_layout, export_button
        
    def _on_date_changed(self, new_date):
        """Handle date changes and emit signal"""
        try:
            date_str = new_date.toString("dd/MM/yyyy")
            self.date_changed.emit(date_str)
        except Exception as e:
            print(f"Error in date change handler: {e}")
            
    def get_selected_date(self):
        """Get the currently selected date"""
        try:
            return self.date_selector.date().toString("dd/MM/yyyy")
        except Exception as e:
            print(f"Error getting selected date: {e}")
            return QDate.currentDate().toString("dd/MM/yyyy")
            
    def connect_date_changed(self, callback):
        """Connect a callback to the date changed signal"""
        self.date_changed.connect(callback)

def get_calendar_stylesheet(accent_color="#4CAF50"):
    """
    Returns a comprehensive stylesheet for QDateEdit widgets with calendar popups.
    
    Args:
        accent_color: The accent color to use for the calendar (default: green)
        
    Returns:
        str: CSS stylesheet for calendar widgets
    """
    darker_accent = accent_color.replace("#4CAF50", "#2E7D32").replace("#4d9fff", "#3d8fee")
    
    return f"""
        QDateEdit {{ 
            border: 1px solid #ccc;
            padding: 2px;
            border-radius: 3px;
            background-color: white;
            color: #333;
        }}
        QDateEdit:focus {{
            border: 2px solid {accent_color};
        }}
        QDateEdit:disabled {{
            background-color: #f5f5f5;
            color: #999;
        }}
        QDateEdit::drop-down {{
            subcontrol-origin: padding;
            subcontrol-position: top right;
            width: 15px;
            border-left-width: 1px;
            border-left-color: darkgray;
            border-left-style: solid;
            border-top-right-radius: 3px;
            border-bottom-right-radius: 3px;
            background-color: #f0f0f0;
        }}
        QDateEdit::drop-down:hover {{
            background-color: #e0e0e0;
        }}
        QCalendarWidget {{
            background-color: white;
            border: 2px solid {accent_color};
            border-radius: 5px;
        }}
        QCalendarWidget QToolButton {{
            height: 30px;
            width: 100px;
            color: #333;
            font-size: 12px;
            icon-size: 16px;
            background-color: #f8f9fa;
            border: 1px solid #ddd;
            border-radius: 3px;
            margin: 2px;
        }}
        QCalendarWidget QToolButton:hover {{
            background-color: #e9ecef;
            border: 1px solid {accent_color};
        }}
        QCalendarWidget QToolButton:pressed {{
            background-color: {accent_color};
            color: white;
        }}
        QCalendarWidget QMenu {{
            width: 150px;
            background-color: white;
            border: 1px solid #ddd;
        }}
        QCalendarWidget QSpinBox {{
            width: 60px;
            font-size: 12px;
            background-color: white;
            border: 1px solid #ddd;
            border-radius: 3px;
            padding: 2px;
        }}
        QCalendarWidget QSpinBox:focus {{
            border: 2px solid {accent_color};
        }}
        QCalendarWidget QTableView {{
            outline: 0px;
            background-color: white;
            alternate-background-color: #f8f9fa;
            gridline-color: #e9ecef;
            font-size: 11px;
        }}
        QCalendarWidget QTableView::item {{
            padding: 8px;
            border: 1px solid #e9ecef;
            background-color: white;
            color: #333;
        }}
        QCalendarWidget QTableView::item:hover {{
            background-color: #e3f2fd;
            border: 1px solid #2196F3;
        }}
        QCalendarWidget QTableView::item:selected {{
            background-color: {accent_color};
            color: white;
            font-weight: bold;
            border: 2px solid {darker_accent};
        }}
        QCalendarWidget QAbstractItemView:enabled {{
            color: #333;
            background-color: white;
            selection-background-color: {accent_color};
            selection-color: white;
        }}
        QCalendarWidget QAbstractItemView:disabled {{
            color: #bbb;
            background-color: #f5f5f5;
        }}
        QCalendarWidget QHeaderView::section {{
            background-color: {accent_color};
            color: white;
            padding: 8px;
            border: 1px solid {darker_accent};
            font-weight: bold;
            font-size: 11px;
        }}
        QCalendarWidget QWidget#qt_calendar_navigationbar {{
            background-color: #f8f9fa;
            border-bottom: 1px solid #ddd;
            padding: 5px;
        }}
    """ 