#!/usr/bin/env python3
"""
Database-based configuration system to replace config.ini dependency
This solves the issue where config.ini gets bundled into the executable
"""

import json
import time
from typing import Dict, Any, Optional
import psycopg2
from psycopg2.extras import RealDictCursor


class DatabaseConfig:
    """Database-based configuration manager"""
    
    def __init__(self, db_connection=None):
        self.conn = db_connection
        self._cache = {}
        self._cache_timeout = 300  # 5 minutes
        self._last_cache_time = 0
        
        # Initialize configuration tables
        self.initialize_config_tables()
        self.load_default_config()
    
    def is_connection_valid(self):
        """Check if database connection is still valid"""
        if not self.conn:
            return False
        try:
            if self.conn.closed:
                return False
            # Test with simple query
            cursor = self.conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            return True
        except (psycopg2.InterfaceError, psycopg2.OperationalError, psycopg2.DatabaseError):
            return False
    
    def reconnect_if_needed(self):
        """Check connection and return status for reconnection handling"""
        if self.is_connection_valid():
            return True
        
        # Connection is invalid - signal that reconnection is needed
        print("❌ Database connection lost - user needs to log in again")
        return False
    
    def initialize_config_tables(self):
        """Create configuration tables if they don't exist"""
        try:
            cursor = self.conn.cursor()
            
            # Main configuration table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS app_config (
                    section VARCHAR(50) NOT NULL,
                    key VARCHAR(100) NOT NULL,
                    value TEXT,
                    value_type VARCHAR(20) DEFAULT 'string',
                    description TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (section, key)
                )
            """)
            
            # User preferences table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_preferences (
                    user_id VARCHAR(100) NOT NULL,
                    preference_key VARCHAR(100) NOT NULL,
                    preference_value TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (user_id, preference_key)
                )
            """)
            
            # Tab state table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tab_states (
                    user_id VARCHAR(100) NOT NULL,
                    tab_name VARCHAR(100) NOT NULL,
                    is_closed BOOLEAN DEFAULT FALSE,
                    tab_order INTEGER DEFAULT 0,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (user_id, tab_name)
                )
            """)
            
            self.conn.commit()
            print("✅ Configuration tables initialized successfully")
            
        except Exception as e:
            print(f"❌ Error initializing config tables: {e}")
            self.conn.rollback()
    
    def load_default_config(self):
        """Load default configuration values if tables are empty"""
        try:
            cursor = self.conn.cursor()
            
            # Check if config already exists
            cursor.execute("SELECT COUNT(*) FROM app_config")
            count = cursor.fetchone()[0]
            
            if count == 0:
                print("📥 Loading default configuration...")
                
                # Default configuration values
                default_config = [
                    # Application settings
                    ('application', 'version', '1.2.7', 'string', 'Application version'),
                    ('application', 'build_date', '2025-01-20', 'string', 'Build date'),
                    
                    # Update settings
                    ('updates', 'check_interval_minutes', '30', 'integer', 'Update check interval'),
                    ('updates', 'auto_update', 'true', 'boolean', 'Enable automatic updates'),
                    ('updates', 'update_server', 'https://api.github.com/repos/ketoprofen/Torquebyte-releases/releases/latest', 'string', 'Update server URL'),
                    ('updates', 'github_repo', 'ketoprofen/Torquebyte-releases', 'string', 'GitHub repository'),
                    ('updates', 'include_prereleases', 'true', 'boolean', 'Include pre-releases'),
                    ('updates', 'backup_before_update', 'true', 'boolean', 'Backup before update'),
                    ('updates', 'backup_dir', 'backups', 'string', 'Backup directory'),
                    
                    # Security (non-sensitive values only)
                    ('security', 'session_timeout', '3600', 'integer', 'Session timeout in seconds'),
                    ('security', 'max_login_attempts', '5', 'integer', 'Maximum login attempts'),
                    
                    # UI settings
                    ('ui', 'default_theme', 'default', 'string', 'Default UI theme'),
                    ('ui', 'auto_refresh_interval', '60', 'integer', 'Auto refresh interval for tabs'),
                    ('ui', 'remember_window_size', 'true', 'boolean', 'Remember window size and position'),
                ]
                
                # Insert default values
                for section, key, value, value_type, description in default_config:
                    cursor.execute("""
                        INSERT INTO app_config (section, key, value, value_type, description)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (section, key) DO NOTHING
                    """, (section, key, value, value_type, description))
                
                self.conn.commit()
                print("✅ Default configuration loaded")
            
        except Exception as e:
            print(f"❌ Error loading default config: {e}")
            self.conn.rollback()
    
    def get(self, section: str, key: str, fallback: Any = None) -> Any:
        """Get configuration value"""
        try:
            # Check cache first
            cache_key = f"{section}.{key}"
            current_time = time.time()
            
            if (cache_key in self._cache and 
                current_time - self._last_cache_time < self._cache_timeout):
                return self._cache[cache_key]
            
            # Query database
            cursor = self.conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT value, value_type FROM app_config 
                WHERE section = %s AND key = %s
            """, (section, key))
            
            result = cursor.fetchone()
            if result:
                value = self._convert_value(result['value'], result['value_type'])
                self._cache[cache_key] = value
                self._last_cache_time = current_time
                return value
            
            return fallback
            
        except Exception as e:
            print(f"❌ Error getting config {section}.{key}: {e}")
            return fallback
    
    def set(self, section: str, key: str, value: Any, value_type: str = None, description: str = None):
        """Set configuration value"""
        try:
            # Auto-detect value type if not provided
            if value_type is None:
                if isinstance(value, bool):
                    value_type = 'boolean'
                elif isinstance(value, int):
                    value_type = 'integer'
                elif isinstance(value, float):
                    value_type = 'float'
                else:
                    value_type = 'string'
            
            # Convert value to string for storage
            str_value = str(value).lower() if isinstance(value, bool) else str(value)
            
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO app_config (section, key, value, value_type, description, updated_at)
                VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (section, key) DO UPDATE SET
                    value = EXCLUDED.value,
                    value_type = EXCLUDED.value_type,
                    description = COALESCE(EXCLUDED.description, app_config.description),
                    updated_at = CURRENT_TIMESTAMP
            """, (section, key, str_value, value_type, description))
            
            self.conn.commit()
            
            # Update cache
            cache_key = f"{section}.{key}"
            self._cache[cache_key] = value
            
            print(f"✅ Config updated: {section}.{key} = {value}")
            
        except Exception as e:
            print(f"❌ Error setting config {section}.{key}: {e}")
            self.conn.rollback()
    
    def _convert_value(self, value: str, value_type: str) -> Any:
        """Convert string value back to appropriate type"""
        if value_type == 'boolean':
            return value.lower() in ('true', '1', 'yes', 'on')
        elif value_type == 'integer':
            return int(value)
        elif value_type == 'float':
            return float(value)
        elif value_type == 'json':
            return json.loads(value)
        else:
            return value
    
    def get_section(self, section: str) -> Dict[str, Any]:
        """Get all values from a configuration section"""
        try:
            cursor = self.conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT key, value, value_type FROM app_config 
                WHERE section = %s
            """, (section,))
            
            result = {}
            for row in cursor.fetchall():
                result[row['key']] = self._convert_value(row['value'], row['value_type'])
            
            return result
            
        except Exception as e:
            print(f"❌ Error getting section {section}: {e}")
            return {}
    
    def save_tab_state(self, user_id: str, tab_name: str, is_closed: bool):
        """Save tab state for a user"""
        if not self.reconnect_if_needed():
            return False
            
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO tab_states (user_id, tab_name, is_closed, updated_at)
                VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (user_id, tab_name) DO UPDATE SET
                    is_closed = EXCLUDED.is_closed,
                    updated_at = CURRENT_TIMESTAMP
            """, (user_id, tab_name, is_closed))
            
            self.conn.commit()
            print(f"✅ Tab state saved: {user_id} - {tab_name} = {'closed' if is_closed else 'open'}")
            return True
            
        except (psycopg2.InterfaceError, psycopg2.OperationalError, psycopg2.DatabaseError) as e:
            print(f"❌ Database connection error saving tab state: {e}")
            return False
        except Exception as e:
            print(f"❌ Error saving tab state: {e}")
            if self.conn and not self.conn.closed:
                self.conn.rollback()
            return False
    
    def get_closed_tabs(self, user_id: str) -> list:
        """Get list of closed tabs for a user"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT tab_name FROM tab_states 
                WHERE user_id = %s AND is_closed = TRUE
                ORDER BY tab_order, tab_name
            """, (user_id,))
            
            return [row[0] for row in cursor.fetchall()]
            
        except Exception as e:
            print(f"❌ Error getting closed tabs: {e}")
            return []
    
    def save_user_preference(self, user_id: str, key: str, value: Any):
        """Save user preference"""
        try:
            str_value = json.dumps(value) if isinstance(value, (dict, list)) else str(value)
            
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO user_preferences (user_id, preference_key, preference_value, updated_at)
                VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (user_id, preference_key) DO UPDATE SET
                    preference_value = EXCLUDED.preference_value,
                    updated_at = CURRENT_TIMESTAMP
            """, (user_id, key, str_value))
            
            self.conn.commit()
            
        except Exception as e:
            print(f"❌ Error saving user preference: {e}")
            self.conn.rollback()
    
    def get_user_preference(self, user_id: str, key: str, fallback: Any = None) -> Any:
        """Get user preference"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT preference_value FROM user_preferences 
                WHERE user_id = %s AND preference_key = %s
            """, (user_id, key))
            
            result = cursor.fetchone()
            if result:
                value = result[0]
                # Try to parse as JSON first, fall back to string
                try:
                    return json.loads(value)
                except:
                    return value
            
            return fallback
            
        except Exception as e:
            print(f"❌ Error getting user preference: {e}")
            return fallback
    
    def clear_cache(self):
        """Clear the configuration cache"""
        self._cache.clear()
        self._last_cache_time = 0
    
    def get_update_config(self) -> Dict[str, Any]:
        """Get update-related configuration"""
        return self.get_section('updates')
    
    def get_app_info(self) -> Dict[str, Any]:
        """Get application information"""
        return self.get_section('application')


# Global instance
_db_config = None

def get_db_config(db_connection=None) -> DatabaseConfig:
    """Get the global database configuration instance"""
    global _db_config
    if _db_config is None or db_connection is not None:
        _db_config = DatabaseConfig(db_connection)
    return _db_config


def init_database_config(db_connection):
    """Initialize the database configuration system"""
    global _db_config
    _db_config = DatabaseConfig(db_connection)
    return _db_config


if __name__ == "__main__":
    # Test the database config system
    print("Testing Database Configuration System...")
    
    # This would normally get the connection from your main app
    # For testing, you'd need to provide a real connection
    print("Database config system ready for integration!") 