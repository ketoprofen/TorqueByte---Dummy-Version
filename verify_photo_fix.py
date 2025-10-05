"""
Verify Photo Fix
Test the complete photo loading workflow
"""

from db_connection import connect_to_db
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QPixmap
from PyQt5.QtCore import QByteArray

def verify_photo_fix():
    """Verify that the photo fix works end-to-end"""
    print("Verifying photo display fix...")
    
    app = QApplication.instance() or QApplication([])
    
    conn = connect_to_db()
    cursor = conn.cursor()
    
    # Test with record 3432 (known good photos)
    record_id = 3432
    print(f"\nTesting complete workflow for record {record_id}:")
    
    # Step 1: Query photos (same as rebuild_photo_handling)
    print("Step 1: Querying photos from database...")
    cursor.execute("""
        SELECT id, photo_path, photo_data, filename, mime_type 
        FROM photos 
        WHERE record_id = %s 
        ORDER BY upload_date DESC
    """, (record_id,))
    
    photo_records = cursor.fetchall()
    print(f"  Found {len(photo_records)} photo records")
    
    # Step 2: Process each photo (same as display_photos_from_database)
    print("\nStep 2: Processing each photo...")
    displayable_photos = 0
    
    for idx, record in enumerate(photo_records):
        photo_id, photo_path, photo_data, filename, mime_type = record
        
        print(f"\nPhoto {idx+1}: {filename or 'Unnamed'} (ID: {photo_id})")
        print(f"  Data: {len(photo_data) if photo_data else 0} bytes")
        print(f"  Path: {photo_path}")
        
        # Test pixmap creation (same logic as in display_photos_from_database)
        pixmap = None
        
        if photo_data:
            try:
                photo_bytes = bytes(photo_data) if isinstance(photo_data, memoryview) else photo_data
                pixmap = QPixmap()
                if pixmap.loadFromData(QByteArray(photo_bytes)):
                    print(f"  SUCCESS: Pixmap created ({pixmap.width()}x{pixmap.height()})")
                    displayable_photos += 1
                else:
                    print(f"  FAILED: Could not load pixmap from data")
            except Exception as e:
                print(f"  ERROR: {e}")
        elif photo_path and isinstance(photo_path, str):
            import os
            if os.path.exists(photo_path):
                try:
                    pixmap = QPixmap(photo_path)
                    if not pixmap.isNull():
                        print(f"  SUCCESS: Pixmap from path ({pixmap.width()}x{pixmap.height()})")
                        displayable_photos += 1
                    else:
                        print(f"  FAILED: Invalid image file")
                except Exception as e:
                    print(f"  ERROR: {e}")
            else:
                print(f"  FAILED: File does not exist")
        else:
            print(f"  SKIPPED: No usable data or path")
    
    print(f"\nStep 3: Summary")
    print(f"  Total photos found: {len(photo_records)}")
    print(f"  Displayable photos: {displayable_photos}")
    
    if displayable_photos > 0:
        print(f"\n✅ SUCCESS: Photo display should work for record {record_id}")
        print(f"   In your application, search for the targa associated with record {record_id}")
        print(f"   The debug output will show the photo processing steps")
    else:
        print(f"\n❌ ISSUE: No displayable photos found")
    
    # Get the targa for this record
    cursor.execute("SELECT targa FROM dati WHERE id = %s", (record_id,))
    result = cursor.fetchone()
    if result:
        print(f"\nTo test: Search for targa '{result[0]}' in your application")
    
    conn.close()
    app.quit()
    
    return displayable_photos > 0

if __name__ == "__main__":
    verify_photo_fix()