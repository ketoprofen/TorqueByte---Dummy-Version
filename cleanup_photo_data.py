"""
Cleanup Photo Data
Fix any corrupt photo records in the database
"""

from db_connection import connect_to_db

def cleanup_photo_data():
    """Clean up corrupt photo data in the database"""
    try:
        conn = connect_to_db()
        if not conn:
            print("Could not connect to database")
            return False
        
        cursor = conn.cursor()
        
        print("Analyzing photo data...")
        
        # Get all photo records
        cursor.execute("""
            SELECT id, record_id, photo_path, filename, 
                   CASE WHEN photo_data IS NOT NULL THEN 'YES' ELSE 'NO' END as has_data,
                   CASE WHEN photo_data IS NOT NULL THEN octet_length(photo_data) ELSE 0 END as data_size
            FROM photos 
            ORDER BY id
        """)
        
        records = cursor.fetchall()
        print(f"Found {len(records)} photo records")
        
        corrupt_records = []
        
        for record in records:
            photo_id, record_id, photo_path, filename, has_data, data_size = record
            
            # Check for corrupt photo_path (should be string or NULL)
            path_issue = False
            if photo_path is not None:
                if not isinstance(photo_path, str):
                    print(f"Photo ID {photo_id}: Invalid photo_path type: {type(photo_path)}")
                    path_issue = True
                elif photo_path.startswith('<memory'):
                    print(f"Photo ID {photo_id}: Corrupt photo_path: {photo_path}")
                    path_issue = True
            
            # Check for missing critical data
            data_issue = False
            if has_data == 'NO' and not photo_path:
                print(f"Photo ID {photo_id}: No photo_data and no valid photo_path")
                data_issue = True
            
            if path_issue or data_issue:
                corrupt_records.append({
                    'id': photo_id,
                    'record_id': record_id,
                    'path_issue': path_issue,
                    'data_issue': data_issue,
                    'has_data': has_data,
                    'data_size': data_size
                })
        
        if corrupt_records:
            print(f"\nFound {len(corrupt_records)} corrupt photo records:")
            
            for corrupt in corrupt_records:
                print(f"  Photo ID {corrupt['id']} (Record {corrupt['record_id']}):")
                if corrupt['path_issue']:
                    print(f"    - Corrupt photo_path")
                if corrupt['data_issue']:
                    print(f"    - Missing both photo_data and valid photo_path")
                print(f"    - Has binary data: {corrupt['has_data']} ({corrupt['data_size']} bytes)")
            
            # Ask user what to do
            print("\nOptions:")
            print("1. Delete corrupt records that have no usable data")
            print("2. Fix corrupt photo_path fields (set to NULL)")
            print("3. Do nothing (just report)")
            
            choice = input("Enter choice (1-3): ").strip()
            
            if choice == '1':
                # Delete records with no usable data
                deleted = 0
                for corrupt in corrupt_records:
                    if corrupt['data_issue'] and corrupt['has_data'] == 'NO':
                        cursor.execute("DELETE FROM photos WHERE id = %s", (corrupt['id'],))
                        deleted += 1
                        print(f"Deleted photo ID {corrupt['id']}")
                
                conn.commit()
                print(f"Deleted {deleted} corrupt records")
            
            elif choice == '2':
                # Fix corrupt photo_path fields
                fixed = 0
                for corrupt in corrupt_records:
                    if corrupt['path_issue']:
                        cursor.execute("UPDATE photos SET photo_path = NULL WHERE id = %s", (corrupt['id'],))
                        fixed += 1
                        print(f"Fixed photo_path for photo ID {corrupt['id']}")
                
                conn.commit()
                print(f"Fixed {fixed} corrupt photo_path fields")
            
            else:
                print("No changes made")
        
        else:
            print("No corrupt photo records found!")
        
        return True
        
    except Exception as e:
        print(f"Error during cleanup: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        if 'conn' in locals() and conn:
            conn.close()

if __name__ == "__main__":
    cleanup_photo_data()