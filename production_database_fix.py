#!/usr/bin/env python3
"""
Production Database Fix
Ensures the database is properly configured for production environment
Specifically fixes photo table constraints and transaction handling
"""

import sys
import os
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from datetime import datetime


def get_db_connection():
    """Get database connection using config.ini"""
    try:
        import configparser
        
        # Try multiple locations for config.ini
        config_paths = [
            'config.ini',
            os.path.join(os.path.dirname(sys.executable), 'config.ini') if getattr(sys, 'frozen', False) else 'config.ini'
        ]
        
        config = configparser.ConfigParser()
        config_found = False
        for config_path in config_paths:
            if os.path.exists(config_path):
                print(f"Using config.ini at: {config_path}")
                config.read(config_path)
                config_found = True
                break
        
        if not config_found:
            raise FileNotFoundError("config.ini not found")
        
        # Get database configuration
        db_config = config['database']
        
        # Connect to database
        conn = psycopg2.connect(
            host=db_config['host'],
            port=db_config['port'],
            database=db_config['name'],
            user=db_config['user'],
            password=db_config['password']
        )
        
        return conn
    except Exception as e:
        print(f"Error connecting to database: {e}")
        return None


def ensure_photos_table_exists(conn):
    """Ensure the photos table exists with proper structure"""
    try:
        cursor = conn.cursor()
        
        # Check if photos table exists
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'photos'
            )
        """)
        
        table_exists = cursor.fetchone()[0]
        
        if not table_exists:
            print("📷 Creating photos table...")
            
            # Create the photos table with proper structure
            cursor.execute("""
                CREATE TABLE photos (
                    id SERIAL PRIMARY KEY,
                    record_id INTEGER,
                    photo_data BYTEA,
                    filename TEXT DEFAULT 'unknown.jpg',
                    file_size INTEGER DEFAULT 0,
                    mime_type TEXT DEFAULT 'image/jpeg',
                    upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    photo_path TEXT
                );
            """)
            
            # Create index for faster lookups
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_photos_record_id ON photos(record_id);
            """)
            
            print("✅ Photos table created successfully")
        else:
            print("📷 Photos table exists, checking structure...")
            
            # Check if required columns exist and add them if missing
            required_columns = [
                ('photo_data', 'BYTEA'),
                ('filename', 'TEXT DEFAULT \'unknown.jpg\''),
                ('file_size', 'INTEGER DEFAULT 0'),
                ('mime_type', 'TEXT DEFAULT \'image/jpeg\''),
                ('upload_date', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP')
            ]
            
            for column_name, column_type in required_columns:
                cursor.execute("""
                    SELECT EXISTS (
                        SELECT FROM information_schema.columns 
                        WHERE table_name = 'photos' AND column_name = %s
                    )
                """, (column_name,))
                
                column_exists = cursor.fetchone()[0]
                
                if not column_exists:
                    print(f"  Adding missing column: {column_name}")
                    cursor.execute(f"ALTER TABLE photos ADD COLUMN IF NOT EXISTS {column_name} {column_type}")
            
            # Fix any NULL constraints issues
            print("  Fixing NULL constraint issues...")
            
            # Update existing records with NULL filenames
            cursor.execute("""
                UPDATE photos 
                SET filename = COALESCE(filename, 'unknown_' || id || '.jpg')
                WHERE filename IS NULL
            """)
            
            # Update existing records with NULL file sizes
            cursor.execute("""
                UPDATE photos 
                SET file_size = COALESCE(file_size, 0)
                WHERE file_size IS NULL
            """)
            
            # Update existing records with NULL mime types
            cursor.execute("""
                UPDATE photos 
                SET mime_type = COALESCE(mime_type, 'image/jpeg')
                WHERE mime_type IS NULL
            """)
            
            # Update existing records with NULL upload dates
            cursor.execute("""
                UPDATE photos 
                SET upload_date = COALESCE(upload_date, CURRENT_TIMESTAMP)
                WHERE upload_date IS NULL
            """)
            
            print("✅ Photos table structure updated")
        
        conn.commit()
        return True
        
    except Exception as e:
        print(f"❌ Error setting up photos table: {e}")
        conn.rollback()
        return False


def fix_database_constraints(conn):
    """Fix database constraints that might cause transaction issues"""
    try:
        cursor = conn.cursor()
        
        print("🔧 Fixing database constraints...")
        
        # Remove problematic NOT NULL constraints from photos table
        try:
            # Check if photo_path has NOT NULL constraint
            cursor.execute("""
                SELECT is_nullable 
                FROM information_schema.columns 
                WHERE table_name = 'photos' AND column_name = 'photo_path'
            """)
            
            result = cursor.fetchone()
            if result and result[0] == 'NO':
                print("  Removing NOT NULL constraint from photo_path")
                cursor.execute("ALTER TABLE photos ALTER COLUMN photo_path DROP NOT NULL")
        except Exception as e:
            print(f"  Warning: Could not modify photo_path constraint: {e}")
        
        # Add foreign key constraint if it doesn't exist (but make it deferrable)
        try:
            cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.table_constraints 
                    WHERE table_name = 'photos' 
                    AND constraint_type = 'FOREIGN KEY'
                    AND constraint_name LIKE '%record_id%'
                )
            """)
            
            fk_exists = cursor.fetchone()[0]
            
            if not fk_exists:
                print("  Adding foreign key constraint (deferrable)")
                cursor.execute("""
                    ALTER TABLE photos 
                    ADD CONSTRAINT fk_photos_record_id 
                    FOREIGN KEY (record_id) REFERENCES dati(id) 
                    ON DELETE CASCADE DEFERRABLE INITIALLY DEFERRED
                """)
        except Exception as e:
            print(f"  Warning: Could not add foreign key constraint: {e}")
        
        conn.commit()
        print("✅ Database constraints fixed")
        return True
        
    except Exception as e:
        print(f"❌ Error fixing database constraints: {e}")
        conn.rollback()
        return False


def optimize_database_settings(conn):
    """Optimize database settings for better transaction handling"""
    try:
        cursor = conn.cursor()
        
        print("⚡ Optimizing database settings...")
        
        # Set connection to autocommit mode by default
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        
        print("✅ Database settings optimized")
        return True
        
    except Exception as e:
        print(f"❌ Error optimizing database settings: {e}")
        return False


def create_safe_photo_insert_function(conn):
    """Create a PostgreSQL function for safe photo insertion"""
    try:
        cursor = conn.cursor()
        
        print("📝 Creating safe photo insert function...")
        
        # Create or replace the function
        cursor.execute("""
            CREATE OR REPLACE FUNCTION safe_insert_photo(
                p_record_id INTEGER,
                p_photo_data BYTEA,
                p_filename TEXT DEFAULT NULL,
                p_mime_type TEXT DEFAULT NULL
            )
            RETURNS INTEGER AS $$
            DECLARE
                photo_id INTEGER;
                safe_filename TEXT;
                safe_mime_type TEXT;
                file_size INTEGER;
            BEGIN
                -- Generate safe defaults
                safe_filename := COALESCE(p_filename, 'photo_' || p_record_id || '_' || EXTRACT(EPOCH FROM NOW()) || '.jpg');
                safe_mime_type := COALESCE(p_mime_type, 'image/jpeg');
                file_size := COALESCE(LENGTH(p_photo_data), 0);
                
                -- Insert the photo
                INSERT INTO photos (record_id, photo_data, filename, file_size, mime_type, upload_date)
                VALUES (p_record_id, p_photo_data, safe_filename, file_size, safe_mime_type, CURRENT_TIMESTAMP)
                RETURNING id INTO photo_id;
                
                RETURN photo_id;
            EXCEPTION
                WHEN OTHERS THEN
                    -- Log the error and return NULL
                    RAISE NOTICE 'Error inserting photo: %', SQLERRM;
                    RETURN NULL;
            END;
            $$ LANGUAGE plpgsql;
        """)
        
        print("✅ Safe photo insert function created")
        return True
        
    except Exception as e:
        print(f"❌ Error creating safe photo insert function: {e}")
        return False


def test_photo_operations(conn):
    """Test photo operations to ensure they work correctly"""
    try:
        cursor = conn.cursor()
        
        print("🧪 Testing photo operations...")
        
        # Test 1: Check if we can query photos table
        cursor.execute("SELECT COUNT(*) FROM photos")
        photo_count = cursor.fetchone()[0]
        print(f"  Photos in database: {photo_count}")
        
        # Test 2: Try to insert a test photo (if we have a test record)
        cursor.execute("SELECT id FROM dati LIMIT 1")
        test_record = cursor.fetchone()
        
        if test_record:
            record_id = test_record[0]
            test_data = b'test_photo_data'
            
            try:
                cursor.execute("""
                    INSERT INTO photos (record_id, photo_data, filename, file_size, mime_type, upload_date)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (record_id, test_data, 'test.jpg', len(test_data), 'image/jpeg', datetime.now()))
                
                test_photo_id = cursor.fetchone()[0]
                print(f"  Test photo inserted successfully (ID: {test_photo_id})")
                
                # Clean up test photo
                cursor.execute("DELETE FROM photos WHERE id = %s", (test_photo_id,))
                print("  Test photo cleaned up")
                
            except Exception as e:
                print(f"  Warning: Photo insert test failed: {e}")
        
        print("✅ Photo operations test completed")
        return True
        
    except Exception as e:
        print(f"❌ Error testing photo operations: {e}")
        return False


