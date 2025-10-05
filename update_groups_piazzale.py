#!/usr/bin/env python3
"""
Update script to add PIAZZALE group option
"""

import psycopg2
import configparser
import sys
import os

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

def update_groups_constraint():
    """Update the user_group constraint to include PIAZZALE"""
    conn = connect_db()
    if not conn:
        return False
    
    try:
        cursor = conn.cursor()
        
        print("Updating user_group constraint to include PIAZZALE...")
        
        # Drop existing constraint
        cursor.execute("""
            ALTER TABLE users 
            DROP CONSTRAINT IF EXISTS users_user_group_check
        """)
        print("Dropped existing user_group constraint")
        
        # Add new constraint with PIAZZALE
        cursor.execute("""
            ALTER TABLE users 
            ADD CONSTRAINT users_user_group_check 
            CHECK (user_group IN ('B2B', 'B2C', 'MAGAZZINO', 'PIAZZALE'))
        """)
        print("Added updated user_group constraint with PIAZZALE")
        
        conn.commit()
        cursor.close()
        conn.close()
        
        print("Groups constraint updated successfully!")
        return True
        
    except Exception as e:
        print(f"Error during update: {e}")
        conn.rollback()
        cursor.close()
        conn.close()
        return False

if __name__ == "__main__":
    print("Updating groups constraint...")
    if update_groups_constraint():
        print("Update completed successfully!")
    else:
        print("Update failed!")
        sys.exit(1)