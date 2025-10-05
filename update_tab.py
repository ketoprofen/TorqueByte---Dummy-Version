    def update_record(self):
        targa = self.search_targa.text().strip().upper()
        if not targa:
            QMessageBox.warning(self, "Error", "Please enter a targa to update.")
            return

        # Connect to database and start transaction
        try:
            # Get all values from the form
            flotta = self.flotta_edit.text().strip().upper()
            telaio = self.telaio_edit.text().strip().upper()
            marca = self.marca_edit.text().strip().upper()
            modello = self.modello_edit.text().strip().upper()
            targa_temp = self.targa_temp_edit.text().strip().upper()
            allestimento = self.allestimento_edit.text().strip().upper()
            anno = self.anno_edit.text().strip()
            colore = self.colore_edit.text().strip().upper()
            km = self.km_edit.text().strip()
            data_incarico = self.data_incarico_edit.date().toString("dd/MM/yyyy") if self.data_incarico_edit.date() != QDate(2000, 1, 1) else None
            stato = self.stato_combo.currentText().strip()
            entrata = self.entrata_edit.date().toString("dd/MM/yyyy") if self.entrata_edit.date() != QDate(2000, 1, 1) else None
            uscita = self.uscita_edit.date().toString("dd/MM/yyyy") if self.uscita_edit.date() != QDate(2000, 1, 1) else None
            note = self.note_edit.toPlainText().strip()
            ditta = self.ditta_edit.text().strip().upper()
            consegna = self.consegna_combo.currentText().strip()
            inizio_carr = self.inizio_carr_edit.date().toString("dd/MM/yyyy") if self.inizio_carr_edit.date() != QDate(2000, 1, 1) else None
            inizio_mecc = self.inizio_mecc_edit.date().toString("dd/MM/yyyy") if self.inizio_mecc_edit.date() != QDate(2000, 1, 1) else None
            data_consegnata = self.data_consegnata_edit.date().toString("dd/MM/yyyy") if self.data_consegnata_edit.date() != QDate(2000, 1, 1) else None
            data_rottamazione = self.data_rottamazione_edit.date().toString("dd/MM/yyyy") if self.data_rottamazione_edit.date() != QDate(2000, 1, 1) else None
            data_lavorazione_cerchi = self.data_lavorazione_cerchi_edit.date().toString("dd/MM/yyyy") if self.data_lavorazione_cerchi_edit.date() != QDate(2000, 1, 1) else None
            data_casa_madre = self.data_casa_madre_edit.date().toString("dd/MM/yyyy") if self.data_casa_madre_edit.date() != QDate(2000, 1, 1) else None
            data_lavaggio = self.data_lavaggio_edit.date().toString("dd/MM/yyyy") if self.data_lavaggio_edit.date() != QDate(2000, 1, 1) else None
            data_controllo_finale = self.data_controllo_finale_edit.date().toString("dd/MM/yyyy") if self.data_controllo_finale_edit.date() != QDate(2000, 1, 1) else None
            data_photoshooting = self.data_photoshooting_edit.date().toString("dd/MM/yyyy") if self.data_photoshooting_edit.date() != QDate(2000, 1, 1) else None
            data_altri_lavori = self.data_altri_lavori_edit.date().toString("dd/MM/yyyy") if self.data_altri_lavori_edit.date() != QDate(2000, 1, 1) else None
            data_collaudo_mecc = self.data_collaudo_mecc_edit.date().toString("dd/MM/yyyy") if self.data_collaudo_mecc_edit.date() != QDate(2000, 1, 1) else None
            data_collaudo_carr = self.data_collaudo_carr_edit.date().toString("dd/MM/yyyy") if self.data_collaudo_carr_edit.date() != QDate(2000, 1, 1) else None
            
            # Read the current record to track changes
            cursor = self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
            cursor.execute("SELECT * FROM dati WHERE targa = %s", (targa,))
            old_record = cursor.fetchone()
            
            if not old_record:
                QMessageBox.warning(self, "Error", "Vehicle not found.")
                return
                
            # Track the old state for logging
            old_stato = old_record['stato'] if old_record and 'stato' in old_record else "Unknown"

            # Update the record
            cursor.execute('''
                UPDATE dati SET
                    flotta = %s,
                    telaio = %s,
                    marca = %s,
                    modello = %s,
                    targa_temp = %s,
                    allestimento = %s,
                    anno = %s,
                    colore = %s,
                    km = %s,
                    data_incarico = %s,
                    stato = %s,
                    entrata = %s,
                    uscita = %s,
                    note = %s,
                    ditta = %s,
                    consegna = %s,
                    inizio_carr = %s,
                    inizio_mecc = %s,
                    data_consegnata = %s,
                    data_rottamazione = %s,
                    data_lavorazione_cerchi = %s,
                    data_casa_madre = %s,
                    data_lavaggio = %s,
                    data_controllo_finale = %s,
                    data_photoshooting = %s,
                    data_altri_lavori = %s,
                    data_collaudo_mecc = %s,
                    data_collaudo_carr = %s
                WHERE targa = %s
            ''', (
                flotta, telaio, marca, modello, targa_temp, allestimento, anno, colore, km,
                data_incarico, stato, entrata, uscita, note, ditta, consegna, inizio_carr, inizio_mecc,
                data_consegnata, data_rottamazione, data_lavorazione_cerchi, data_casa_madre, 
                data_lavaggio, data_controllo_finale, data_photoshooting, data_altri_lavori,
                data_collaudo_mecc, data_collaudo_carr, targa
            ))
            
            # Commit the transaction
            self.conn.commit()
            
            # Log the update, focusing on state changes
            try:
                if hasattr(self.main_window, 'logged_in_user'):
                    from config_tab import add_log_entry
                    
                    # If the state changed, highlight that in the log
                    if old_stato != stato:
                        details = f"Updated vehicle: {targa} - State changed from '{old_stato}' to '{stato}'"
                    else:
                        details = f"Updated vehicle: {targa} - {marca} {modello}"
                    
                    add_log_entry(
                        self.conn, 
                        self.main_window.logged_in_user, 
                        "Update Vehicle", 
                        details
                    )
            except Exception as e:
                print(f"Failed to log update activity: {e}")
            
            QMessageBox.information(self, "Success", "Record updated successfully.")
            
            # Clear the form
            self.clear_form()
            self.search_targa.setText("")
            
        except Exception as e:
            self.conn.rollback()
            QMessageBox.critical(self, "Error", f"Failed to update record: {str(e)}")
            print(f"Error in update_record: {e}") 