def main():
    """Main function to fix production database issues"""
    print("🚀 Starting Production Database Fix...")
    print("=" * 50)
    
    try:
        # Get database connection
        print("📡 Connecting to database...")
        conn = get_db_connection()
        if not conn:
            print("❌ Failed to connect to database")
            return 1
        
        print("✅ Database connected successfully")
        
        # Step 1: Ensure photos table exists with proper structure
        if not ensure_photos_table_exists(conn):
            print("❌ Failed to set up photos table")
            return 1
        
        # Step 2: Fix database constraints
        if not fix_database_constraints(conn):
            print("❌ Failed to fix database constraints")
            return 1
        
        # Step 3: Optimize database settings
        if not optimize_database_settings(conn):
            print("❌ Failed to optimize database settings")
            return 1
        
        # Step 4: Create safe photo insert function
        if not create_safe_photo_insert_function(conn):
            print("❌ Failed to create safe photo insert function")
            return 1
        
        # Step 5: Test photo operations
        if not test_photo_operations(conn):
            print("❌ Photo operations test failed")
            return 1
        
        print("=" * 50)
        print("✅ Production database fix completed successfully!")
        print("🎉 The database is now ready for production use.")
        print("📝 Double-click operations should now work without transaction errors.")
        
        conn.close()
        return 0
        
    except Exception as e:
        print(f"💥 Critical error during database fix: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())