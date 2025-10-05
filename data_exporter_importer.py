import pandas as pd
from PyQt5.QtWidgets import QFileDialog, QMessageBox
from datetime import datetime, timedelta
import os
from collections import OrderedDict
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from copy import copy

class DataExporterImporter:
    def __init__(self, parent):
        self.parent = parent

    def get_date_filter_params_all_data(self):
        """Get date range parameters for Export All Data option"""
        try:
            # Get from date components
            day_from = self.parent.day_from_combo_all.currentText()
            month_from = self.parent.month_from_combo_all.currentText()
            year_from = self.parent.year_from_combo_all.currentText()
            
            # Get to date components
            day_to = self.parent.day_to_combo_all.currentText()
            month_to = self.parent.month_to_combo_all.currentText()
            year_to = self.parent.year_to_combo_all.currentText()
            
            # Build from date
            if day_from == "Tutto" and month_from == "Tutto":
                date_from = f"01/01/{year_from}"
            elif day_from == "Tutto":
                month_num = month_from.split(" - ")[0]
                date_from = f"01/{month_num}/{year_from}"
            elif month_from == "Tutto":
                date_from = f"{day_from}/01/{year_from}"
            else:
                month_num = month_from.split(" - ")[0]
                date_from = f"{day_from}/{month_num}/{year_from}"
            
            # Build to date  
            if day_to == "Tutto" and month_to == "Tutto":
                date_to = f"31/12/{year_to}"
            elif day_to == "Tutto":
                month_num = month_to.split(" - ")[0]
                # Get last day of month
                import calendar
                last_day = calendar.monthrange(int(year_to), int(month_num))[1]
                date_to = f"{str(last_day).zfill(2)}/{month_num}/{year_to}"
            elif month_to == "Tutto":
                date_to = f"{day_to}/12/{year_to}"
            else:
                month_num = month_to.split(" - ")[0]
                date_to = f"{day_to}/{month_num}/{year_to}"
                
            return date_from, date_to
        except Exception as e:
            print(f"Error getting date filter params for all data: {e}")
            # Fallback to year-only filtering
            current_year = datetime.now().year
            return f"01/01/{current_year}", f"31/12/{current_year}"
    
    def get_date_filter_params_flotta(self):
        """Get date range parameters for Export by Flotta option"""
        try:
            # Get from date components
            day_from = self.parent.day_from_combo.currentText()
            month_from = self.parent.month_from_combo.currentText()
            year_from = self.parent.year_from_combo.currentText()
            
            # Get to date components
            day_to = self.parent.day_to_combo.currentText()
            month_to = self.parent.month_to_combo.currentText()
            year_to = self.parent.year_to_combo.currentText()
            
            # Build from date
            if day_from == "Tutto" and month_from == "Tutto":
                date_from = f"01/01/{year_from}"
            elif day_from == "Tutto":
                month_num = month_from.split(" - ")[0]
                date_from = f"01/{month_num}/{year_from}"
            elif month_from == "Tutto":
                date_from = f"{day_from}/01/{year_from}"
            else:
                month_num = month_from.split(" - ")[0]
                date_from = f"{day_from}/{month_num}/{year_from}"
            
            # Build to date  
            if day_to == "Tutto" and month_to == "Tutto":
                date_to = f"31/12/{year_to}"
            elif day_to == "Tutto":
                month_num = month_to.split(" - ")[0]
                # Get last day of month
                import calendar
                last_day = calendar.monthrange(int(year_to), int(month_num))[1]
                date_to = f"{str(last_day).zfill(2)}/{month_num}/{year_to}"
            elif month_to == "Tutto":
                date_to = f"{day_to}/12/{year_to}"
            else:
                month_num = month_to.split(" - ")[0]
                date_to = f"{day_to}/{month_num}/{year_to}"
                
            return date_from, date_to
        except Exception as e:
            print(f"Error getting date filter params for flotta: {e}")
            # Fallback to year-only filtering
            current_year = datetime.now().year
            return f"01/01/{current_year}", f"31/12/{current_year}"

    def import_data(self):
        options = QFileDialog.Options()
        file_path, _ = QFileDialog.getOpenFileName(
            self.parent, "Importa Dati", "", "Excel Files (*.xlsx);;CSV Files (*.csv)", options=options
        )
        if not file_path:
            return

        try:
            # Load the excel or csv file
            if file_path.endswith('.xlsx'):
                df = pd.read_excel(file_path)
            elif file_path.endswith('.csv'):
                df = pd.read_csv(file_path)
            else:
                QMessageBox.warning(self.parent, 'Formato non supportato', 'Seleziona un file .xlsx o .csv')
                return
                
            required_columns = [
                'flotta','targa','modello','entrata','data_incarico','ditta','inizio_mecc','fine_mecc',
                'inizio_carr','fine_carr','pezzi_carr','stato','data_consegnata','note',
                'gg_entrata_data_incarico','prev_uscita','gg_inizio_meccanica','gg_inizio_carr',
                'gg_lavorazione_mecc','gg_lavorazione_carr','downtime'
            ]
            
            # Find matching columns
            def find_column(column_name):
                for col in df.columns:
                    if col.strip().lower() == column_name.lower():
                        return col
                return None
                
            column_mapping = {}
            for col in required_columns:
                mapped_col = find_column(col)
                if mapped_col:
                    column_mapping[col] = mapped_col
                    
            matched_columns = list(column_mapping.keys())
            missing_columns = [col for col in required_columns if col not in column_mapping]
            
            if missing_columns:
                print(f"Skipping missing columns: {missing_columns}")
                
            if not matched_columns:
                QMessageBox.warning(self.parent, 'Errore di formato', 'Nessuna colonna corrisponde ai dati richiesti.')
                return
            
            cursor = self.parent.conn.cursor()
            inserted_count = 0
            skipped_count = 0
            
            # Process each row in the dataframe
            for index, row in df.iterrows():
                try:
                    row_data = OrderedDict()
                    for col in required_columns:
                        if col in column_mapping:
                            value = row[column_mapping[col]]
                            if col in [
                                'entrata','data_incarico','inizio_mecc','fine_mecc',
                                'inizio_carr','fine_carr','data_consegnata','prev_uscita'
                            ]:
                                if isinstance(value, pd.Timestamp):
                                    value = value.strftime('%d/%m/%Y')
                                elif isinstance(value, str):
                                    try:
                                        parsed_date = pd.to_datetime(value, dayfirst=True)
                                        value = parsed_date.strftime('%d/%m/%Y')
                                    except Exception:
                                        value = None
                                else:
                                    value = None
                            elif col in [
                                'pezzi_carr','gg_entrata_data_incarico','gg_inizio_meccanica',
                                'gg_inizio_carr','gg_lavorazione_mecc','gg_lavorazione_carr','downtime'
                            ]:
                                if pd.isna(value) or value == '':
                                    value = None
                                else:
                                    try:
                                        value = int(float(value))
                                    except ValueError:
                                        value = None
                            else:
                                if pd.isna(value):
                                    value = None
                                else:
                                    value = str(value).strip()
                            row_data[col] = value
                            
                    required_fields = ['targa','entrata','data_incarico','stato']
                    if all(row_data.get(field) for field in required_fields):
                        columns = ', '.join(row_data.keys())
                        placeholders = ', '.join([f'%({col})s' for col in row_data.keys()])
                        sql = f"INSERT INTO dati ({columns}) VALUES ({placeholders})"
                        try:
                            cursor.execute(sql, row_data)
                            self.parent.conn.commit()
                            inserted_count += 1
                        except Exception as e:
                            self.parent.conn.rollback()
                            print(f"Error inserting record at row {index}: {e}")
                        skipped_count += 1
                    else:
                        print(f"Skipping record at row {index} due to missing required fields.")
                        skipped_count += 1
                
                except Exception as e:
                    print(f"Error processing row {index}: {e}")
                    skipped_count += 1
                    
            cursor.close()
            print(f"Successfully imported data with available columns: {matched_columns}")
            
            QMessageBox.information(
                self.parent,
                'Importazione completata',
                f'Dati importati con successo.\nNuovi record inseriti: {inserted_count}\nRecord saltati: {skipped_count}'
            )
            
            if (hasattr(self.parent, 'inserimento_dati_tab') and 
                hasattr(self.parent.inserimento_dati_tab.helper, 'load_recent_records')):
                self.parent.inserimento_dati_tab.helper.load_recent_records()
            
        except Exception as e:
            QMessageBox.warning(self.parent, 'Errore', str(e))

    def clean_column_names(self, df):
        clean_columns = []
        for col in df.columns:
            col_str = str(col)
            col_str = col_str.replace('[','(').replace(']',')').replace(':','-').replace('/','_').replace('.',' ')
            clean_columns.append(col_str)
        df.columns = clean_columns
        return df

    def map_stato_ditta(self, row):
        stato = row.get('stato', '')
        flotta = row.get('flotta', '')
        
        # Handle states 26 and 27 - ALL flottas map to "01 In Stock Luxardo"
        if stato == '26' or stato == '27' or (isinstance(stato, str) and (stato.startswith('26 ') or stato.startswith('27 '))):
            # For ALL flottas (including AUTOTORINO), map both 26 and 27 to "01 In Stock Luxardo"
            return '01 In Stock Luxardo'
        
        # Safely get ditta and flotta, ensuring they are strings
        ditta = row.get('ditta', '')
        ditta = str(ditta).upper() if ditta is not None else ''
        
        flotta = row.get('flotta', '')
        flotta = str(flotta).upper() if flotta is not None else ''

        if stato == 'Lavorazione Carr.':
            if ditta:
                if 'B2C' in ditta:
                    return '10 In Carr. 6 BC'
                elif 'ENTERPRISE' in ditta:
                    return '08 In Carr. 4 I'
                elif 'HPS' in ditta:
                    return '06 In Carr. 2 H'
                elif 'PIBO' in ditta:
                    return '07 In Carr. 3 P'
                elif 'RED' in ditta:
                    return '09 In Carr. 5 R'
                elif 'TOR' in ditta:
                    return '05 In Carr. 1 B'
                else:
                    # Fallback to flotta if ditta doesn't match any known company
                    if 'B2C' in flotta:
                        return '10 In Carr. 6 BC'
                    elif 'ENTERPRISE' in flotta:
                        return '08 In Carr. 4 I'
                    elif 'HPSV' in flotta:
                        return '06 In Carr. 2 H'
                    elif 'PIBO' in flotta:
                        return '07 In Carr. 3 P'
                    elif 'REDCAR' in flotta:
                        return '09 In Carr. 5 R'
                    elif 'B2B' in flotta:
                        return '05 In Carr. 1 B'
                    else:
                        return '05 In Carr. 1 B'  # Default if no match
            else:
                # If ditta is empty, try to determine from flotta
                if 'B2C' in flotta:
                    return '10 In Carr. 6 BC'
                elif 'ENTERPRISE' in flotta:
                    return '08 In Carr. 4 I'
                elif 'HPSV' in flotta:
                    return '06 In Carr. 2 H'
                elif 'PIBO' in flotta:
                    return '07 In Carr. 3 P'
                elif 'REDCAR' in flotta:
                    return '09 In Carr. 5 R'
                elif 'B2C' in flotta:
                    return '05 In Carr. 1 B'
                else:
                    return '05 In Carr. 1 B'  # Default if no match

        # Define base status mapping
        status_mapping = {
            'In Stock Luxardo': '01 In Stock Luxardo',
            'Attesa Perizia': '02 Attesa Perizia',
            'Attesa Autorizzazione': '03 Attesa Autorizz.',
            'Attesa Autoriz.': '03 Attesa Autorizz.',
            'attesa autorizzazione': '03 Attesa Autorizz.',
            'attesa autoriz': '03 Attesa Autorizz.',
            'attesa autorizz': '03 Attesa Autorizz.',
            '03 Attesa Autorizzazione': '03 Attesa Autorizz.',
            '03 Attesa Autoriz': '03 Attesa Autorizz.',
            '03 Attesa Autorizz': '03 Attesa Autorizz.',
            '03': '03 Attesa Autorizz.',
            'Iniziare Carr.': '04 Iniziare Carr.',
            'Attesa Ricambi': '11 Attesa Ricambi',
            'Iniziare Mecc.': '13 Iniziare Mecc.',
            'Lavorazione Mecc.': '14 In Meccanica',
            'Collaudo Mecc.': '15 Collaudo Mecc.',
            'Lavorazione Cerchi': '16 Rettifica cerchi',
            'Casa Madre': '18 In Casa Madre',
            'Altri Lavori': '17 Altri lavori',
            'Lavaggio': '19 Lavaggio',
            'Controllo Finale': '20 Controllo Finale',
            'Photoshooting': '21 Photoshooting',
            'Pronta': '22 Pronta Oggi',
            'Pronta da riconsegnare': '23 Pronta da riconsegnare',
            'Consegnata': '24 Riconsegnata lavorata',
            'Riconsegnata da Stock': '25 Riconsegnata da stock',
            'Non Autorizzata': '01 In Stock Luxardo',  # UNIVERSAL: ALL flottas map to 01
            'Gestione Altri Reparti': '01 In Stock Luxardo',  # UNIVERSAL: ALL flottas map to 01
            'Collaudo Carr.': '12 Collaudo Carr.',
        }
        
        # Universal mapping for ALL flottas - states 26/27 map to "01 In Stock Luxardo"
        status_mapping.update({
            '26': '01 In Stock Luxardo',
            '27': '01 In Stock Luxardo'
        })

        # Special handling for attesa autorizzazione
        if "attesa autorizzazione" in stato.lower() or "attesa autoriz" in stato.lower() or "autorizzazione" in stato.lower():
            return "03 Attesa Autorizz."

        return status_mapping.get(stato, stato)

    def format_date(self, date_str):
        """Format a date string to dd/mm/yyyy format"""
        if not date_str:
            return None
        try:
            # Try to parse the date with day first (European format)
            date_obj = pd.to_datetime(date_str, dayfirst=True)
            return date_obj.strftime('%d/%m/%Y')
        except Exception:
            # If parsing fails, return the original string
            return date_str

    def export_data(self):
        try:
            vehicle_status_counts = {}
            export_option = None
            try:
                if hasattr(self.parent, 'radio_export_all_data') and self.parent.radio_export_all_data.isChecked():
                    export_option = "Export All"
                elif hasattr(self.parent, 'radio_export_exclude_consegnata') and self.parent.radio_export_exclude_consegnata.isChecked():
                    export_option = "Export Exclude Consegnata"
                elif hasattr(self.parent, 'radio_export_only_consegnata') and self.parent.radio_export_only_consegnata.isChecked():
                    export_option = "Export Only Consegnata"
                elif hasattr(self.parent, 'radio_export_by_flotta') and self.parent.radio_export_by_flotta.isChecked():
                    export_option = "Export by Flotta"
                else:
                    export_option = "Export All"
            except Exception as e:
                print(f"Error checking radio buttons: {e}")
                export_option = "Export All"

            folder_path = QFileDialog.getExistingDirectory(self.parent, 'Seleziona cartella per salvare il file')
            if not folder_path:
                    return
            
            # Get current date and time in the required format
            current_date = datetime.now().strftime("%d/%m/%Y")
            current_time = datetime.now().strftime("%H:%M")
            current_datetime_filename = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # For "Export All", use a comprehensive query that includes all date fields
            if export_option == "Export All":
                query = """
                    SELECT id, flotta, provenienza, incarico_filiale, venduta, targa, telaio, modello, km, 
                    entrata, data_incarico, prev_uscita, ditta, 
                    inizio_mecc, fine_mecc, inizio_carr, fine_carr, pezzi_carr, stato, data_pronta, data_consegnata,
                    gg_entrata_data_incarico, gg_inizio_meccanica, 
                    gg_inizio_carr, gg_lavorazione_mecc, gg_lavorazione_carr, downtime, 
                    downtime_totale, attesa_ricambi_first, attesa_ricambi_recent, 
                    ricambi_ricevuti, data_non_autorizzata, data_gestione_altri_reparti, 
                    data_attesa_perizia, data_attesa_autorizzazione, data_iniziare_carr, 
                    data_iniziare_mecc, data_casa_madre, data_altri_lavori,  
                    data_pronta_da_riconsegnare, data_autorizzazione,
                    data_in_stock_luxardo, data_collaudo_carr, data_collaudo_mecc, 
                    data_lavaggio, data_controllo_finale, data_photoshooting, 
                    data_riconsegnata_da_stock, note
                    FROM dati
                """
                
                # Add date range filter for Export All
                try:
                    date_from, date_to = self.get_date_filter_params_all_data()
                    query += """ 
                        WHERE TO_DATE(entrata, 'DD/MM/YYYY') 
                        BETWEEN TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                    """
                    params = [date_from, date_to]
                except Exception as e:
                    print(f"Error getting date range for Export All: {e}")
                    params = []
                
                if " ORDER BY " not in query.upper():
                    query += " ORDER BY TO_DATE(entrata, 'DD/MM/YYYY') ASC"
                
                # Updated naming format: TorqueByte + date dd/mm/yyyy + time
                formatted_date = current_date.replace('/', '_')
                filename = f"TorqueByte_DabataseB2B_{formatted_date}_{current_time.replace(':', '_')}.xlsx"
                
            elif export_option == "Export Exclude Consegnata":
                query = """
                    SELECT id, flotta, provenienza, incarico_filiale, venduta, targa, telaio, modello, km, 
                    entrata, data_incarico, prev_uscita, ditta, 
                    inizio_mecc, fine_mecc, inizio_carr, fine_carr, pezzi_carr, stato, data_pronta, data_consegnata,
                    gg_entrata_data_incarico, gg_inizio_meccanica, 
                    gg_inizio_carr, gg_lavorazione_mecc, gg_lavorazione_carr, downtime, 
                    downtime_totale, attesa_ricambi_first, attesa_ricambi_recent, 
                    ricambi_ricevuti, data_non_autorizzata, data_gestione_altri_reparti, 
                    data_attesa_perizia, data_attesa_autorizzazione, data_iniziare_carr, 
                    data_iniziare_mecc, data_casa_madre, data_altri_lavori,  
                    data_pronta_da_riconsegnare, data_autorizzazione,
                    data_in_stock_luxardo, data_collaudo_carr, data_collaudo_mecc, 
                    data_lavaggio, data_controllo_finale, data_photoshooting, 
                    data_riconsegnata_da_stock, note
                    FROM dati
                    WHERE stato != %s
                """
                params = ['Consegnata']
                filename = f"DataBaseB2B_lavorazione_{current_datetime_filename}.xlsx"
            elif export_option == "Export Only Consegnata":
                query = """
                    SELECT id, flotta, targa, modello, entrata, data_incarico, ditta, 
                    inizio_mecc, fine_mecc, inizio_carr, fine_carr, pezzi_carr, stato, 
                    note, prev_uscita, gg_entrata_data_incarico, gg_inizio_meccanica, 
                    gg_inizio_carr, gg_lavorazione_mecc, gg_lavorazione_carr, downtime, 
                    downtime_totale, data_consegnata, attesa_ricambi_first, attesa_ricambi_recent, 
                    ricambi_ricevuti, data_non_autorizzata, data_gestione_altri_reparti, 
                    data_attesa_perizia, data_attesa_autorizzazione, data_iniziare_carr, 
                    data_iniziare_mecc, data_casa_madre, data_altri_lavori, data_pronta, 
                    data_pronta_da_riconsegnare, telaio, km, provenienza, incarico_filiale, venduta, data_autorizzazione,
                    data_in_stock_luxardo, data_collaudo_carr, data_collaudo_mecc, 
                    data_lavaggio, data_controllo_finale, data_photoshooting, 
                    data_riconsegnata_da_stock
                    FROM dati
                    WHERE stato = %s
                """
                params = ['Consegnata']
                filename = f"DataBaseB2B_consegnata_{current_datetime_filename}.xlsx"
            elif export_option == "Export by Flotta":
                try:
                    selected_flotta = self.parent.text_flotta_extrapolate.text().strip().upper()
                    if not selected_flotta:
                        QMessageBox.warning(self.parent, 'Errore', 'Per favore, inserisci la Flotta.')
                        return
                except Exception as e:
                    print(f"Error getting flotta text: {e}")
                    QMessageBox.warning(self.parent, 'Errore', 'Impossibile leggere il campo Flotta.')
                    return

                date_from, date_to = self.get_date_filter_params_flotta()
                
                query = """
                    SELECT id, flotta, targa, modello, entrata, data_incarico, ditta, 
                    inizio_mecc, fine_mecc, inizio_carr, fine_carr, pezzi_carr, stato, 
                    note, prev_uscita, gg_entrata_data_incarico, gg_inizio_meccanica, 
                    gg_inizio_carr, gg_lavorazione_mecc, gg_lavorazione_carr, downtime, 
                    downtime_totale, data_consegnata, attesa_ricambi_first, attesa_ricambi_recent, 
                    ricambi_ricevuti, data_non_autorizzata, data_gestione_altri_reparti, 
                    data_attesa_perizia, data_attesa_autorizzazione, data_iniziare_carr, 
                    data_iniziare_mecc, data_casa_madre, data_altri_lavori, data_pronta, 
                    data_pronta_da_riconsegnare, telaio, km, provenienza, incarico_filiale, venduta, data_autorizzazione,
                    data_in_stock_luxardo, data_collaudo_carr, data_collaudo_mecc, 
                    data_lavaggio, data_controllo_finale, data_photoshooting, 
                    data_riconsegnata_da_stock
                    FROM dati 
                    WHERE flotta ILIKE %s
                    AND TO_DATE(entrata, 'DD/MM/YYYY') 
                    BETWEEN TO_DATE(%s, 'DD/MM/YYYY') AND TO_DATE(%s, 'DD/MM/YYYY')
                """
                params = [f'%{selected_flotta}%', date_from, date_to]
                
                # Updated naming format: Presenze + flotta name + date dd/mm/yyyy + time
                formatted_date = current_date.replace('/', '_')
                filename = f"Presenze_{selected_flotta}_{formatted_date}_{current_time.replace(':', '_')}.xlsx"
            else:
                filename = f"DataBaseB2B_Complete_{current_datetime_filename}.xlsx"
                
            try:
                # Use a context manager to ensure proper connection handling
                if export_option == "Export All" or export_option == "Export Exclude Consegnata" or export_option == "Export Only Consegnata":
                    cursor = self.parent.conn.cursor()
                    cursor.execute(query, params)
                    columns = [desc[0] for desc in cursor.description]
                    rows = cursor.fetchall()
                    df = pd.DataFrame(rows, columns=columns)
                    
                    # Format all date columns to dd/mm/yyyy
                    date_columns = [
                        'entrata', 'data_incarico', 'inizio_mecc', 'fine_mecc', 'inizio_carr', 
                        'fine_carr', 'prev_uscita', 'data_consegnata', 'attesa_ricambi_first', 
                        'attesa_ricambi_recent', 'ricambi_ricevuti', 'data_non_autorizzata', 
                        'data_gestione_altri_reparti', 'data_attesa_perizia', 'data_attesa_autorizzazione', 
                        'data_iniziare_carr', 'data_iniziare_mecc', 'data_casa_madre', 'data_altri_lavori', 
                        'data_pronta', 'data_pronta_da_riconsegnare', 'data_autorizzazione', 'data_in_stock_luxardo', 
                        'data_collaudo_carr', 'data_collaudo_mecc', 'data_lavaggio', 'data_controllo_finale', 
                        'data_photoshooting', 'data_riconsegnata_da_stock'
                    ]
                    
                    for col in date_columns:
                        if col in df.columns:
                            df[col] = df[col].apply(lambda x: self.format_date(x) if x else None)
                    
                    try:
                        record_photos = {}
                        photo_query = "SELECT record_id, photo_path FROM photos"
                        cursor.execute(photo_query)
                        for record_id, photo_path in cursor.fetchall():
                            if record_id not in record_photos:
                                record_photos[record_id] = []
                            record_photos[record_id].append(photo_path)
                        df['photo_paths'] = df['id'].map(lambda idx: ', '.join(record_photos.get(idx, [])))
                    except Exception as e:
                        print(f"Error fetching photos: {e}")
                    
                    cursor.close()
                elif export_option == "Export by Flotta":
                    cursor = self.parent.conn.cursor()
                    cursor.execute(query, params)
                    columns = [desc[0] for desc in cursor.description]
                    rows = cursor.fetchall()
                    df = pd.DataFrame(rows, columns=columns)
                    flotta = self.parent.text_flotta_extrapolate.text().strip().upper()
                    current_date = datetime.now().strftime("%d/%m/%Y")
                    current_time = datetime.now().strftime("%H:%M")
                    # Base status columns
                    status_columns = [
                        '01 In Stock Luxardo','02 Attesa Perizia','03 Attesa Autorizz.',
                        '04 Iniziare Carr.','05 In Carr. 1 B','06 In Carr. 2 H',
                        '07 In Carr. 3 P','08 In Carr. 4 I','09 In Carr. 5 R',
                        '10 In Carr. 6 BC','11 Attesa Ricambi','12 Collaudo Carr.',
                        '13 Iniziare Mecc.','14 In Meccanica','15 Collaudo Mecc.',
                        '16 Rettifica cerchi','17 Altri lavori','18 In Casa Madre',
                        '19 Lavaggio','20 Controllo Finale','21 Photoshooting','22 Pronta Oggi',
                        '23 Pronta da riconsegnare','24 Riconsegnata lavorata','25 Riconsegnata da stock'
                    ]
                    
                    # States 26/27 are handled as "01 In Stock Luxardo" for ALL flottas
                    new_df = pd.DataFrame()
                    new_df['Targa'] = df['targa']
                    new_df['Telaio'] = df['telaio'].fillna('')
                    new_df['Modello'] = df['modello']
                    new_df['km'] = df['km'].fillna('')
                    new_df['Provenienza'] = df['provenienza'].fillna('')
                    new_df['Incarico Filiale'] = df['incarico_filiale'].fillna('')
                    new_df['Venduta'] = df['venduta'].apply(lambda x: 'SI' if x == 'Sì' else ('NO' if x == 'No' else ''))
                    new_df['Data Arrivo'] = df['entrata'].apply(lambda x: self.format_date(x) if x else None)
                    new_df['Data Autorizzazione'] = df['data_autorizzazione'].apply(lambda x: self.format_date(x) if x else None).fillna('')
                    # For AUTOTORINO, use database values; for others, use None (will be calculated with Excel formula)
                    if selected_flotta.upper() == 'AUTOTORINO':
                        new_df['Previsto Fine Lavori'] = df['prev_uscita'].apply(lambda x: self.format_date(x) if x else None)
                    else:
                        new_df['Previsto Fine Lavori'] = None  # Will be calculated with Excel formula
                    new_df['Data fine Lavori'] = df['data_pronta'].apply(lambda x: self.format_date(x) if x else None)
                    new_df['Data Consegna'] = df['data_consegnata'].apply(lambda x: self.format_date(x) if x else None)
                    new_df['Tempo in RC'] = None  # Initialize as None, will be filled with Excel formula
                    today = datetime.now().date()
                    
                    # Remove the Python calculation for Tempo in RC and Previsto Fine Lavori since we'll use Excel formula
                    # The formula will be added when writing to Excel
                    
                    new_df['Stato'] = df['stato']
                    for status in status_columns:
                        vehicle_status_counts[status] = 0
                    
                    # Update status values in the dataframe with the mapped values
                    for i, rowx in df.iterrows():
                        try:
                            # Ensure flotta is available in the row for mapping
                            if 'flotta' not in rowx.index:
                                rowx['flotta'] = selected_flotta
                            
                            mapped_status = self.map_stato_ditta(rowx)
                            if mapped_status:
                                vehicle_status_counts[mapped_status] = vehicle_status_counts.get(mapped_status, 0) + 1
                                new_df.at[i, 'Stato'] = mapped_status
                                
                                # Silent mapping for all flottas - respects flotta-specific rules
                        except Exception as e:
                            print(f"Error mapping status for row {i}: {e}")
                            continue
                    
                    # Safety check for ALL flottas - ensure consistent stato mapping (26/27 → 01)
                    mapped_count = 0
                    flotta_upper = selected_flotta.upper()
                    
                    for i in new_df.index:
                        original_stato = str(new_df.at[i, 'Stato'])
                        
                        # For ALL flottas, map 26/27 to "01 In Stock Luxardo"
                        if (original_stato.startswith('26') or original_stato.startswith('27') or 
                            'non autorizzata' in original_stato.lower() or 
                            'gestione altri reparti' in original_stato.lower()):
                            new_df.at[i, 'Stato'] = '01 In Stock Luxardo'
                            mapped_count += 1
                            # Update counts
                            if original_stato in vehicle_status_counts:
                                vehicle_status_counts[original_stato] -= 1
                                if vehicle_status_counts[original_stato] <= 0:
                                    del vehicle_status_counts[original_stato]
                            vehicle_status_counts['01 In Stock Luxardo'] = vehicle_status_counts.get('01 In Stock Luxardo', 0) + 1
                    
                    # Remove any remaining 26/27 stati from counts for ALL flottas
                    total_moved = 0
                    stati_to_remove = [k for k in vehicle_status_counts.keys() if k.startswith('26') or k.startswith('27')]
                    for stato in stati_to_remove:
                        count = vehicle_status_counts.pop(stato, 0)
                        vehicle_status_counts['01 In Stock Luxardo'] = vehicle_status_counts.get('01 In Stock Luxardo', 0) + count
                        total_moved += count
                    
                    # Report mapping activity for transparency
                    if mapped_count > 0 or total_moved > 0:
                        print(f"{selected_flotta}: Mapped {mapped_count} records with stati 26/27 to '01 In Stock Luxardo'")
                        
                    # Sort by Stato column to order the data in the file
                    # Create a simple sort key based on the mapped stato values
                    def create_sort_key(stato):
                        if not stato:
                            return '99'
                        
                        # Extract numeric prefix if exists
                        if ' ' in str(stato) and str(stato).split(' ')[0].isdigit():
                            return str(stato).split(' ')[0].zfill(2)  # Pad with zeros for proper sorting
                        return '99'  # Default for states without numeric prefix
                    
                    # Add the sort key and sort
                    new_df['sort_key'] = new_df['Stato'].apply(create_sort_key)
                    new_df = new_df.sort_values('sort_key')
                    
                    # Remove the temporary sort key column
                    new_df = new_df.drop(columns=['sort_key'])
                    
                    df = new_df
                    cursor.close()
                else:
                    # Silently handle other cases
                    try:
                        df = pd.read_sql_query(query, self.parent.conn, params=params)
                        
                        # Format all date columns to dd/mm/yyyy
                        date_columns = [
                            'entrata', 'data_incarico', 'inizio_mecc', 'fine_mecc', 'inizio_carr', 
                            'fine_carr', 'prev_uscita', 'data_consegnata', 'attesa_ricambi_first', 
                            'attesa_ricambi_recent', 'ricambi_ricevuti', 'data_non_autorizzata', 
                            'data_gestione_altri_reparti', 'data_attesa_perizia', 'data_attesa_autorizzazione', 
                            'data_iniziare_carr', 'data_iniziare_mecc', 'data_casa_madre', 'data_altri_lavori', 
                            'data_pronta', 'data_pronta_da_riconsegnare', 'data_autorizzazione', 'data_in_stock_luxardo', 
                            'data_collaudo_carr', 'data_collaudo_mecc', 'data_lavaggio', 'data_controllo_finale', 
                            'data_photoshooting', 'data_riconsegnata_da_stock'
                        ]
                        
                        for col in date_columns:
                            if col in df.columns:
                                df[col] = df[col].apply(lambda x: self.format_date(x) if x else None)
                    except Exception as e:
                        # Create an empty DataFrame if there's an error
                        print(f"Error executing SQL query: {e}")
                        df = pd.DataFrame()
            except Exception as e:
                print(f"Error processing data: {e}")
                QMessageBox.warning(self.parent, 'Errore', f'Errore nel recupero dei dati: {str(e)}')
                return
            
            if df.empty:
                QMessageBox.information(self.parent, 'Nessun dato', 'Nessun dato trovato per i criteri selezionati.')
                return
                
            try:
                if 'id' in df.columns and export_option != "Export by Flotta":
                    df = df.drop(columns=['id'])
                
                # Clean data_autorizzazione for initial states 01, 02, 03 for all export options
                df = self.clean_data_autorizzazione_for_initial_states(df)
                
                df = self.clean_column_names(df)
                full_filename = os.path.join(folder_path, filename)
                if export_option == "Export by Flotta":
                    self.create_flotta_excel(df, full_filename, flotta, vehicle_status_counts)
                else:
                    with pd.ExcelWriter(full_filename, engine='openpyxl') as writer:
                        df.to_excel(writer, index=False, sheet_name='Dati')
                        self.apply_excel_formatting(writer, df)
                QMessageBox.information(self.parent, 'Successo', f'Dati esportati nel file {full_filename}')
            except Exception as e:
                QMessageBox.warning(self.parent, 'Errore', f'Si è verificato un errore durante la creazione del file Excel: {str(e)}')
                print(f"Error creating Excel file: {e}")
        except Exception as e:
            QMessageBox.warning(self.parent, 'Errore', f'Si è verificato un errore durante l\'esportazione: {str(e)}')
            print(f"Export error: {e}")

    def apply_excel_formatting(self, writer, df):
        worksheet = writer.sheets['Dati']
        header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        for col_idx, column in enumerate(df.columns, 1):
            cell = worksheet.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            cell.border = border
            max_length = max(df[column].astype(str).map(len).max(), len(column)) + 2
            worksheet.column_dimensions[cell.column_letter].width = min(max_length, 50)
        for row_idx in range(2, len(df) + 2):
            for col_idx in range(1, len(df.columns) + 1):
                cell = worksheet.cell(row=row_idx, column=col_idx)
                cell.border = border
                if df.columns[col_idx-1] == 'stato':
                    stato_value = cell.value
                    if stato_value == 'Consegnata':
                        cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
                    elif stato_value == 'Attesa Ricambi':
                        cell.fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
                    elif stato_value == 'Non Autorizzata':
                        cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
                if df.columns[col_idx-1] in ['flotta','targa','stato','venduta']:
                    cell.alignment = Alignment(horizontal='center', vertical='center')
                if df.columns[col_idx-1] in ['km','pezzi_carr','downtime','downtime_totale']:
                    cell.alignment = Alignment(horizontal='right', vertical='center')
                
                # Center align values in column M (13th column)
                if get_column_letter(col_idx) == 'M':
                    cell.alignment = Alignment(horizontal='center', vertical='center')
        worksheet.freeze_panes = 'A2'

    def create_flotta_excel(self, df, filename, flotta, vehicle_status_counts):
        try:
            # Data is already cleaned for data_autorizzazione by the caller
            workbook = openpyxl.Workbook()
            worksheet = workbook.active
            worksheet.title = 'Dati'
            title = f"Veicoli {flotta} in RC TOP CAR | Rev. 5.2 | Generato in Data: {datetime.now().strftime('%d/%m/%Y Ore %H:%M')}"
            worksheet.merge_cells('A1:M1')
            title_cell = worksheet.cell(row=1, column=1)
            title_cell.value = title
            title_cell.font = Font(bold=True, size=14)
            title_cell.alignment = Alignment(horizontal='center', vertical='center')
            
            # Apply border to row 1 to match the rest of the file
            border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )
            
            # Define grey fill for rows 1 and 3
            grey_fill = PatternFill(start_color="D9D9D9", end_color="D9D9D9", fill_type="solid")  # Light grey
            
            # Format row 1 with grey background
            for col_idx in range(1, 14):  # Updated to include the new column
                cell = worksheet.cell(row=1, column=col_idx)
                cell.border = border
                cell.fill = grey_fill
            
            header_font = Font(bold=True, size=11)
            headers = list(df.columns)
            
            # Format row 3 (headers) with grey background
            for col_idx, header in enumerate(headers, 1):
                cell = worksheet.cell(row=3, column=col_idx)
                cell.value = header
                cell.font = header_font
                cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
                cell.border = border
                cell.fill = grey_fill
                
            # Before processing the rows, ensure the Stato column is populated first for all rows
            for row_idx, rowx in enumerate(df.itertuples(), 4):
                # Find the stato value in the dataframe row (should be at index 13 in the tuple)
                stato_value = None
                try:
                    # Get the Stato value from the input row data
                    stato_index = list(df.columns).index('Stato') + 1  # +1 because itertuples() adds an index as first element
                    stato_value = rowx[stato_index] if len(rowx) > stato_index else None
                    
                    # Apply status mapping if needed
                    if stato_value == 'Lavorazione Carr.':
                        # Get ditta if available
                        ditta_value = ""
                        try:
                            ditta_index = list(df.columns).index('ditta') + 1
                            ditta_value = rowx[ditta_index] if len(rowx) > ditta_index else ""
                        except (ValueError, IndexError):
                            pass
                            
                        if ditta_value:
                            stato_value = f"In Carr. {ditta_value}"
                        else:
                            stato_value = "In Carr."
                    else:
                        reverse_status_mapping = {
                            'In Stock Luxardo':'01 In Stock Luxardo',
                            'Attesa Perizia':'02 Attesa Perizia',
                            'Attesa Autorizzazione':'03 Attesa Autorizz.',
                            'Attesa Autoriz.':'03 Attesa Autorizz.',
                            'Attesa Autorizz.':'03 Attesa Autorizz.',
                            'attesa autorizzazione':'03 Attesa Autorizz.',
                            'attesa autoriz':'03 Attesa Autorizz.',
                            'attesa autorizz':'03 Attesa Autorizz.',
                            '03 Attesa Autorizzazione':'03 Attesa Autorizz.',
                            '03 Attesa Autoriz':'03 Attesa Autorizz.',
                            '03 Attesa Autorizz':'03 Attesa Autorizz.',
                            '03':'03 Attesa Autorizz.',
                            'Iniziare Carr.':'04 Iniziare Carr.',
                            'Lavorazione Carr.':'05 In Carr. 1 B',
                            'Attesa Ricambi':'11 Attesa Ricambi',
                            'Iniziare Mecc.':'13 Iniziare Mecc.',
                            'Lavorazione Mecc.':'14 In Meccanica',
                            'Collaudo Mecc.':'15 Collaudo Mecc.',
                            'Lavorazione Cerchi':'16 Rettifica cerchi',
                            'Casa Madre':'18 In Casa Madre',
                            'Altri Lavori':'17 Altri lavori',
                            'Lavaggio':'19 Lavaggio',
                            'Controllo Finale':'20 Controllo Finale',
                            'Photoshooting':'21 Photoshooting',
                            'Pronta':'22 Pronta Oggi',
                            'Pronta da riconsegnare':'23 Pronta da riconsegnare',
                            'Consegnata':'24 Riconsegnata lavorata',
                            'Riconsegnata da Stock':'25 Riconsegnata da stock',
                            'Non Autorizzata':'26 Non Autorizzata',
                            'Gestione Altri Reparti':'27 Gestione Altri Reparti',
                            'Collaudo Carr.':'12 Collaudo Carr.',
                        }
                        
                        # Universal mapping for ALL flottas - states 26/27 map to "01 In Stock Luxardo"
                        reverse_status_mapping.update({
                            '26': '01 In Stock Luxardo',
                            '27': '01 In Stock Luxardo',
                            'Non Autorizzata': '01 In Stock Luxardo',
                            'Gestione Altri Reparti': '01 In Stock Luxardo',
                            '26 Non Autorizzata': '01 In Stock Luxardo',
                            '27 Gestione Altri Reparti': '01 In Stock Luxardo'
                        })
                        
                        # Apply the mapping
                        stato_value = reverse_status_mapping.get(stato_value, stato_value)
                        
                        # Additional check for ALL flottas - ensure states 26/27 are mapped regardless of format
                        if (str(stato_value).startswith('26') or str(stato_value).startswith('27') or 
                            'non autorizzata' in str(stato_value).lower() or 
                            'gestione altri reparti' in str(stato_value).lower()):
                            stato_value = '01 In Stock Luxardo'
                except (ValueError, IndexError):
                    pass
                
                # Set the Stato value in column N (14)
                if stato_value:
                    stato_cell = worksheet.cell(row=row_idx, column=14)
                    stato_cell.value = stato_value
                    
                    # Apply color based on stato right away
                    if stato_value.startswith('01 In Stock Luxardo'):
                        stato_cell.fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")  # Red
                    elif stato_value.startswith('02 Attesa Perizia'):
                        stato_cell.fill = PatternFill(start_color="FFA500", end_color="FFA500", fill_type="solid")  # Orange

            # Now process all cells, knowing that the stato column is already populated
            for row_idx, rowx in enumerate(df.itertuples(), 4):
                for col_idx, value in enumerate(rowx[1:], 1):
                    cell = worksheet.cell(row=row_idx, column=col_idx)
                    if col_idx == 2:
                        cell.value = value if value else ""
                    elif col_idx == 4:
                        cell.value = value if value else ""
                    elif col_idx == 5:
                        cell.value = value if value else ""
                    elif col_idx == 6:
                        cell.value = value if value else ""
                    elif col_idx == 7:
                        cell.value = value if value else ""
                    elif col_idx == 8:  # Data Arrivo
                        if value and isinstance(value, str):
                            try:
                                date_obj = datetime.strptime(value, '%d/%m/%Y')
                                cell.value = date_obj
                                cell.number_format = 'dd/mm/yyyy'
                            except ValueError:
                                cell.value = value
                        else:
                            cell.value = value if value else ""
                    elif col_idx == 9:  # Data Autorizzazione
                        # Get stato value from the previously populated column
                        stato_cell = worksheet.cell(row=row_idx, column=14)  # Column N contains the stato
                        stato_value = str(stato_cell.value).lower() if stato_cell.value else ""
                        
                        # Explicitly check for each possible initial state value
                        in_initial_state = False
                        if (stato_value.startswith('01') or 
                            stato_value.startswith('02') or 
                            stato_value.startswith('03') or
                            'in stock' in stato_value or 
                            'attesa perizia' in stato_value or 
                            'attesa autorizz' in stato_value):
                            in_initial_state = True
                        
                        # For records in initial states, ensure Data Autorizzazione is empty
                        if in_initial_state:
                            # Leave the cell completely empty for initial states
                            cell.value = ""
                        # Only set authorization date for records not in initial states
                        elif value and isinstance(value, str):
                            try:
                                date_obj = datetime.strptime(value, '%d/%m/%Y')
                                cell.value = date_obj
                                cell.number_format = 'dd/mm/yyyy'
                            except ValueError:
                                cell.value = value
                        else:
                            cell.value = value if value else ""
                    elif col_idx == 10:  # Previsto Fine Lavori
                        # Check if this is AUTOTORINO flotta
                        if flotta.upper() == 'AUTOTORINO':
                            # For AUTOTORINO, always use the database value if available
                            if value and isinstance(value, str):
                                try:
                                    date_obj = datetime.strptime(value, '%d/%m/%Y')
                                    cell.value = date_obj
                                    cell.number_format = 'dd/mm/yyyy'
                                except ValueError:
                                    cell.value = value
                            else:
                                cell.value = value if value else ""
                        else:
                            # For other flottas, use the original logic
                            # Get stato value from the previously populated column
                            stato_cell = worksheet.cell(row=row_idx, column=14)  # Column N contains the stato
                            stato_value = str(stato_cell.value).lower() if stato_cell.value else ""
                            
                            # Explicitly check for each possible initial state value
                            in_initial_state = False
                            if (stato_value.startswith('01') or 
                                stato_value.startswith('02') or 
                                stato_value.startswith('03') or
                                'in stock' in stato_value or 
                                'attesa perizia' in stato_value or 
                                'attesa autorizz' in stato_value):
                                in_initial_state = True
                            
                            # For records in initial states, ensure Previsto Fine Lavori is empty
                            if in_initial_state:
                                # Leave cell empty for initial states 
                                cell.value = ""
                            elif value and isinstance(value, str):
                                try:
                                    date_obj = datetime.strptime(value, '%d/%m/%Y')
                                    cell.value = date_obj
                                    cell.number_format = 'dd/mm/yyyy'
                                except ValueError:
                                    cell.value = value
                            else:
                                # For non-initial states, use the Excel formula if value is empty
                                # Using WORKDAY function that skips weekends - requires I{row_num} to be a proper Excel date
                                row_num = row_idx
                                
                                # First check if Data Autorizzazione (column I) is empty
                                auth_date_cell = worksheet.cell(row=row_idx, column=9)  # Column I is Data Autorizzazione
                                if auth_date_cell.value:
                                    # Only add formula if auth date exists
                                    formula = f'WORKDAY(I{row_num},10)'
                                    cell.value = '=' + formula
                                    cell.number_format = 'dd/mm/yyyy'
                                else:
                                    # No auth date, leave cell empty
                                    cell.value = ""
                                
                    elif col_idx == 11:  # Data fine Lavori
                        # Get stato value from the previously populated column
                        stato_cell = worksheet.cell(row=row_idx, column=14)  # Column N contains the stato
                        stato_value = str(stato_cell.value).lower() if stato_cell.value else ""
                        
                        # Only show Data fine Lavori for final states (22, 23, 24, 25)
                        in_final_state = False
                        if (stato_value.startswith('22') or 
                            stato_value.startswith('23') or 
                            stato_value.startswith('24') or 
                            stato_value.startswith('25') or
                            'pronta' in stato_value or 
                            'riconsegnata' in stato_value or
                            'consegnata' in stato_value):
                            in_final_state = True
                        
                        # For records not in final states, ensure Data fine Lavori is empty
                        if not in_final_state:
                            # Leave cell empty for non-final states
                            cell.value = ""
                        elif value and isinstance(value, str):
                            try:
                                date_obj = datetime.strptime(value, '%d/%m/%Y')
                                cell.value = date_obj
                                cell.number_format = 'dd/mm/yyyy'
                            except ValueError:
                                cell.value = value
                        else:
                            # Check if this is state 24 or 23 and Data fine Lavori is missing
                            if (stato_value == '24 riconsegnata lavorata' or 
                                stato_value == '23 pronta da riconsegnare'):
                                
                                # Get Data Consegna value from column 12
                                data_consegna_value = None
                                try:
                                    # Look at the current row data to find Data Consegna
                                    consegna_col_index = list(df.columns).index('Data Consegna') + 1  # +1 because itertuples() adds index
                                    row_data = list(df.itertuples())[row_idx - 4]  # row_idx starts at 4, so subtract 4
                                    data_consegna_value = row_data[consegna_col_index] if len(row_data) > consegna_col_index else None
                                except (ValueError, IndexError):
                                    data_consegna_value = None
                                
                                # If Data Consegna exists but Data fine Lavori is missing, calculate it
                                if data_consegna_value and isinstance(data_consegna_value, str):
                                    calculated_date = self.calculate_previous_working_day(data_consegna_value)
                                    if calculated_date:
                                        try:
                                            date_obj = datetime.strptime(calculated_date, '%d/%m/%Y')
                                            cell.value = date_obj
                                            cell.number_format = 'dd/mm/yyyy'
                                        except ValueError:
                                            cell.value = value if value else ""
                                    else:
                                        cell.value = value if value else ""
                                else:
                                    cell.value = value if value else ""
                            else:
                                cell.value = value if value else ""
                    elif col_idx == 12:  # Data Consegna
                        # Get stato value from the previously populated column
                        stato_cell = worksheet.cell(row=row_idx, column=14)  # Column N contains the stato
                        stato_value = str(stato_cell.value).lower() if stato_cell.value else ""
                        
                        # Only show Data Consegna for final states (22, 23, 24, 25)
                        in_final_state = False
                        if (stato_value.startswith('22') or 
                            stato_value.startswith('23') or 
                            stato_value.startswith('24') or 
                            stato_value.startswith('25') or
                            'pronta' in stato_value or 
                            'riconsegnata' in stato_value or
                            'consegnata' in stato_value):
                            in_final_state = True
                        
                        # For records not in final states, ensure Data Consegna is empty
                        if not in_final_state:
                            # Leave cell empty for non-final states
                            cell.value = ""
                        elif value and isinstance(value, str):
                            try:
                                date_obj = datetime.strptime(value, '%d/%m/%Y')
                                cell.value = date_obj
                                cell.number_format = 'dd/mm/yyyy'
                            except ValueError:
                                cell.value = value
                        else:
                            cell.value = value if value else ""
                            
                    elif col_idx == 13:  # Tempo in RC
                        # Add Excel formula for Tempo in RC as requested
                        row_num = row_idx  # Current row number
                        formula = f'IF(K{row_num}="",IF(I{row_num}="",TODAY()-H{row_num},TODAY()-I{row_num}),IF(I{row_num}="",K{row_num}-H{row_num},K{row_num}-I{row_num}))'
                        cell.value = '=' + formula
                    else:
                        cell.value = value
                    cell.border = border
                    
                    # Make columns N, P, and Q bold
                    if col_idx == 14 or col_idx == 16 or col_idx == 17:  # N (14), P (16), Q (17)
                        cell.font = Font(bold=True)
                        
                    if row_idx == len(df) + 3:
                        cell.font = Font(bold=True)
            
            # Set column widths
            base_columns = {
                'A':10,'B':15,'C':25,'D':8,'E':12,'F':15,'G':5,'H':10,'I':10,
                'J':10,'K':10,'L':10,'M':10,'N':2,'O':2,'P':15,'Q':20,'R':10
            }
            for col_letter, width in base_columns.items():
                worksheet.column_dimensions[col_letter].width = width
            
            worksheet.row_dimensions[3].height = 15
            worksheet.auto_filter.ref = f"A3:N{len(df)+3}"
            
            # Make column N empty and small
            empty_header_cell = worksheet.cell(row=3, column=15)
            empty_header_cell.value = ""
            empty_header_cell.border = border
            worksheet.column_dimensions['N'].width = 2
            
            # Make column O empty and small as well
            empty_header_cell_o = worksheet.cell(row=3, column=16)
            empty_header_cell_o.value = ""
            empty_header_cell_o.border = border
            worksheet.column_dimensions['O'].width = 2
            
            # Move status header to column P (16) and apply grey background
            status_header_cell = worksheet.cell(row=3, column=16)
            status_header_cell.value = "Stato"
            status_header_cell.font = header_font
            status_header_cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            status_header_cell.border = border
            status_header_cell.fill = grey_fill
            
            # Move count header to column Q (17) and apply grey background
            count_header_cell = worksheet.cell(row=3, column=17)
            count_header_cell.value = "Conteggio"
            count_header_cell.font = header_font
            count_header_cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            count_header_cell.border = border
            count_header_cell.fill = grey_fill
            
            current_row = 4
            total_vehicles = 0
            # Also filter out duplicate statuses and statuses 26, 27 that are mapped to 01
            filtered_status_counts = {}
            
            # First pass - add counts of statuses 26 and 27 to "01 In Stock Luxardo" and ignore duplicates
            for k, v in vehicle_status_counts.items():
                # Handle statuses 26 and 27 - map to 01 In Stock Luxardo
                if k == '26' or k == '27' or k.startswith('26 ') or k.startswith('27 '):
                    filtered_status_counts['01 In Stock Luxardo'] = filtered_status_counts.get('01 In Stock Luxardo', 0) + v
                    continue
                
                # Skip unwanted duplicates based on status number prefix
                if k.startswith('24 ') and any(other.startswith('24 ') and other != k for other in vehicle_status_counts):
                    # Keep only "24 Riconsegnata lavorata" if it exists
                    if k != '24 Riconsegnata lavorata' and '24 Riconsegnata lavorata' in vehicle_status_counts:
                        continue
                
                # We don't want to filter out "25 Riconsegnata da stock" - it should be kept
                # Only filter other status 25 variants if they exist
                if k.startswith('25 ') and k != '25 Riconsegnata da stock' and '25 Riconsegnata da stock' in vehicle_status_counts:
                    continue
                
                # For all other statuses, keep them in the filtered dictionary
                filtered_status_counts[k] = v
            
            # Second pass - ensure only one variant of each status is kept
            final_status_counts = {}
            status_prefixes_seen = set()
            
            for k, v in sorted(filtered_status_counts.items(), key=lambda x: x[0]):
                # Extract numeric prefix if it exists
                prefix = k.split(' ')[0] if ' ' in k and k.split(' ')[0].isdigit() else None
                
                # Always keep "25 Riconsegnata da stock" regardless of seen prefixes
                if k == '25 Riconsegnata da stock':
                    final_status_counts[k] = v
                    status_prefixes_seen.add('25')
                    continue
                
                # If this is a numbered status and we've seen this number before, skip it
                if prefix and prefix in status_prefixes_seen:
                    continue
                
                # Mark this prefix as seen
                if prefix:
                    status_prefixes_seen.add(prefix)
                
                # Add to final counts
                final_status_counts[k] = v
            
            # Sort the status entries by their numeric prefix
            def get_status_prefix(status_item):
                status = status_item[0]
                if status and isinstance(status, str):
                    parts = status.split(' ')
                    if parts and parts[0].isdigit():
                        return int(parts[0])
                return 999  # Default high value for items without a numeric prefix
            
            sorted_statuses = sorted(final_status_counts.items(), key=get_status_prefix)
            
            for status, count in sorted_statuses:
                # Write status in column P (16)
                status_cell = worksheet.cell(row=current_row, column=16)
                status_cell.value = status
                status_cell.border = border
                status_cell.font = Font(bold=True)
                
                # Apply color based on state
                if status.startswith('01 In Stock Luxardo'):
                    status_cell.fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")  # Red
                elif status.startswith('02 Attesa Perizia'):
                    status_cell.fill = PatternFill(start_color="FFA500", end_color="FFA500", fill_type="solid")  # Orange
                
                # Write count formula in column Q (17), referencing column N (14) for COUNTIF
                count_cell = worksheet.cell(row=current_row, column=17)
                last_data_row = len(df) + 3
                
                # For "01 In Stock Luxardo", count both regular 01 and states 26/27
                if status == '01 In Stock Luxardo':
                    # Count all records that start with "01 In Stock Luxardo" (including those from states 26/27)
                    formula = f'COUNTIF(N4:N{last_data_row},"{status}")'
                    count_cell.value = '=' + formula
                elif status == '22 Pronta Oggi':
                    # For "Pronta Oggi", count only records where data_pronta matches current date
                    current_date = datetime.now().strftime('%d/%m/%Y')
                    formula = f'COUNTIFS(N4:N{last_data_row},"{status}",K4:K{last_data_row},"{current_date}")'
                    count_cell.value = '=' + formula
                elif status == '23 Pronta da riconsegnare':
                    # For "23 Pronta da riconsegnare"
                    formula = f'COUNTIFS(N4:N{last_data_row},"{status}")'
                    count_cell.value = '=' + formula
                elif status == '17 Altri lavori':
                    # For "Altri lavori", count only records that match "17 Altri lavori" and exclude "Casa Madre"
                    formula = f'COUNTIFS(N4:N{last_data_row},"{status}",N4:N{last_data_row},"<>18 In Casa Madre")'
                    count_cell.value = '=' + formula
                else:
                    formula = f'COUNTIF(N4:N{last_data_row},"{status}")'
                    count_cell.value = '=' + formula
                count_cell.border = border
                count_cell.alignment = Alignment(horizontal='center')
                count_cell.font = Font(bold=True)
                total_vehicles += count
                current_row += 1
            
            # Update total label to "Totale Veicoli in RC TOP CAR"
            total_label_cell = worksheet.cell(row=current_row, column=16)
            total_label_cell.value = "Totale Veicoli in RC TOP CAR"
            total_label_cell.font = Font(bold=True)
            total_label_cell.border = border
            
            # Update SUM formula - set the exact string value to avoid any @ symbol
            total_count_cell = worksheet.cell(row=current_row, column=17)
            # Set the exact formula string without any processing
            total_count_cell.value = "=SUM(Q4:Q26)"
            
            total_count_cell.font = Font(bold=True)
            total_count_cell.border = border
            total_count_cell.alignment = Alignment(horizontal='center')
            
            workbook.save(filename)
        except Exception as e:
            print(f"Error creating flotta Excel: {e}")

    def clean_data_autorizzazione_for_initial_states(self, df):
        """
        Ensures data_autorizzazione is blank/None for records with stato 01, 02, or 03
        """
        if 'data_autorizzazione' not in df.columns or 'stato' not in df.columns:
            return df
            
        # Process each row to clean data_autorizzazione for initial states
        for index, row in df.iterrows():
            stato = str(row['stato']).lower() if pd.notna(row['stato']) else ""
            
            # Check if the record is in one of the initial states
            if (stato.startswith('01') or 
                stato.startswith('02') or 
                stato.startswith('03') or
                'in stock' in stato or 
                'attesa perizia' in stato or 
                'attesa autorizz' in stato):
                
                # Clear data_autorizzazione for these records
                df.at[index, 'data_autorizzazione'] = None
                
        return df

    def import_flotta_excel(self):
        """
        Import Excel data for a specific flotta using the new FlottaImporter.
        This method provides flotta selection and detailed progress tracking.
        """
        from helper_import import FlottaImporter
        
        importer = FlottaImporter(self.parent)
        importer.import_for_flotta()
    
    def map_stato_for_import(self, stato, ditta='', flotta=''):
        """
        Map stato values from the Excel file to the standard format used in the database.
        
        Args:
            stato (str): The stato value from the Excel file
            ditta (str): The ditta value, used for mapping certain stati (especially 'In Carr.')
            flotta (str): The flotta value, used as a fallback for mapping 'In Carr.' stati
            
        Returns:
            str: The mapped stato value
        """
        stato = str(stato).strip()
        
        # Handle states 26 and 27 directly
        if stato == '26' or stato == '27' or (stato.startswith('26 ') or stato.startswith('27 ')):
            return '01 In Stock Luxardo'
        
        # Standardize ditta and flotta
        ditta = str(ditta).upper() if ditta is not None else ''
        flotta = str(flotta).upper() if flotta is not None else ''

        # Special handling for "In Carr." stato
        if stato == 'In Carr.' or stato.startswith('In Carr.') or stato == 'Lavorazione Carr.':
            if ditta:
                if 'B2C' in ditta:
                    return '10 In Carr. 6 BC'
                elif 'ENTERPRISE' in ditta:
                    return '08 In Carr. 4 I'
                elif 'HPS' in ditta:
                    return '06 In Carr. 2 H'
                elif 'PIBO' in ditta:
                    return '07 In Carr. 3 P'
                elif 'RED' in ditta:
                    return '09 In Carr. 5 R'
                elif 'TOR' in ditta or 'B2B' in ditta:
                    return '05 In Carr. 1 B'
                else:
                    # Fallback to flotta
                    if 'B2C' in flotta:
                        return '10 In Carr. 6 BC'
                    elif 'ENTERPRISE' in flotta:
                        return '08 In Carr. 4 I'
                    elif 'HPSV' in flotta:
                        return '06 In Carr. 2 H'
                    elif 'PIBO' in flotta:
                        return '07 In Carr. 3 P'
                    elif 'REDCAR' in flotta:
                        return '09 In Carr. 5 R'
                    elif 'B2B' in flotta:
                        return '05 In Carr. 1 B'
                    else:
                        return '05 In Carr. 1 B'  # Default if no match
            else:
                # If ditta is empty, try to determine from flotta
                if 'B2C' in flotta:
                    return '10 In Carr. 6 BC'
                elif 'ENTERPRISE' in flotta:
                    return '08 In Carr. 4 I'
                elif 'HPSV' in flotta:
                    return '06 In Carr. 2 H'
                elif 'PIBO' in flotta:
                    return '07 In Carr. 3 P'
                elif 'REDCAR' in flotta:
                    return '09 In Carr. 5 R'
                elif 'B2C' in flotta:
                    return '05 In Carr. 1 B'
                else:
                    return '05 In Carr. 1 B'  # Default if no match
                    
        # Special handling for "In Meccanica" stato
        if stato == 'In Meccanica' or stato.startswith('In Meccanica') or stato == 'Lavorazione Mecc.':
            return '14 In Meccanica'  # For now, we just use the standard mapping

        # Standard status mapping
        status_mapping = {
            'In Stock Luxardo': '01 In Stock Luxardo',
            'Attesa Perizia': '02 Attesa Perizia',
            'Attesa Autorizzazione': '03 Attesa Autorizz.',
            'Attesa Autoriz.': '03 Attesa Autorizz.',
            'attesa autorizzazione': '03 Attesa Autorizz.',
            'attesa autoriz': '03 Attesa Autorizz.',
            'attesa autorizz': '03 Attesa Autorizz.',
            '03 Attesa Autorizzazione': '03 Attesa Autorizz.',
            '03 Attesa Autoriz': '03 Attesa Autorizz.',
            '03 Attesa Autorizz': '03 Attesa Autorizz.',
            '03': '03 Attesa Autorizz.',
            'Iniziare Carr.': '04 Iniziare Carr.',
            'Attesa Ricambi': '11 Attesa Ricambi',
            'Iniziare Mecc.': '13 Iniziare Mecc.',
            'Lavorazione Mecc.': '14 In Meccanica',
            'In Meccanica': '14 In Meccanica',
            'Collaudo Mecc.': '15 Collaudo Mecc.',
            'Lavorazione Cerchi': '16 Rettifica cerchi',
            'Rettifica cerchi': '16 Rettifica cerchi',
            'Casa Madre': '18 In Casa Madre',
            'In Casa Madre': '18 In Casa Madre',
            'Altri Lavori': '17 Altri lavori',
            'Lavaggio': '19 Lavaggio',
            'Controllo Finale': '20 Controllo Finale',
            'Photoshooting': '21 Photoshooting',
            'Pronta': '22 Pronta oggi',
            'Pronta oggi': '22 Pronta oggi',
            'Pronta da riconsegnare': '23 Pronta da riconsegnare',
            'Consegnata': '24 Riconsegnata lavorata',
            'Riconsegnata lavorata': '24 Riconsegnata lavorata',
            'Riconsegnata da Stock': '25 Riconsegnata da Stock',
            'Non Autorizzata': '26 Non Autorizzata',
            'Gestione Altri Reparti': '27 Gestione Altri Reparti',
            'Collaudo Carr.': '12 Collaudo Carr.',
            # Common variations
            'in stock': '01 In Stock Luxardo',
            'perizia': '02 Attesa Perizia',
            'autorizzazione': '03 Attesa Autorizz.',
            'iniziare carr': '04 Iniziare Carr.',
            'attesa ricambi': '11 Attesa Ricambi',
            'collaudo carr': '12 Collaudo Carr.',
            'iniziare mecc': '13 Iniziare Mecc.',
            'meccanica': '14 In Meccanica',
            'collaudo mecc': '15 Collaudo Mecc.',
            'cerchi': '16 Rettifica cerchi',
            'rettifica': '16 Rettifica cerchi',
            'altri lavori': '17 Altri lavori',
            'casa madre': '18 In Casa Madre',
            'lavaggio': '19 Lavaggio',
            'controllo finale': '20 Controllo Finale',
            'photo': '21 Photoshooting',
            'pronta': '22 Pronta oggi',
            'riconsegnare': '23 Pronta da riconsegnare',
            'consegnata': '24 Riconsegnata lavorata',
            'stock': '25 Riconsegnata da Stock',
            'non autorizzata': '26 Non Autorizzata',
            'altri reparti': '27 Gestione Altri Reparti'
        }

        # Special handling for "attesa autorizzazione" (case insensitive)
        if "attesa autorizzazione" in stato.lower() or "attesa autoriz" in stato.lower() or "autorizzazione" in stato.lower():
            return "03 Attesa Autorizz."
            
        # Try to find a match in the mapping
        for key, value in status_mapping.items():
            if stato.lower() == key.lower() or stato.lower().startswith(key.lower()):
                return value
                
        # If no match is found, return the original stato
        return stato

    def calculate_previous_working_day(self, date_str):
        """Calculate one working day before the given date (skipping weekends)"""
        try:
            # Parse the date
            date_obj = datetime.strptime(date_str, '%d/%m/%Y').date()
            
            # Go back one day at a time until we find a working day
            current_date = date_obj
            while True:
                current_date -= timedelta(days=1)
                # Check if it's a weekday (Monday=0, Sunday=6)
                if current_date.weekday() < 5:  # Monday to Friday
                    return current_date.strftime('%d/%m/%Y')
        except (ValueError, TypeError):
            return None
