#!/usr/bin/env python3
"""
Simple test to check the web server API
"""
import requests
import json
import time
import threading
import psycopg2
import configparser
from web_server import start_web_server

def test_database():
    """Test database connection and check for data"""
    try:
        # Read database configuration
        config = configparser.ConfigParser()
        config.read('config.ini')
        
        # Connect to database
        conn = psycopg2.connect(
            host=config.get('database', 'host', fallback='192.168.1.10'),
            port=config.get('database', 'port', fallback='5433'),
            database=config.get('database', 'database', fallback='RctopcarDB1'),
            user=config.get('database', 'user', fallback='AlexDB'),
            password=config.get('database', 'password', fallback='DBAdmin2023!')
        )
        
        # Test basic query
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM dati")
            count = cursor.fetchone()[0]
            print(f"✓ Database connection successful - found {count} records in 'dati' table")
            
            # Test for specific states
            cursor.execute("SELECT DISTINCT stato FROM dati ORDER BY stato")
            states = [row[0] for row in cursor.fetchall()]
            print(f"✓ Found {len(states)} different states in database")
            print("Sample states:", states[:10])
            
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Database connection failed: {e}")
        return False

def test_web_api():
    """Test the web API endpoints"""
    try:
        # Test the grid_data endpoint
        print("\nTesting /api/grid_data endpoint...")
        response = requests.get('http://127.0.0.1:5000/api/grid_data', timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ API call successful")
            print(f"  - Status columns: {len(data.get('status_columns', []))}")
            print(f"  - Total count: {data.get('total_count', 0)}")
            print(f"  - Status vehicles keys: {list(data.get('status_vehicles', {}).keys())}")
            
            # Show sample data
            if data.get('status_vehicles'):
                for status, vehicles in list(data['status_vehicles'].items())[:3]:
                    print(f"  - {status}: {len(vehicles)} vehicles")
                    if vehicles:
                        print(f"    Sample: {vehicles[0].get('display_targa', 'N/A')}")
            
            return True
        else:
            print(f"✗ API call failed with status {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"✗ API test failed: {e}")
        return False

def start_test_server():
    """Start a test web server"""
    try:
        # Connect to database
        config = configparser.ConfigParser()
        config.read('config.ini')
        
        conn = psycopg2.connect(
            host=config.get('database', 'host', fallback='192.168.1.10'),
            port=config.get('database', 'port', fallback='5433'),
            database=config.get('database', 'database', fallback='RctopcarDB1'),
            user=config.get('database', 'user', fallback='AlexDB'),
            password=config.get('database', 'password', fallback='DBAdmin2023!')
        )
        
        print("Starting test web server...")
        start_web_server(conn, host='127.0.0.1', port=5000)
        
    except Exception as e:
        print(f"Error starting web server: {e}")

def main():
    print("TorqueByte Web Server API Test")
    print("=" * 40)
    
    # Test database first
    if not test_database():
        return
    
    # Start web server in a separate thread
    server_thread = threading.Thread(target=start_test_server, daemon=True)
    server_thread.start()
    
    # Wait for server to start
    print("\nWaiting for web server to start...")
    time.sleep(5)
    
    # Test API
    test_web_api()

if __name__ == "__main__":
    main() 