from PyQt5.QtWidgets import QLabel, QWidget, QVBoxLayout
from PyQt5.QtCore import Qt, QTimer, QPoint, QObject
from datetime import datetime
import psycopg2
import psycopg2.extras
from logger import AppLogger

logger = AppLogger(__name__)

class CustomTooltip(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.ToolTip | Qt.FramelessWindowHint)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(5, 5, 5, 5)
        self.label = QLabel()
        self.label.setStyleSheet("""
            QLabel {
                background-color: #FFFFD0;
                border: 1px solid #A0A0A0;
                border-radius: 4px;
                padding: 4px;
                font-size: 10pt;
            }
        """)
        self.layout.addWidget(self.label)
        self.hide()

    def show_tooltip(self, text, pos):
        if not self.isVisible():
            self.label.setText(text)
            self.adjustSize()
            self.move(pos)
            self.show()

    def hide_tooltip(self):
        try:
            if self.isVisible():
                self.hide()
        except RuntimeError:
            # Widget already deleted during shutdown
            pass

class TooltipManager(QObject):
    def __init__(self, table_view, conn):
        super().__init__(table_view)  # Make table_view the parent
        self._is_shutting_down = False
        self.table_view = table_view
        self.conn = conn
        self.tooltip = None
        self.hover_timer = None
        self.current_index = None
        self.setup_tooltip()
        
        # Connect mouse tracking
        if self.table_view:
            self.table_view.setMouseTracking(True)
            viewport = self.table_view.viewport()
            if viewport:
                viewport.setMouseTracking(True)
                viewport.installEventFilter(self)
        
        # Connect destroyed signals
        if self.table_view:
            self.table_view.destroyed.connect(self.handle_widget_destroyed)

    def setup_tooltip(self):
        """Initialize tooltip and timer"""
        if not self.tooltip and not self._is_shutting_down:
            self.tooltip = CustomTooltip()
        if not self.hover_timer and not self._is_shutting_down:
            self.hover_timer = QTimer(self)
            self.hover_timer.setSingleShot(True)
            self.hover_timer.timeout.connect(self.show_tooltip)

    def handle_widget_destroyed(self):
        """Handle widget destruction during shutdown"""
        logger.debug("Widget destruction detected, initiating cleanup")
        self._is_shutting_down = True
        self.cleanup()

    def cleanup(self):
        """Clean up resources when the table view is destroyed"""
        try:
            self._is_shutting_down = True
            
            # Clean up timer first
            if self.hover_timer:
                try:
                    self.hover_timer.stop()
                    self.hover_timer.deleteLater()
                except RuntimeError:
                    pass  # Already deleted
                self.hover_timer = None
            
            # Clean up tooltip
            if self.tooltip:
                try:
                    self.tooltip.hide_tooltip()
                    self.tooltip.deleteLater()
                except RuntimeError:
                    pass  # Already deleted
                self.tooltip = None
            
            # Remove event filter
            if self.table_view:
                try:
                    viewport = self.table_view.viewport()
                    if viewport:
                        viewport.removeEventFilter(self)
                except RuntimeError:
                    pass  # Widget might already be deleted
            
            self.table_view = None
            self.conn = None
            
        except Exception as e:
            # Only log errors if not shutting down
            if not self._is_shutting_down:
                logger.error(f"Error during tooltip cleanup: {str(e)}")
            else:
                logger.debug(f"Expected cleanup error during shutdown: {str(e)}")

    def eventFilter(self, obj, event):
        """Filter events for tooltip display"""
        try:
            if self._is_shutting_down:
                return False
                
            if not self.table_view or not self.tooltip:
                return False
                
            if not obj or not obj.parent():
                return False
                
            try:
                if obj != self.table_view.viewport():
                    return False
            except RuntimeError:
                return False
                
            if event.type() == event.MouseMove:
                try:
                    index = self.table_view.indexAt(event.pos())
                    if index.isValid():
                        if index != self.current_index:
                            self.hide_tooltip()
                            if self.hover_timer:
                                self.hover_timer.stop()
                            self.current_index = index
                            if self.hover_timer and not self._is_shutting_down:
                                self.hover_timer.start(500)
                        return True
                    else:
                        self.hide_tooltip()
                        if self.hover_timer:
                            self.hover_timer.stop()
                        self.current_index = None
                except RuntimeError:
                    return False
                    
            elif event.type() == event.Leave:
                self.hide_tooltip()
                if self.hover_timer:
                    self.hover_timer.stop()
                self.current_index = None
                
        except Exception as e:
            logger.error(f"Error in event filter: {str(e)}")
            return False
            
        return False

    def hide_tooltip(self):
        """Hide the tooltip safely"""
        try:
            if self.tooltip and not self._is_shutting_down:
                self.tooltip.hide_tooltip()
            if self.hover_timer and not self._is_shutting_down:
                self.hover_timer.stop()
        except RuntimeError:
            # Widget already deleted during shutdown
            pass
        except Exception as e:
            if not self._is_shutting_down:
                logger.error(f"Error hiding tooltip: {str(e)}")
            else:
                logger.debug(f"Expected tooltip hide error during shutdown: {str(e)}")

    def show_tooltip(self):
        """Show the tooltip with record information"""
        if self._is_shutting_down:
            return
            
        if not all([self.table_view, self.tooltip, self.current_index, 
                    self.current_index.isValid()]):
            return

        try:
            # Verify mouse is still over the same cell
            current_pos = self.table_view.viewport().mapFromGlobal(
                self.table_view.cursor().pos()
            )
            current_index = self.table_view.indexAt(current_pos)
            
            if current_index != self.current_index:
                return
            
            cell_text = self.current_index.data()
            if not cell_text:
                return
                
            targa = cell_text.split(" - ")[0].strip()
            if not targa:
                return
                
            tooltip_text = self.get_record_info(targa)
            
            pos = self.table_view.viewport().mapToGlobal(
                self.table_view.visualRect(self.current_index).bottomLeft()
            )
            pos.setY(pos.y() + 10)
            
            self.tooltip.show_tooltip(tooltip_text, pos)
            
        except RuntimeError:
            # Widget already deleted
            return
        except Exception as e:
            logger.error(f"Error showing tooltip: {str(e)}")

    def ensure_connection(self):
        """Ensures that the database connection is open"""
        try:
            if not self.conn:
                return False
                
            # Check if connection is closed
            if hasattr(self.conn, 'closed') and self.conn.closed:
                return False
                
            # Test the connection with a simple query
            with self.conn.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            return True
        except Exception:
            return False

    def get_record_info(self, targa):
        try:
            if not self.ensure_connection():
                return "Database connection error"
                
            with self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
                # Query with additional date fields including data_autorizzazione
                query = """
                    SELECT 
                        entrata,
                        stato,
                        flotta,
                        ditta,
                        data_incarico,
                        data_autorizzazione,
                        inizio_carr,
                        fine_carr,
                        inizio_mecc,
                        fine_mecc
                    FROM dati
                    WHERE targa = %s
                    ORDER BY id DESC
                    LIMIT 1
                """
                cursor.execute(query, (targa,))
                record = cursor.fetchone()
                
                if record:
                    # Build tooltip text with basic info and dates
                    tooltip_text = []
                    tooltip_text.append(f"<b>Targa:</b> {targa}")
                    
                    if record['flotta']:
                        tooltip_text.append(f"<b>Flotta:</b> {record['flotta']}")
                    
                    if record['entrata']:
                        tooltip_text.append(f"<b>Data Entrata:</b> {record['entrata']}")
                        
                    if record['data_incarico']:
                        tooltip_text.append(f"<b>Data Incarico:</b> {record['data_incarico']}")
                    
                    if record['data_autorizzazione']:
                        tooltip_text.append(f"<b>Data Autorizzazione:</b> {record['data_autorizzazione']}")
                    
                    if record['stato']:
                        tooltip_text.append(f"<b>Stato:</b> {record['stato']}")
                    
                    if record['ditta']:
                        tooltip_text.append(f"<b>Ditta:</b> {record['ditta']}")
                    
                    # Add Carrozzeria dates if they exist
                    if record['inizio_carr'] or record['fine_carr']:
                        carr_dates = []
                        if record['inizio_carr']:
                            carr_dates.append(f"Inizio: {record['inizio_carr']}")
                        if record['fine_carr']:
                            carr_dates.append(f"Fine: {record['fine_carr']}")
                        if carr_dates:
                            tooltip_text.append(f"<b>Lavorazione Carr.:</b> {' | '.join(carr_dates)}")
                    
                    # Add Meccanica dates if they exist
                    if record['inizio_mecc'] or record['fine_mecc']:
                        mecc_dates = []
                        if record['inizio_mecc']:
                            mecc_dates.append(f"Inizio: {record['inizio_mecc']}")
                        if record['fine_mecc']:
                            mecc_dates.append(f"Fine: {record['fine_mecc']}")
                        if mecc_dates:
                            tooltip_text.append(f"<b>Lavorazione Mecc.:</b> {' | '.join(mecc_dates)}")
                    
                    return "<br>".join(tooltip_text)
                    
                return "Nessun record trovato"
        except Exception as e:
            print(f"Tooltip error: {str(e)}")  # Log the error
            return "Info non disponibile" 