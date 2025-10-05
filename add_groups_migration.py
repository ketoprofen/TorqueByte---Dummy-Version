#!/usr/bin/env python3
"""
Migration script to add groups functionality to the users table
This adds support for B2B, B2C, MAGAZZINO groups
"""

import psycopg2
import configparser
import sys
import os

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller."""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def connect_db():
    """Connect to the database using config.ini"""
    try:
        config = configparser.ConfigParser()
        config.read('config.ini')
        
        if 'database' not in config:
            print("Error: No 'database' section found in config.ini")
            return None
        
        db_config = config['database']
        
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

def add_groups_to_users_table():
    """Add groups column to users table and set default values"""
    conn = connect_db()
    if not conn:
        return False
    
    try:
        cursor = conn.cursor()
        
        print("Adding groups functionality to users table...")
        
        # Check if groups column already exists
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'users' AND column_name = 'user_group'
        """)
        
        if cursor.fetchone() is None:
            # Add the user_group column
            cursor.execute("""
                ALTER TABLE users 
                ADD COLUMN user_group VARCHAR(20) DEFAULT 'B2B' 
                CHECK (user_group IN ('B2B', 'B2C', 'MAGAZZINO', 'PIAZZALE'))
            """)
            print("Added user_group column to users table")
            
            # Set default group for existing users based on their role
            cursor.execute("""
                UPDATE users 
                SET user_group = CASE 
                    WHEN role IN ('admin', 'direzione') THEN 'B2B'
                    WHEN role = 'cliente' THEN 'B2C'
                    WHEN role = 'piazzalista' THEN 'MAGAZZINO'
                    WHEN role = 'consulente_tecnico' THEN 'PIAZZALE'
                    ELSE 'B2B'
                END
                WHERE user_group IS NULL
            """)
            print("Set default groups for existing users")
            
        else:
            print("user_group column already exists")
        
        # Update the role constraint to keep it current
        cursor.execute("""
            ALTER TABLE users 
            DROP CONSTRAINT IF EXISTS users_role_check
        """)
        
        cursor.execute("""
            ALTER TABLE users 
            ADD CONSTRAINT users_role_check 
            CHECK (role IN ('admin', 'consulente_tecnico', 'direzione', 'cliente', 'piazzalista'))
        """)
        print("Updated role constraints")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print("Groups migration completed successfully!")
        return True
        
    except Exception as e:
        print(f"Error during migration: {e}")
        conn.rollback()
        cursor.close()
        conn.close()
        return False

if __name__ == "__main__":
    print("Starting groups migration...")
    if add_groups_to_users_table():
        print("Migration completed successfully!")
    else:
        print("Migration failed!")
        sys.exit(1)