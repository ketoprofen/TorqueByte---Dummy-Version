from PyQt5.QtWidgets import (QTabWidget, QPushButton, QHBoxLayout, QWidget, 
                             QAction, QMenuBar, QMessageBox, QApplication, QDialog, QVBoxLayout, 
                             QLabel, QTextEdit, QScrollArea)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QIcon, QPixmap
import configparser
import os
import json
import sys

class AboutDialog(QDialog):
    """About dialog showing program information"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Informazioni su TorqueByte")
        self.setFixedSize(800, 650)
        self.setModal(True)
        
        layout = QVBoxLayout()
        
        # Program title
        title_label = QLabel("TorqueByte")
        title_label.setStyleSheet("font-size: 22px; font-weight: bold; margin: 15px; color: #2c3e50;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Version info
        try:
            with open('version.json', 'r') as f:
                version_data = json.load(f)
            version_text = f"Versione: {version_data.get('version', 'N/A')}\n"
            version_text += f"Data Build: {version_data.get('build_date', 'N/A')}\n"
            version_text += f"Piattaforma: {version_data.get('build_platform', 'N/A')}"
        except:
            version_text = "Versione: 1.2.7\nData Build: 2025-01-20\nPiattaforma: win32"
        
        version_label = QLabel(version_text)
        version_label.setStyleSheet("font-size: 14px; margin: 15px; background-color: #f8f9fa; padding: 12px; border-radius: 4px;")
        version_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(version_label)
        
        # Description
        description = """Sistema di gestione database B2B per la gestione di:
• Inserimento dati e lavorazioni
• Monitoraggio stato lavorazioni e flotta
• Statistiche avanzate e reportistica
• Export/Import dati in formato Excel
• Server web integrato per accesso remoto
• Backup automatico del database
• Configurazione sistema multi-utente"""
        
        desc_label = QLabel(description)
        desc_label.setStyleSheet("font-size: 12px; margin: 20px; line-height: 1.4; color: #555;")
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)
        
        # Copyright
        copyright_label = QLabel("© 2025 TorqueByte. Tutti i diritti riservati.")
        copyright_label.setStyleSheet("font-size: 11px; margin: 15px; color: #777; font-style: italic;")
        copyright_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(copyright_label)
        
        # Close button
        close_btn = QPushButton("Chiudi")
        close_btn.setStyleSheet("QPushButton { padding: 6px 20px; background-color: #3498db; color: white; border: none; border-radius: 4px; } QPushButton:hover { background-color: #2980b9; }")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
        
        self.setLayout(layout)

class HelpDialog(QDialog):
    """Help dialog with usage instructions"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Aiuto - Come usare TorqueByte")
        self.setFixedSize(800, 650)
        self.setModal(True)
        
        layout = QVBoxLayout()
        
        # Title
        title_label = QLabel("Guida all'uso di TorqueByte")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold; margin: 15px; color: #2c3e50;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Help content
        help_text = """
<h3>🔐 ACCESSO AL SISTEMA</h3>
<p>• Utilizza le credenziali fornite dall'amministratore per accedere<br>
• I permessi dipendono dal ruolo utente assegnato</p>

<h3>📋 GESTIONE TAB</h3>
<p>• <b>Chiudere tab:</b> Clicca sulla X accanto al nome del tab<br>
• <b>Riaprire tab:</b> Menu Windows → "Apri Tab [nome]"<br>
• <b>Riordinare tab:</b> Trascina i tab per riordinarli<br>
• I tab chiusi vengono salvati automaticamente</p>

<h3>📊 FUNZIONALITÀ PRINCIPALI</h3>
<p><b>Inserimento Dati:</b> Aggiunta nuove lavorazioni e commesse<br>
<b>Stato Lavorazioni:</b> Monitoraggio avanzamento lavori<br>
<b>Stato Flotta:</b> Gestione e controllo veicoli<br>
<b>Statistiche:</b> Analisi dati e reportistica<br>
<b>Export Dati:</b> Esportazione in Excel e importazione<br>
<b>Server Web:</b> Accesso remoto via browser<br>
<b>Configurazione:</b> Impostazioni sistema<br>
<b>Backup:</b> Salvataggio automatico database</p>

<h3>🔧 CONSIGLI UTILI</h3>
<p>• Utilizza Ctrl+F per cercare rapidamente nei dati<br>
• I backup vengono creati automaticamente ogni giorno<br>
• Il server web permette accesso da altri dispositivi<br>
• Le modifiche vengono salvate automaticamente</p>

<h3>⚠️ RISOLUZIONE PROBLEMI</h3>
<p>• <b>Connessione database:</b> Verifica la connessione di rete<br>
• <b>Permessi negati:</b> Contatta l'amministratore<br>
• <b>Crash applicazione:</b> Controlla i log nella cartella logs/<br>
• <b>Performance lente:</b> Chiudi tab non utilizzati</p>

<h3>📞 SUPPORTO</h3>
<p>Per assistenza tecnica o problemi, contatta l'amministratore del sistema.</p>
        """
        
        # Scrollable text area
        text_area = QTextEdit()
        text_area.setHtml(help_text)
        text_area.setReadOnly(True)
        text_area.setStyleSheet("QTextEdit { font-size: 12px; background-color: #f8f9fa; border: 1px solid #ddd; border-radius: 4px; padding: 15px; }")
        layout.addWidget(text_area)
        
        # Close button
        close_btn = QPushButton("Chiudi")
        close_btn.setStyleSheet("QPushButton { padding: 6px 20px; background-color: #3498db; color: white; border: none; border-radius: 4px; } QPushButton:hover { background-color: #2980b9; }")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
        
        self.setLayout(layout)

