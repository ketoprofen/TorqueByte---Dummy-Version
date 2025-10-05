#!/usr/bin/env python3
"""
TorqueByte Auto-Updater
Enhanced auto-update system that integrates with application startup
"""

import os
import sys
import json
import shutil
import zipfile
import tempfile
import hashlib
import configparser
import subprocess
from datetime import datetime, timedelta
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
import ssl

class AutoUpdater:
    """Main auto-updater class with comprehensive update functionality"""
    
    def __init__(self, app_dir=None, config_file="config.ini"):
        self.app_dir = app_dir or self.get_app_directory()
        self.config_file = os.path.join(self.app_dir, config_file)
        self.temp_dir = tempfile.mkdtemp(prefix="dbB2B_update_")
        
        # Load configuration
        self.config = self.load_config()
        
        # Initialize logging
        self.log_messages = []
        
    def get_app_directory(self):
        """Get the application directory based on execution environment"""
        if getattr(sys, 'frozen', False):
            # Running as compiled executable
            return os.path.dirname(sys.executable)
        else:
            # Running as Python script
            return os.path.dirname(os.path.abspath(__file__))
    
    def load_config(self):
        """Load configuration from config.ini"""
        config = configparser.ConfigParser()
        
        try:
            config.read(self.config_file)
        except Exception as e:
            self.log(f"Warning: Could not read config file: {e}")
        
        # Ensure updates section exists with defaults
        if 'updates' not in config:
            config['updates'] = {}
        
        updates = config['updates']
        
        # Set default values
        defaults = {
            'auto_update': 'True',
            'check_interval_minutes': '30',
            'update_server': 'http://localhost:8000',
            'last_check': '0',
            'backup_count': '3',
            'critical_updates_only': 'False'
        }
        
        for key, default_value in defaults.items():
            if key not in updates:
                updates[key] = default_value
        
        return config
    
    def save_config(self):
        """Save configuration back to file"""
        try:
            with open(self.config_file, 'w') as f:
                self.config.write(f)
        except Exception as e:
            self.log(f"Error saving config: {e}")
    
    def log(self, message):
        """Add message to log"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f"[{timestamp}] {message}"
        self.log_messages.append(log_message)
        print(log_message)
    
    def get_current_version(self):
        """Get current application version"""
        version_file = os.path.join(self.app_dir, 'version.json')
        try:
            with open(version_file, 'r') as f:
                version_data = json.load(f)
                return version_data.get('version', '1.0.0')
        except:
            return '1.0.0'
    
    def should_check_for_updates(self):
        """Determine if we should check for updates based on interval"""
        if not self.config.getboolean('updates', 'auto_update', fallback=True):
            return False
        
        last_check = self.config.getint('updates', 'last_check', fallback=0)
        check_interval = self.config.getint('updates', 'check_interval_minutes', fallback=30)
        
        if last_check == 0:
            return True  # Never checked before
        
        last_check_time = datetime.fromtimestamp(last_check)
        next_check_time = last_check_time + timedelta(minutes=check_interval)
        
        return datetime.now() >= next_check_time
    
    def check_for_updates(self):
        """Check for available updates"""
        self.log("Checking for updates...")
        
        update_server = self.config.get('updates', 'update_server', fallback='http://localhost:8000')
        version_url = f"{update_server}/version.json"
        
        try:
            # Create SSL context that doesn't verify certificates (for testing)
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
            
            # Make request
            request = Request(version_url)
            request.add_header('User-Agent', 'TorqueByte-AutoUpdater/1.0')
            
            with urlopen(request, context=ssl_context, timeout=10) as response:
                version_data = json.loads(response.read().decode())
            
            # Update last check time
            self.config.set('updates', 'last_check', str(int(datetime.now().timestamp())))
            self.save_config()
            
            # Compare versions
            current_version = self.get_current_version()
            latest_version = version_data.get('version', '0.0.0')
            
            if self.compare_versions(latest_version, current_version):
                self.log(f"Update available: {current_version} -> {latest_version}")
                return version_data
            else:
                self.log(f"Already up to date: {current_version}")
                return None
                
        except (URLError, HTTPError) as e:
            self.log(f"Network error checking for updates: {e}")
            return None
        except Exception as e:
            self.log(f"Error checking for updates: {e}")
            return None
    
    def compare_versions(self, version1, version2):
        """Compare two version strings, return True if version1 > version2"""
        try:
            v1_parts = [int(x) for x in version1.split('.')]
            v2_parts = [int(x) for x in version2.split('.')]
            
            # Pad with zeros
            max_len = max(len(v1_parts), len(v2_parts))
            v1_parts.extend([0] * (max_len - len(v1_parts)))
            v2_parts.extend([0] * (max_len - len(v2_parts)))
            
            return v1_parts > v2_parts
        except:
            return False
    
    def download_update(self, version_data, progress_callback=None):
        """Download the update package"""
        download_url = version_data.get('download_url')
        if not download_url:
            raise Exception("No download URL provided")
        
        self.log(f"Downloading update from: {download_url}")
        
        # Create SSL context
        ssl_context = ssl.create_default_context()
        ssl_context.check_hostname = False
        ssl_context.verify_mode = ssl.CERT_NONE
        
        # Download the file
        filename = f"TorqueByte-{version_data['version']}.zip"
        download_path = os.path.join(self.temp_dir, filename)
        
        try:
            request = Request(download_url)
            request.add_header('User-Agent', 'TorqueByte-AutoUpdater/1.0')
            
            with urlopen(request, context=ssl_context, timeout=30) as response:
                total_size = int(response.headers.get('Content-Length', 0))
                downloaded = 0
                
                with open(download_path, 'wb') as f:
                    while True:
                        chunk = response.read(8192)
                        if not chunk:
                            break
                        f.write(chunk)
                        downloaded += len(chunk)
                        
                        if progress_callback and total_size > 0:
                            progress = int((downloaded / total_size) * 100)
                            progress_callback(progress)
            
            # Verify checksum if provided
            expected_checksum = version_data.get('checksum')
            if expected_checksum:
                if not self.verify_checksum(download_path, expected_checksum):
                    raise Exception("Checksum verification failed")
            
            self.log(f"Download completed: {download_path}")
            return download_path
            
        except Exception as e:
            self.log(f"Download failed: {e}")
            raise
    
    def verify_checksum(self, file_path, expected_checksum):
        """Verify file checksum"""
        try:
            with open(file_path, 'rb') as f:
                file_hash = hashlib.sha256(f.read()).hexdigest()
            return file_hash.lower() == expected_checksum.lower()
        except:
            return False
    
    def backup_current_version(self):
        """Create backup of current application"""
        backup_dir = os.path.join(self.app_dir, 'backups')
        os.makedirs(backup_dir, exist_ok=True)
        
        # Clean old backups
        self.cleanup_old_backups(backup_dir)
        
        # Create new backup
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_name = f"backup_{timestamp}"
        backup_path = os.path.join(backup_dir, backup_name)
        
        self.log(f"Creating backup: {backup_path}")
        
        try:
            # Copy important files to backup
            os.makedirs(backup_path, exist_ok=True)
            
            for item in os.listdir(self.app_dir):
                item_path = os.path.join(self.app_dir, item)
                
                # Skip certain directories
                if item in ['backups', 'logs', 'temp', '__pycache__']:
                    continue
                
                backup_item_path = os.path.join(backup_path, item)
                
                if os.path.isdir(item_path):
                    shutil.copytree(item_path, backup_item_path, ignore=shutil.ignore_patterns('*.pyc', '*.log'))
                else:
                    shutil.copy2(item_path, backup_item_path)
            
            self.log(f"Backup created successfully: {backup_path}")
            return backup_path
            
        except Exception as e:
            self.log(f"Backup failed: {e}")
            raise
    
    def cleanup_old_backups(self, backup_dir):
        """Remove old backups, keeping only the most recent ones"""
        max_backups = self.config.getint('updates', 'backup_count', fallback=3)
        
        if not os.path.exists(backup_dir):
            return
        
        # Get all backup directories
        backups = []
        for item in os.listdir(backup_dir):
            item_path = os.path.join(backup_dir, item)
            if os.path.isdir(item_path) and item.startswith('backup_'):
                backups.append((item_path, os.path.getctime(item_path)))
        
        # Sort by creation time (newest first)
        backups.sort(key=lambda x: x[1], reverse=True)
        
        # Remove old backups
        for backup_path, _ in backups[max_backups:]:
            try:
                shutil.rmtree(backup_path)
                self.log(f"Removed old backup: {backup_path}")
            except Exception as e:
                self.log(f"Failed to remove old backup {backup_path}: {e}")
    
    def install_update(self, update_file, progress_callback=None):
        """Install the downloaded update"""
        self.log(f"Installing update from: {update_file}")
        
        try:
            # Extract update
            extract_dir = os.path.join(self.temp_dir, 'extract')
            os.makedirs(extract_dir, exist_ok=True)
            
            if progress_callback:
                progress_callback(10, "Extracting update...")
            
            with zipfile.ZipFile(update_file, 'r') as zip_ref:
                zip_ref.extractall(extract_dir)
            
            if progress_callback:
                progress_callback(30, "Creating backup...")
            
            # Create backup
            backup_path = self.backup_current_version()
            
            if progress_callback:
                progress_callback(50, "Installing files...")
            
            # Install new files
            self.copy_update_files(extract_dir, self.app_dir)
            
            if progress_callback:
                progress_callback(90, "Finalizing installation...")
            
            # Update version info
            self.update_local_version()
            
            if progress_callback:
                progress_callback(100, "Update completed!")
            
            self.log("Update installed successfully!")
            return True
            
        except Exception as e:
            self.log(f"Installation failed: {e}")
            raise
    
    def copy_update_files(self, source_dir, target_dir):
        """Copy update files to target directory"""
        for root, dirs, files in os.walk(source_dir):
            # Calculate relative path
            rel_path = os.path.relpath(root, source_dir)
            target_root = os.path.join(target_dir, rel_path) if rel_path != '.' else target_dir
            
            # Create target directory
            os.makedirs(target_root, exist_ok=True)
            
            # Copy files
            for file in files:
                source_file = os.path.join(root, file)
                target_file = os.path.join(target_root, file)
                
                # Skip certain files
                if file.endswith(('.log', '.tmp')) or file.startswith('.'):
                    continue
                
                try:
                    shutil.copy2(source_file, target_file)
                    self.log(f"Updated: {os.path.relpath(target_file, target_dir)}")
                except Exception as e:
                    self.log(f"Failed to copy {file}: {e}")
    
    def update_local_version(self):
        """Update the local version.json file"""
        version_file = os.path.join(self.app_dir, 'version.json')
        try:
            # The version.json should have been updated by the copy process
            # Just log that we're using the new version
            with open(version_file, 'r') as f:
                version_data = json.load(f)
            new_version = version_data.get('version', 'Unknown')
            self.log(f"Application updated to version: {new_version}")
        except Exception as e:
            self.log(f"Could not read new version info: {e}")
    
    def rollback_update(self, backup_path):
        """Rollback to a previous backup"""
        self.log(f"Rolling back to backup: {backup_path}")
        
        try:
            # Copy backup files back
            for item in os.listdir(backup_path):
                source = os.path.join(backup_path, item)
                target = os.path.join(self.app_dir, item)
                
                # Remove current file/directory
                if os.path.exists(target):
                    if os.path.isdir(target):
                        shutil.rmtree(target)
                    else:
                        os.remove(target)
                
                # Copy backup
                if os.path.isdir(source):
                    shutil.copytree(source, target)
                else:
                    shutil.copy2(source, target)
            
            self.log("Rollback completed successfully")
            return True
            
        except Exception as e:
            self.log(f"Rollback failed: {e}")
            return False
    
    def cleanup(self):
        """Cleanup temporary files"""
        try:
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
        except Exception as e:
            self.log(f"Cleanup warning: {e}")
    
    def restart_application(self):
        """Restart the application after update"""
        self.log("Restarting application...")
        
        try:
            if getattr(sys, 'frozen', False):
                # Running as executable
                exe_path = sys.executable
                subprocess.Popen([exe_path], cwd=self.app_dir)
            else:
                # Running as script
                script_path = os.path.join(self.app_dir, 'main.py')
                subprocess.Popen([sys.executable, script_path], cwd=self.app_dir)
            
            # Exit current process
            sys.exit(0)
            
        except Exception as e:
            self.log(f"Failed to restart application: {e}")
            raise

def check_and_update(silent=True, progress_callback=None, completion_callback=None):
    """
    Main function to check for and install updates
    Returns True if update was installed, False otherwise
    """
    updater = AutoUpdater()
    
    try:
        # Check if we should look for updates
        if not updater.should_check_for_updates():
            if not silent:
                updater.log("Update check skipped (too soon)")
            return False
        
        # Check for updates
        version_data = updater.check_for_updates()
        if not version_data:
            if not silent:
                updater.log("No updates available")
            return False
        
        # For now, just log that an update is available
        # Full update installation will be implemented in the GUI
        updater.log(f"Update available: {version_data.get('version')}")
        
        if completion_callback:
            completion_callback(True, f"Update available: {version_data.get('version')}")
        
        return True
        
    except Exception as e:
        error_msg = f"Update check failed: {e}"
        updater.log(error_msg)
        
        if completion_callback:
            completion_callback(False, error_msg)
        
        return False

if __name__ == '__main__':
    # Command line interface for testing
    import argparse
    
    parser = argparse.ArgumentParser(description='TorqueByte Auto-Updater')
    parser.add_argument('--check', action='store_true', help='Check for updates')
    parser.add_argument('--force', action='store_true', help='Force update check')
    parser.add_argument('--silent', action='store_true', help='Run silently')
    
    args = parser.parse_args()
    
    if args.check or args.force:
        def progress_callback(percent, message=""):
            print(f"Progress: {percent}% {message}")
        
        def completion_callback(success, message):
            print(f"Result: {'Success' if success else 'Failed'} - {message}")
        
        check_and_update(
            silent=args.silent,
            progress_callback=progress_callback,
            completion_callback=completion_callback
        )
    else:
        print("TorqueByte Auto-Updater")
        print("Use --check to check for updates")
        print("Use --force to force an update check") 