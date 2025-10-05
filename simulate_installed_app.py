#!/usr/bin/env python3
"""Simulate exactly what the installed app should do"""

import json
import configparser
from github_update_checker import GitHubVersionChecker
from PyQt5.QtWidgets import QApplication
import sys

def simulate_installed_app_update_check():
    """Simulate exactly what the installed app does"""
    
    print("=== SIMULATING INSTALLED APP UPDATE CHECK ===")
    print()
    
    # 1. Load version from version.json (like the installed app)
    print("1. Loading version from version.json files...")
    try:
        # Check all the version.json files that exist
        version_files = ['main_version.json', 'internal_version.json', 'data_version.json']
        for vf in version_files:
            try:
                with open(vf, 'r') as f:
                    version_data = json.load(f)
                    print(f"   {vf}: {version_data.get('version', 'N/A')}")
            except FileNotFoundError:
                print(f"   {vf}: NOT FOUND")
    except Exception as e:
        print(f"   Error loading versions: {e}")
    
    # 2. Use the version from internal_version.json (most likely what app uses)
    try:
        with open('internal_version.json', 'r') as f:
            version_data = json.load(f)
            current_version = version_data['version']
            print(f"✅ Using current version: {current_version}")
    except FileNotFoundError:
        current_version = "1.2.7"  # Fallback
        print(f"⚠️  Using fallback version: {current_version}")
    
    print()
    
    # 3. Load config (with the actual installed config)
    print("2. Loading configuration...")
    config = configparser.ConfigParser()
    
    # Try to use the actual installed config we copied
    config_files = ['internal_config.ini', 'config.ini']
    config_used = None
    for cf in config_files:
        try:
            config.read(cf)
            if config.has_section('updates'):
                config_used = cf
                break
        except:
            continue
    
    if config_used:
        print(f"✅ Using config file: {config_used}")
        print(f"   GitHub repo: {config.get('updates', 'github_repo', fallback='MISSING')}")
        print(f"   Include prereleases: {config.get('updates', 'include_prereleases', fallback='MISSING')}")
        print(f"   Auto update: {config.get('updates', 'auto_update', fallback='MISSING')}")
    else:
        print("❌ No valid config file found!")
        return
    
    print()
    
    # 4. Create GitHub checker with the exact parameters
    print("3. Creating GitHub version checker...")
    print(f"   Current version: {current_version}")
    print(f"   Config file: {config_used}")
    
    # Create QApplication
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    
    # Create checker
    checker = GitHubVersionChecker(config_used, current_version)
    
    print(f"   GitHub repo: {checker.github_repo}")
    print(f"   Latest URL: {checker.latest_url}")
    print(f"   Include prereleases: {checker.include_prereleases}")
    print()
    
    # 5. Run the check
    print("4. Running update check...")
    
    def on_result(has_update, latest_version, download_url, changelog):
        print(f"✅ UPDATE CHECK COMPLETE!")
        print(f"   Has update: {has_update}")
        print(f"   Latest version: {latest_version}")
        print(f"   Current version: {current_version}")
        print(f"   Download URL: {download_url}")
        print(f"   Changelog length: {len(changelog)} characters")
        
        if has_update:
            print("🎉 UPDATE SHOULD BE DETECTED!")
        else:
            print("❌ NO UPDATE DETECTED (This is the problem!)")
        
        app.quit()
    
    def on_error():
        print("❌ ERROR IN UPDATE CHECK!")
        app.quit()
    
    checker.version_checked.connect(on_result)
    checker.start()
    
    print("   Waiting for GitHub response...")
    app.exec_()

if __name__ == "__main__":
    simulate_installed_app_update_check() 