# CloseableTabBar class removed - using standard QTabWidget close functionality


class CloseableTabWidget(QTabWidget):
    """Custom tab widget with closeable tabs and reopen functionality"""
    
    tabCloseRequested = pyqtSignal(int, str)  # index, tab_name
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Use standard tab bar with close buttons
        self.setTabsClosable(True)
        self.setMovable(True)
        
        # Connect the built-in QTabWidget signal to our handler
        super().tabCloseRequested.connect(self._on_tab_close_requested)
        
        # Store for closed tabs
        self.closed_tabs = {}  # {tab_name: (widget, was_visible)}
        
        # Reference to tab manager for saving state
        self.tab_manager = None
        
        # Set tab styling
        self.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #cccccc;
                border-radius: 4px;
                background-color: #f9f9f9;
                padding: 5px;
            }
        """)
    
    def _on_tab_close_requested(self, index):
        """Handle tab close request"""
        if index >= 0 and index < self.count():
            tab_widget = self.widget(index)
            tab_name = self.tabText(index)
            
            # Store the tab for potential reopening
            self.closed_tabs[tab_name] = (tab_widget, True)
            
            # Remove from tab widget but don't delete the widget
            self.removeTab(index)
            
            # Hide the widget to save resources
            tab_widget.hide()
            
            print(f"Tab '{tab_name}' closed and stored for reopening")
            
            # Save the tab state to database
            if self.tab_manager:
                self.tab_manager.save_tab_state()
            else:
                print("⚠️ Warning: No tab manager reference - tab state not saved")
    
    def reopen_tab(self, tab_name):
        """Reopen a previously closed tab"""
        if tab_name in self.closed_tabs:
            widget, was_visible = self.closed_tabs[tab_name]
            
            # Re-add the tab
            index = self.addTab(widget, tab_name)
            
            # Show the widget
            widget.show()
            
            # Remove from closed tabs
            del self.closed_tabs[tab_name]
            
            # Switch to the reopened tab
            self.setCurrentIndex(index)
            
            print(f"Tab '{tab_name}' reopened")
            
            # Save the tab state to database
            if self.tab_manager:
                self.tab_manager.save_tab_state()
            else:
                print("⚠️ Warning: No tab manager reference - tab state not saved")
            
            return True
        return False
    
    def get_closed_tabs(self):
        """Get list of closed tab names"""
        return list(self.closed_tabs.keys())
    
    def is_tab_open(self, tab_name):
        """Check if a tab is currently open"""
        for i in range(self.count()):
            if self.tabText(i) == tab_name:
                return True
        return False


class TabManager:
    """Manages tab lifecycle and state persistence"""
    
    def __init__(self, main_window, tab_widget):
        self.main_window = main_window
        self.tab_widget = tab_widget
        self.config_file = 'config.ini'
        
        # Set back-reference so tab widget can call save_tab_state
        self.tab_widget.tab_manager = self
        
        # Define all possible tabs with their creation functions
        self.tab_definitions = {
            '📝 Inserimento Dati': {
                'permission': 'inserimento_dati',
                'create_func': self._create_inserimento_dati_tab,
                'attribute': 'inserimento_dati_tab'
            },
            '📋 Stato Lavorazioni': {
                'permission': 'stato_lavorazioni',
                'create_func': self._create_stato_lavorazioni_tab,
                'attribute': 'stato_lavorazioni_tab'
            },
            '🚗 Stato Lavorazioni 2': {
                'permission': 'stato_lavorazioni_2',
                'create_func': self._create_stato_lavorazioni_2_tab,
                'attribute': 'stato_lavorazioni_2_tab'
            },
            '📤 Export Dati': {
                'permission': 'export_excels',
                'create_func': self._create_export_excels_tab,
                'attribute': 'file_operations_tab'
            },
            'ℹ️ Info e Aggiornamenti': {
                'permission': 'info_aggiornamenti',
                'create_func': self._create_info_aggiornamenti_tab,
                'attribute': 'info_aggiornamenti_tab'
            }
        }
    
    def create_initial_tabs(self, permissions):
        """Create initial tabs based on permissions and saved state"""
        # Load saved tab state
        closed_tabs = self.load_tab_state()
        
        for tab_name, tab_def in self.tab_definitions.items():
            permission = tab_def['permission']
            
            if permission in permissions:
                # Create the tab
                tab_widget = tab_def['create_func']()
                
                if tab_widget:
                    # Set the tab as an attribute on main window
                    setattr(self.main_window, tab_def['attribute'], tab_widget)
                    
                    # Check if this tab should be closed initially
                    if tab_name in closed_tabs:
                        # Add to closed tabs instead of showing
                        self.tab_widget.closed_tabs[tab_name] = (tab_widget, False)
                        tab_widget.hide()
                    else:
                        # Add the tab normally
                        self.tab_widget.addTab(tab_widget, tab_name)
    
    def save_tab_state(self):
        """Save current tab state to database"""
        try:
            from database_config import get_db_config
            db_config = get_db_config()
            
            print(f"🔍 DEBUG: Saving tab state...")
            print(f"   - db_config available: {db_config is not None}")
            print(f"   - main_window available: {self.main_window is not None}")
            print(f"   - logged_in_user exists: {hasattr(self.main_window, 'logged_in_user') if self.main_window else False}")
            if self.main_window and hasattr(self.main_window, 'logged_in_user'):
                print(f"   - logged_in_user value: {self.main_window.logged_in_user}")
            
            closed_tabs = list(self.tab_widget.get_closed_tabs())
            print(f"   - Tabs to mark as closed: {closed_tabs}")
            
            if db_config and hasattr(self.main_window, 'logged_in_user'):
                # Save each tab state to database
                for tab_name in closed_tabs:
                    db_config.save_tab_state(self.main_window.logged_in_user, tab_name, True)
                
                # Mark other tabs as open
                for tab_name in self.tab_definitions.keys():
                    if tab_name not in closed_tabs:
                        db_config.save_tab_state(self.main_window.logged_in_user, tab_name, False)
                
                print(f"✅ Tab state saved to database for user: {self.main_window.logged_in_user}")
                
            else:
                # Fallback to config file
                print(f"🔄 Using config.ini fallback for saving...")
                config = configparser.ConfigParser()
                if os.path.exists(self.config_file):
                    config.read(self.config_file)
                
                if 'TabState' not in config:
                    config.add_section('TabState')
                
                # Save closed tabs
                config.set('TabState', 'closed_tabs', ','.join(closed_tabs))
                
                with open(self.config_file, 'w') as f:
                    config.write(f)
                    
                print(f"✅ Tab state saved to config.ini (fallback): {closed_tabs}")
                
        except Exception as e:
            print(f"❌ Error saving tab state: {e}")
            import traceback
            traceback.print_exc()
    
    def load_tab_state(self):
        """Load tab state from database"""
        try:
            from database_config import get_db_config
            db_config = get_db_config()
            
            print(f"🔍 DEBUG: Loading tab state...")
            print(f"   - db_config available: {db_config is not None}")
            print(f"   - main_window available: {self.main_window is not None}")
            print(f"   - logged_in_user exists: {hasattr(self.main_window, 'logged_in_user') if self.main_window else False}")
            if self.main_window and hasattr(self.main_window, 'logged_in_user'):
                print(f"   - logged_in_user value: {self.main_window.logged_in_user}")
            
            if db_config and hasattr(self.main_window, 'logged_in_user'):
                # Load from database
                closed_tabs = db_config.get_closed_tabs(self.main_window.logged_in_user)
                print(f"✅ Tab state loaded from database for user: {self.main_window.logged_in_user}")
                print(f"   - Closed tabs: {closed_tabs}")
                return closed_tabs
            else:
                # Fallback to config file
                print(f"🔄 Using config.ini fallback...")
                config = configparser.ConfigParser()
                if os.path.exists(self.config_file):
                    config.read(self.config_file)
                    
                    if 'TabState' in config and 'closed_tabs' in config['TabState']:
                        closed_tabs_str = config.get('TabState', 'closed_tabs')
                        if closed_tabs_str:
                            print(f"✅ Tab state loaded from config.ini (fallback): {closed_tabs_str}")
                            return closed_tabs_str.split(',')
                
                print(f"✅ No tab state found, using defaults")
                return []
                
        except Exception as e:
            print(f"❌ Error loading tab state: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def create_windows_menu(self, menu_bar):
        """Create Windows menu for reopening closed tabs"""
        windows_menu = menu_bar.addMenu('&Windows')
        
        def update_windows_menu():
            windows_menu.clear()
            
            closed_tabs = self.tab_widget.get_closed_tabs()
            if closed_tabs:
                for tab_name in closed_tabs:
                    action = QAction(f"Apri Tab {tab_name}", self.main_window)
                    action.triggered.connect(lambda checked, name=tab_name: self.tab_widget.reopen_tab(name))
                    windows_menu.addAction(action)
            else:
                no_closed_action = QAction("Nessun tab chiuso", self.main_window)
                no_closed_action.setEnabled(False)
                windows_menu.addAction(no_closed_action)
        
        # Update menu when it's about to show
        windows_menu.aboutToShow.connect(update_windows_menu)
        
        return windows_menu
    
    def create_help_menu(self, menu_bar):
        """Create Help menu with About and Help sections"""
        help_menu = menu_bar.addMenu('&Aiuto')
        
        # About action
        about_action = QAction("&Informazioni su TorqueByte", self.main_window)
        about_action.setShortcut("F1")
        about_action.triggered.connect(self.show_about_dialog)
        help_menu.addAction(about_action)
        
        # Separator
        help_menu.addSeparator()
        
        # Help action
        help_action = QAction("&Guida all'uso", self.main_window)
        help_action.setShortcut("Ctrl+H")
        help_action.triggered.connect(self.show_help_dialog)
        help_menu.addAction(help_action)
        
        return help_menu
    
    def show_about_dialog(self):
        """Show the About dialog"""
        dialog = AboutDialog(self.main_window)
        dialog.exec_()
    
    def show_help_dialog(self):
        """Show the Help dialog"""
        dialog = HelpDialog(self.main_window)
        dialog.exec_()
    
    # Tab creation functions (these will create the actual tab widgets)
    def _create_inserimento_dati_tab(self):
        try:
            from inserimento_dati import InserimentoDati
            return InserimentoDati(self.main_window.conn, self.main_window.logged_in_user, main_window=self.main_window)
        except Exception as e:
            print(f"Error creating Inserimento Dati tab: {e}")
            return None
    
    def _create_stato_lavorazioni_tab(self):
        try:
            from stato_lavorazioni_simple import StatoLavorazioniSimpleTab
            return StatoLavorazioniSimpleTab(self.main_window.conn, main_window=self.main_window)
        except Exception as e:
            print(f"Error creating Stato Lavorazioni tab: {e}")
            return None
    
    def _create_stato_lavorazioni_2_tab(self):
        try:
            from stato_lavorazioni_2 import StatoLavorazioniFlottaTab
            return StatoLavorazioniFlottaTab(self.main_window.conn, main_window=self.main_window)
        except Exception as e:
            print(f"Error creating Stato Lavorazioni (Flotta) tab: {e}")
            return None
    
    def _create_export_excels_tab(self):
        try:
            from PyQt5.QtWidgets import QWidget
            from data_exporter_importer import DataExporterImporter
            
            # Create the data exporter/importer
            self.main_window.data_exporter_importer = DataExporterImporter(self.main_window)
            
            # Create the file operations tab widget
            file_operations_tab = QWidget()
            self.main_window.setup_file_operations_tab_for_widget(file_operations_tab)
            return file_operations_tab
        except Exception as e:
            print(f"Error creating Export Excels tab: {e}")
            return None
    
    def _create_info_aggiornamenti_tab(self):
        try:
            from info_aggiornamenti_tab import InfoAggiornamenti
            return InfoAggiornamenti(self.main_window.conn, self.main_window.logged_in_user, self.main_window.user_role)
        except Exception as e:
            print(f"Error creating Info e Aggiornamenti tab: {e}")
            return None
