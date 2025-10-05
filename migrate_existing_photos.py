#!/usr/bin/env python3
"""
Migration script to populate binary data for existing photos in the database.
This script reads photo files from their paths and stores the binary data in the database.
"""

import os
import sys
import psycopg2
from psycopg2 import sql

def migrate_photos(connection_params):
    """Migrate existing photos to include binary data"""
    
    conn = psycopg2.connect(**connection_params)
    cursor = conn.cursor()
    
    try:
        # Find all photos that have a path but no binary data
        cursor.execute("""
            SELECT id, photo_path, filename 
            FROM photos 
            WHERE photo_path IS NOT NULL 
            AND (photo_data IS NULL OR length(photo_data) = 0)
        """)
        
        photos_to_migrate = cursor.fetchall()
        
        print(f"Found {len(photos_to_migrate)} photos to migrate")
        
        migrated_count = 0
        error_count = 0
        
        for photo_id, photo_path, filename in photos_to_migrate:
            try:
                # Check if file exists
                if not photo_path or not os.path.exists(photo_path):
                    print(f"Photo {photo_id}: File not found at {photo_path}")
                    error_count += 1
                    continue
                
                # Read binary data
                with open(photo_path, 'rb') as f:
                    photo_data = f.read()
                
                # Get file info
                if not filename:
                    filename = os.path.basename(photo_path)
                
                file_size = len(photo_data)
                
                # Simple mime type detection
                mime_type = 'image/jpeg'
                if filename.lower().endswith('.png'):
                    mime_type = 'image/png'
                elif filename.lower().endswith('.gif'):
                    mime_type = 'image/gif'
                elif filename.lower().endswith('.bmp'):
                    mime_type = 'image/bmp'
                
                # Update the record
                cursor.execute("""
                    UPDATE photos 
                    SET photo_data = %s, 
                        filename = %s, 
                        file_size = %s, 
                        mime_type = %s,
                        upload_date = CURRENT_TIMESTAMP
                    WHERE id = %s
                """, (photo_data, filename, file_size, mime_type, photo_id))
                
                migrated_count += 1
                print(f"Photo {photo_id}: Migrated {filename} ({file_size} bytes)")
                
            except Exception as e:
                print(f"Photo {photo_id}: Error migrating {photo_path}: {e}")
                error_count += 1
        
        # Commit all changes
        conn.commit()
        
        print(f"\nMigration complete:")
        print(f"  Successfully migrated: {migrated_count}")
        print(f"  Errors: {error_count}")
        print(f"  Total processed: {len(photos_to_migrate)}")
        
    except Exception as e:
        print(f"Error during migration: {e}")
        conn.rollback()
    
    finally:
        cursor.close()
        conn.close()

def main():
    """Main function to run the migration"""
    
    # Database connection parameters - adjust as needed
    connection_params = {
        'host': 'localhost',
        'database': 'postgres',  # Change to your database name
        'user': 'postgres',      # Change to your username
        'password': 'password'   # Change to your password
    }
    
    print("Starting photo migration...")
    print("This will read existing photo files and store their binary data in the database.")
    
    # Confirm before proceeding
    response = input("Do you want to continue? (y/N): ")
    if response.lower() != 'y':
        print("Migration cancelled.")
        return
    
    try:
        migrate_photos(connection_params)
        print("Migration finished successfully!")
    except Exception as e:
        print(f"Migration failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()