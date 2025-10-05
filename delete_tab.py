    def delete_record(self):
        targa = self.search_targa.text().strip().upper()
        if not targa:
            QMessageBox.warning(self, "Error", "Please enter a targa to delete.")
            return
        
        # Get vehicle details for the log before deleting
        try:
            cursor = self.conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
            cursor.execute("SELECT * FROM dati WHERE targa = %s", (targa,))
            record = cursor.fetchone()
            
            if not record:
                QMessageBox.warning(self, "Error", "Vehicle not found.")
                return
                
            # Store vehicle details for logging
            marca = record['marca'] if 'marca' in record else ""
            modello = record['modello'] if 'modello' in record else ""
            flotta = record['flotta'] if 'flotta' in record else ""
            
            # Confirm deletion
            confirmation = QMessageBox.question(
                self,
                "Confirm Deletion",
                f"Are you sure you want to delete the vehicle with targa {targa}?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if confirmation == QMessageBox.Yes:
                # Delete the record
                cursor.execute("DELETE FROM dati WHERE targa = %s", (targa,))
                self.conn.commit()
                
                # Log the deletion
                try:
                    if hasattr(self.main_window, 'logged_in_user'):
                        from config_tab import add_log_entry
                        add_log_entry(
                            self.conn, 
                            self.main_window.logged_in_user, 
                            "Delete Vehicle", 
                            f"Deleted vehicle: {targa} - {marca} {modello} - Flotta: {flotta}"
                        )
                except Exception as e:
                    print(f"Failed to log delete activity: {e}")
                
                QMessageBox.information(self, "Success", "Record deleted successfully.")
                self.clear_form()
                self.search_targa.setText("")
            
        except Exception as e:
            self.conn.rollback()
            QMessageBox.critical(self, "Error", f"Failed to delete record: {str(e)}")
            print(f"Error in delete_record: {e}") 