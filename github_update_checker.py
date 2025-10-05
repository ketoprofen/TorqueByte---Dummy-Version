#!/usr/bin/env python3
"""
GitHub-compatible version checker for TorqueByte
This replaces the current VersionChecker class with GitHub API support
"""

from PyQt5.QtCore import QThread, pyqtSignal
import json
import configparser
import os
import requests

class GitHubVersionChecker(QThread):
    """Thread for checking for updates using GitHub API"""
    version_checked = pyqtSignal(bool, str, str, str)
    
    def __init__(self, db_config=None, current_version=None, parent=None):
        super().__init__(parent)
        self.current_version = current_version
        self.db_config = db_config
        self.load_config()
        
    def load_config(self):
        """Load configuration from database or config.ini fallback"""
        if self.db_config:
            # Load from database
            self.github_repo = self.db_config.get('updates', 'github_repo', 'ketoprofen/Torquebyte-releases')
            self.include_prereleases = self.db_config.get('updates', 'include_prereleases', True)
            print(f"✅ GitHub update config loaded from database")
        else:
            # Fallback to config file
            config = configparser.ConfigParser()
            config.read('config.ini')
            
            # Get GitHub configuration
            self.github_repo = config.get('updates', 'github_repo', fallback='ketoprofen/Torquebyte-releases')
            self.include_prereleases = config.getboolean('updates', 'include_prereleases', fallback=True)
            print(f"✅ GitHub update config loaded from config.ini (fallback)")
        
        # Build API URLs
        self.latest_url = f"https://api.github.com/repos/{self.github_repo}/releases/latest"
        self.all_releases_url = f"https://api.github.com/repos/{self.github_repo}/releases"
        
    def run(self):
        """Run the version check"""
        try:
            # Headers for GitHub API
            headers = {
                'User-Agent': 'TorqueByte-UpdateChecker/1.0',
                'Accept': 'application/vnd.github.v3+json'
            }
            
            # First try to get latest release (non-pre-release)
            try:
                response = requests.get(self.latest_url, headers=headers, timeout=10)
                if response.status_code == 200:
                    release_data = response.json()
                    self.process_release(release_data)
                    return
                elif response.status_code == 404 and self.include_prereleases:
                    # No latest release found, check all releases
                    self.check_all_releases_requests(headers)
                    return
                else:
                    self.version_checked.emit(False, "", "", f"GitHub API error: {response.status_code}")
                    return
            except requests.RequestException as e:
                self.version_checked.emit(False, "", "", f"Network error: {str(e)}")
                return
                
        except Exception as e:
            self.version_checked.emit(False, "", "", str(e))
    
    def check_all_releases_requests(self, headers):
        """Check all releases (including pre-releases) using requests"""
        try:
            response = requests.get(self.all_releases_url, headers=headers, timeout=10)
            if response.status_code == 200:
                releases = response.json()
                
                if releases:
                    # Get the first release (most recent)
                    # Filter by pre-release setting if needed
                    for release in releases:
                        if self.include_prereleases or not release.get('prerelease', False):
                            self.process_release(release)
                            return
                    
                    # If no suitable release found
                    self.version_checked.emit(False, "", "", "No suitable releases found")
                else:
                    self.version_checked.emit(False, "", "", "No releases found")
                    
            else:
                self.version_checked.emit(False, "", "", f"GitHub API error: {response.status_code}")
                
        except requests.RequestException as e:
            self.version_checked.emit(False, "", "", f"Network error: {str(e)}")
        except Exception as e:
            self.version_checked.emit(False, "", "", f"Error parsing all releases: {str(e)}")
    
    def process_release(self, release_data):
        """Process a GitHub release and check if it's newer"""
        try:
            # Extract version from tag_name (remove 'v' prefix if present)
            tag_name = release_data.get('tag_name', '')
            latest_version = tag_name.lstrip('v')
            
            # Get release information
            release_name = release_data.get('name', '')
            release_body = release_data.get('body', '')
            is_prerelease = release_data.get('prerelease', False)
            
            # Process changelog/release notes
            changelog = self.format_release_notes(release_body, release_name, is_prerelease)
            
            # Find suitable download asset
            download_url = self.find_download_asset(release_data.get('assets', []))
            
            if not download_url:
                self.version_checked.emit(False, "", "", "No suitable download found in release")
                return
            
            # Compare versions
            has_update = self.compare_versions(latest_version, self.current_version)
            
            # Emit result
            self.version_checked.emit(has_update, latest_version, download_url, changelog)
            
        except Exception as e:
            self.version_checked.emit(False, "", "", f"Error processing release: {str(e)}")
    
    def format_release_notes(self, body, name, is_prerelease):
        """Format GitHub release notes for display"""
        notes = []
        
        # Add release name
        if name:
            notes.append(f"## {name}")
        
        # Add pre-release warning
        if is_prerelease:
            notes.append("⚠️ **This is a pre-release version**")
        
        # Process markdown body
        if body:
            # Remove excessive markdown and format for display
            lines = body.split('\n')
            formatted_lines = []
            
            for line in lines:
                line = line.strip()
                if line.startswith('## '):
                    formatted_lines.append(line[3:])  # Remove ## 
                elif line.startswith('### '):
                    formatted_lines.append(f"  {line[4:]}")  # Remove ### and indent
                elif line.startswith('- '):
                    formatted_lines.append(f"  • {line[2:]}")  # Convert to bullet
                elif line.startswith('* '):
                    formatted_lines.append(f"  • {line[2:]}")  # Convert to bullet
                elif line and not line.startswith('#'):
                    formatted_lines.append(line)
            
            notes.extend(formatted_lines)
        
        return '\n'.join(notes)
    
    def find_download_asset(self, assets):
        """Find the best download asset from GitHub release"""
        if not assets:
            return None
        
        # Look for assets in priority order
        priority_patterns = [
            'TorqueByte-Setup.exe',  # Installer
            'TorqueByte.exe',        # Executable
            'TorqueByte-*.zip',      # ZIP file
            '*.exe',                  # Any executable
            '*.zip'                   # Any ZIP file
        ]
        
        for pattern in priority_patterns:
            for asset in assets:
                asset_name = asset.get('name', '')
                
                if pattern == asset_name:
                    # Exact match
                    return asset.get('browser_download_url')
                elif pattern.endswith('*'):
                    # Wildcard match
                    prefix = pattern[:-1]
                    if asset_name.startswith(prefix):
                        return asset.get('browser_download_url')
                elif pattern.startswith('*'):
                    # Suffix match
                    suffix = pattern[1:]
                    if asset_name.endswith(suffix):
                        return asset.get('browser_download_url')
        
        # If no priority match, return the first asset
        if assets:
            return assets[0].get('browser_download_url')
        
        return None
    
    def compare_versions(self, version1, version2):
        """Compare two version strings (e.g., '1.2.3' and '1.2.4')"""
        try:
            # Remove any non-numeric prefixes/suffixes
            v1_clean = self.clean_version(version1)
            v2_clean = self.clean_version(version2)
            
            v1_parts = [int(x) for x in v1_clean.split('.')]
            v2_parts = [int(x) for x in v2_clean.split('.')]
            
            # Pad with zeros if needed
            max_len = max(len(v1_parts), len(v2_parts))
            v1_parts += [0] * (max_len - len(v1_parts))
            v2_parts += [0] * (max_len - len(v2_parts))
            
            # Compare part by part
            for i in range(max_len):
                if v1_parts[i] > v2_parts[i]:
                    return True
                elif v1_parts[i] < v2_parts[i]:
                    return False
            
            return False  # Versions are equal
            
        except Exception as e:
            print(f"Error comparing versions '{version1}' and '{version2}': {e}")
            return False
    
    def clean_version(self, version):
        """Clean version string to extract numeric parts"""
        # Remove common prefixes and suffixes
        version = version.strip()
        
        # Remove 'v' prefix
        if version.startswith('v'):
            version = version[1:]
        
        # Remove suffixes like '-test', '-alpha', '-beta'
        for suffix in ['-test', '-alpha', '-beta', '-rc', '-dev']:
            if suffix in version:
                version = version.split(suffix)[0]
                break
        
        # Keep only numbers and dots
        cleaned = ''
        for char in version:
            if char.isdigit() or char == '.':
                cleaned += char
        
        # Remove trailing/leading dots
        cleaned = cleaned.strip('.')
        
        # Ensure we have a valid version
        if not cleaned or cleaned.count('.') == 0:
            return "0.0.0"
        
        return cleaned


def test_github_checker():
    """Test the GitHub version checker"""
    from PyQt5.QtWidgets import QApplication
    import sys
    
    # Create QApplication if it doesn't exist
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    
    print("Testing GitHub Version Checker...")
    print("=" * 50)
    
    checker = GitHubVersionChecker('config.ini', '1.2.1')
    
    def on_version_checked(has_update, latest_version, download_url, changelog):
        print(f"✅ Has update: {has_update}")
        print(f"✅ Latest version: {latest_version}")
        print(f"✅ Download URL: {download_url}")
        print(f"✅ Changelog preview: {changelog[:200]}...")
        app.quit()  # Quit the application after getting results
    
    checker.version_checked.connect(on_version_checked)
    checker.start()
    
    # Run the application event loop
    app.exec_()

if __name__ == "__main__":
    test_github_checker() 