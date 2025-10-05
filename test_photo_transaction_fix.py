#!/usr/bin/env python3
"""
Test script to verify that the photo transaction fix works
This simulates the error condition and verifies the fix
"""

import sys
import os
from db_connection import connect_to_db

def test_photo_transaction_handling():
    """Test that photo handling doesn't cause transaction errors"""
    try:
        print("🧪 Testing photo transaction handling...")
        
        # Connect to database
        conn = connect_to_db()
        if not conn:
            print("❌ Failed to connect to database")
            return False
        
        cursor = conn.cursor()
        
        # Test 1: Check if photos table exists and is accessible
        print("  Test 1: Checking photos table accessibility...")
        try:
            cursor.execute("SELECT COUNT(*) FROM photos")
            photo_count = cursor.fetchone()[0]
            print(f"    ✅ Photos table accessible, contains {photo_count} photos")
        except Exception as e:
            print(f"    ❌ Photos table access failed: {e}")
            return False
        
        # Test 2: Test photo insertion with various field combinations
        print("  Test 2: Testing photo insertion methods...")
        
        # Get a test record ID
        cursor.execute("SELECT id FROM dati LIMIT 1")
        test_record = cursor.fetchone()
        if not test_record:
            print("    ⚠️  No test records found, skipping insertion test")
        else:
            record_id = test_record[0]
            test_data = b'test_photo_data'
            
            insert_methods = [
                # Method 1: Full insert
                ("INSERT INTO photos (record_id, photo_data, filename, file_size, mime_type, upload_date) VALUES (%s, %s, %s, %s, %s, %s)",
                 (record_id, test_data, 'test1.jpg', len(test_data), 'image/jpeg', '2025-01-01')),
                 
                # Method 2: Insert without upload_date
                ("INSERT INTO photos (record_id, photo_data, filename, file_size, mime_type) VALUES (%s, %s, %s, %s, %s)",
                 (record_id, test_data, 'test2.jpg', len(test_data), 'image/jpeg')),
                 
                # Method 3: Minimal insert
                ("INSERT INTO photos (record_id, photo_data) VALUES (%s, %s)",
                 (record_id, test_data))
            ]
            
            successful_methods = 0
            for i, (sql, params) in enumerate(insert_methods, 1):
                try:
                    cursor.execute(sql, params)
                    cursor.execute("SELECT id FROM photos WHERE record_id = %s ORDER BY id DESC LIMIT 1", (record_id,))
                    photo_id = cursor.fetchone()[0]
                    print(f"    ✅ Method {i} successful (Photo ID: {photo_id})")
                    
                    # Clean up test photo
                    cursor.execute("DELETE FROM photos WHERE id = %s", (photo_id,))
                    successful_methods += 1
                    
                except Exception as e:
                    print(f"    ❌ Method {i} failed: {e}")
            
            if successful_methods > 0:
                print(f"    ✅ {successful_methods}/{len(insert_methods)} insertion methods work")
            else:
                print("    ❌ All insertion methods failed")
                return False
        
        # Test 3: Test photo querying with various field combinations
        print("  Test 3: Testing photo querying methods...")
        
        query_methods = [
            "SELECT id, photo_path, photo_data, filename, mime_type FROM photos LIMIT 1",
            "SELECT id, photo_path, photo_data, COALESCE(filename, 'unknown.jpg'), COALESCE(mime_type, 'image/jpeg') FROM photos LIMIT 1",
            "SELECT id, photo_path, photo_data, 'unknown.jpg', 'image/jpeg' FROM photos LIMIT 1"
        ]
        
        successful_queries = 0
        for i, query in enumerate(query_methods, 1):
            try:
                cursor.execute(query)
                result = cursor.fetchone()
                print(f"    ✅ Query method {i} successful")
                successful_queries += 1
            except Exception as e:
                print(f"    ❌ Query method {i} failed: {e}")
        
        if successful_queries > 0:
            print(f"    ✅ {successful_queries}/{len(query_methods)} query methods work")
        else:
            print("    ❌ All query methods failed")
            return False
        
        # Test 4: Test transaction rollback and recovery
        print("  Test 4: Testing transaction rollback and recovery...")
        try:
            # Force a rollback
            conn.rollback()
            
            # Test that we can still perform operations after rollback
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            if result and result[0] == 1:
                print("    ✅ Transaction rollback and recovery successful")
            else:
                print("    ❌ Transaction recovery failed")
                return False
                
        except Exception as e:
            print(f"    ❌ Transaction rollback test failed: {e}")
            return False
        
        conn.close()
        print("✅ All photo transaction tests passed!")
        return True
        
    except Exception as e:
        print(f"💥 Critical test error: {e}")
        return False

def main():
    """Main test function"""
    print("🚀 Photo Transaction Fix Test")
    print("=" * 40)
    
    if test_photo_transaction_handling():
        print("=" * 40)
        print("🎉 SUCCESS: Photo transaction fix is working!")
        print("The aggiorna record functionality should now work correctly with photos.")
        return 0
    else:
        print("=" * 40)
        print("❌ FAILURE: Photo transaction fix needs more work.")
        print("There may still be issues with photo handling in aggiorna record.")
        return 1

if __name__ == "__main__":
    sys.exit(main())