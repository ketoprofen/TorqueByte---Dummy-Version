"""
Final Photo Fix - Resolve all constraints
"""

from db_connection import connect_to_db

def final_fix():
    """Final fix for all photo constraints"""
    try:
        conn = connect_to_db()
        if not conn:
            print("ERROR: Could not connect to database!")
            return False
        
        cursor = conn.cursor()
        
        print("Applying final photo table fixes...")
        
        # Make both photo_path and filename nullable
        print("Step 1: Making photo_path nullable...")
        try:
            cursor.execute("ALTER TABLE photos ALTER COLUMN photo_path DROP NOT NULL;")
            print("photo_path is now nullable")
        except Exception as e:
            print(f"Note: photo_path may already be nullable: {e}")
        
        print("Step 2: Making filename nullable...")
        try:
            cursor.execute("ALTER TABLE photos ALTER COLUMN filename DROP NOT NULL;")
            print("filename is now nullable")
        except Exception as e:
            print(f"Note: filename may already be nullable: {e}")
        
        print("Step 3: Updating constraint to allow either path or data...")
        # Drop old constraint
        cursor.execute("ALTER TABLE photos DROP CONSTRAINT IF EXISTS chk_photo_storage;")
        
        # Add new constraint - either photo_path OR photo_data must exist
        cursor.execute("""
            ALTER TABLE photos ADD CONSTRAINT chk_photo_storage 
            CHECK (
                (photo_path IS NOT NULL AND photo_path != '') OR 
                (photo_data IS NOT NULL)
            );
        """)
        
        print("Step 4: Updating trigger function...")
        # Update trigger function to handle both scenarios
        cursor.execute("""
            CREATE OR REPLACE FUNCTION generate_photo_metadata()
            RETURNS TRIGGER AS $$
            BEGIN
                -- If inserting photo_data but no filename, generate one
                IF NEW.photo_data IS NOT NULL AND (NEW.filename IS NULL OR NEW.filename = '') THEN
                    NEW.filename := 'photo_' || NEW.record_id || '_' || extract(epoch from CURRENT_TIMESTAMP)::bigint || '.jpg';
                END IF;
                
                -- Set default mime_type if not provided
                IF NEW.photo_data IS NOT NULL AND (NEW.mime_type IS NULL OR NEW.mime_type = '') THEN
                    NEW.mime_type := 'image/jpeg';
                END IF;
                
                -- Set file_size if not provided but photo_data exists
                IF NEW.photo_data IS NOT NULL AND NEW.file_size IS NULL THEN
                    NEW.file_size := octet_length(NEW.photo_data);
                END IF;
                
                -- Set upload_date if not provided
                IF NEW.upload_date IS NULL THEN
                    NEW.upload_date := CURRENT_TIMESTAMP;
                END IF;
                
                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql;
        """)
        
        # Recreate trigger
        cursor.execute("DROP TRIGGER IF EXISTS trg_photo_metadata_fix ON photos;")
        cursor.execute("""
            CREATE TRIGGER trg_photo_metadata_fix
                BEFORE INSERT OR UPDATE ON photos
                FOR EACH ROW
                EXECUTE FUNCTION generate_photo_metadata();
        """)
        
        # Commit all changes
        conn.commit()
        print("All changes committed successfully")
        
        # Test the fix
        print("\nStep 5: Testing photo insert...")
        test_data = b'test_photo_data_final'
        
        cursor.execute("""
            INSERT INTO photos (record_id, photo_data) 
            VALUES (%s, %s) 
            RETURNING id, filename, file_size, mime_type, photo_path
        """, (9998, test_data))
        
        result = cursor.fetchone()
        if result:
            print(f"SUCCESS: Test insert worked!")
            print(f"   ID: {result[0]}")
            print(f"   Auto-generated filename: {result[1]}")
            print(f"   File Size: {result[2]}")
            print(f"   MIME Type: {result[3]}")
            print(f"   Photo Path: {result[4]}")
            
            # Clean up test record
            cursor.execute("DELETE FROM photos WHERE id = %s", (result[0],))
            conn.commit()
            print("Test record cleaned up")
            
            print("\n" + "="*60)
            print("FINAL PHOTO TABLE FIX COMPLETED SUCCESSFULLY!")
            print("Your application should now work without any constraint errors")
            print("Both photo_path (legacy) and photo_data (new) storage work")
            print("="*60)
            return True
        
    except Exception as e:
        print(f"Error during final fix: {e}")
        if conn:
            conn.rollback()
        return False
    
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    final_fix()