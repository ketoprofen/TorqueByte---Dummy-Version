#!/usr/bin/env python3
"""
Debug script to test the update system and find why 1.2.6 isn't being detected
"""

import json
import configparser
import requests
from github_update_checker import GitHubVersionChecker

def test_config():
    """Test configuration loading"""
    print("=" * 60)
    print("1. TESTING CONFIGURATION")
    print("=" * 60)
    
    config = configparser.ConfigParser()
    config.read('config.ini')
    
    print(f"✓ Current version from config: {config.get('application', 'version')}")
    print(f"✓ GitHub repo: {config.get('updates', 'github_repo')}")
    print(f"✓ Update server: {config.get('updates', 'update_server')}")
    print(f"✓ Include prereleases: {config.get('updates', 'include_prereleases')}")
    print()

def test_github_api():
    """Test direct GitHub API call"""
    print("=" * 60)
    print("2. TESTING GITHUB API DIRECTLY")
    print("=" * 60)
    
    config = configparser.ConfigParser()
    config.read('config.ini')
    
    github_repo = config.get('updates', 'github_repo', fallback='')
    latest_url = f"https://api.github.com/repos/{github_repo}/releases/latest"
    all_releases_url = f"https://api.github.com/repos/{github_repo}/releases"
    
    headers = {
        'User-Agent': 'TorqueByte-UpdateChecker/1.0',
        'Accept': 'application/vnd.github.v3+json'
    }
    
    print(f"✓ Testing latest release URL: {latest_url}")
    
    try:
        response = requests.get(latest_url, headers=headers, timeout=10)
        print(f"✓ Response status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Latest release tag: {data.get('tag_name')}")
            print(f"✓ Release name: {data.get('name')}")
            print(f"✓ Is prerelease: {data.get('prerelease')}")
            print(f"✓ Assets count: {len(data.get('assets', []))}")
            
            for asset in data.get('assets', []):
                print(f"  - Asset: {asset.get('name')} ({asset.get('browser_download_url')})")
        else:
            print(f"✗ Error response: {response.text}")
            
    except Exception as e:
        print(f"✗ Exception: {e}")
    
    print()
    
    print(f"✓ Testing all releases URL: {all_releases_url}")
    try:
        response = requests.get(all_releases_url, headers=headers, timeout=10)
        print(f"✓ Response status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Total releases: {len(data)}")
            
            for i, release in enumerate(data[:5]):  # Show first 5 releases
                print(f"  {i+1}. Tag: {release.get('tag_name')} | Name: {release.get('name')} | Prerelease: {release.get('prerelease')}")
                
        else:
            print(f"✗ Error response: {response.text}")
            
    except Exception as e:
        print(f"✗ Exception: {e}")
    
    print()

def test_version_comparison():
    """Test version comparison logic"""
    print("=" * 60)
    print("3. TESTING VERSION COMPARISON")
    print("=" * 60)
    
    # Create a temporary checker to test version comparison
    checker = GitHubVersionChecker('config.ini', '1.2.5')
    
    test_cases = [
        ('1.2.6', '1.2.5'),  # Should be True (newer)
        ('1.2.5', '1.2.5'),  # Should be False (same)
        ('1.2.4', '1.2.5'),  # Should be False (older)
        ('v1.2.6', '1.2.5'), # Should be True (with v prefix)
        ('2.0.0', '1.2.5'),  # Should be True (major version)
        ('1.3.0', '1.2.5'),  # Should be True (minor version)
    ]
    
    for version1, version2 in test_cases:
        result = checker.compare_versions(version1, version2)
        status = "✓" if result else "✗"
        print(f"{status} {version1} > {version2}: {result}")
    
    print()

def test_current_version_detection():
    """Test how current version is detected"""
    print("=" * 60)
    print("4. TESTING CURRENT VERSION DETECTION")
    print("=" * 60)
    
    # Test config-based detection
    config = configparser.ConfigParser()
    config.read('config.ini')
    config_version = config.get('application', 'version', fallback='unknown')
    print(f"✓ Version from config.ini: {config_version}")
    
    # Test how GitHubVersionChecker gets current version
    checker = GitHubVersionChecker('config.ini', '1.2.5')
    print(f"✓ Current version in checker: {checker.current_version}")
    
    # Test the actual version the app is using
    try:
        from info_aggiornamenti_tab import InfoAggiornamenti
        info_tab = InfoAggiornamenti()
        print(f"✓ Version from InfoAggiornamenti: {info_tab.current_version}")
    except Exception as e:
        print(f"✗ Error getting version from InfoAggiornamenti: {e}")
    
    print()

def test_full_update_check():
    """Test the full update check process"""
    print("=" * 60)
    print("5. TESTING FULL UPDATE CHECK PROCESS")
    print("=" * 60)
    
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import QTimer
    import sys
    
    # Create QApplication if it doesn't exist
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    
    print("Starting full update check with current version 1.2.5...")
    
    checker = GitHubVersionChecker('config.ini', '1.2.5')
    
    results = {}
    
    def on_version_checked(has_update, latest_version, download_url, changelog):
        results['has_update'] = has_update
        results['latest_version'] = latest_version
        results['download_url'] = download_url
        results['changelog'] = changelog
        
        print(f"✓ Update check completed!")
        print(f"  - Has update: {has_update}")
        print(f"  - Latest version: {latest_version}")
        print(f"  - Download URL: {download_url}")
        print(f"  - Changelog length: {len(changelog)} chars")
        
        if has_update:
            print(f"🎉 UPDATE DETECTED: {latest_version} > 1.2.5")
        else:
            print(f"❌ NO UPDATE DETECTED")
            print(f"   Current: 1.2.5")
            print(f"   Latest: {latest_version}")
        
        app.quit()
    
    def timeout():
        print("✗ Update check timed out after 30 seconds")
        app.quit()
    
    checker.version_checked.connect(on_version_checked)
    checker.start()
    
    # Set a timeout
    timer = QTimer()
    timer.timeout.connect(timeout)
    timer.start(30000)  # 30 seconds
    
    # Run the application event loop
    app.exec_()
    
    return results

if __name__ == "__main__":
    print("🔍 DEBUGGING UPDATE SYSTEM - WHY 1.2.6 ISN'T DETECTED")
    print("=" * 60)
    
    test_config()
    test_github_api()
    test_version_comparison()
    test_current_version_detection()
    results = test_full_update_check()
    
    print("\n" + "=" * 60)
    print("🎯 FINAL RESULTS")
    print("=" * 60)
    
    if results.get('has_update'):
        print(f"✅ SUCCESS: Update system is working correctly!")
        print(f"   Detected version {results.get('latest_version')} as newer than 1.2.5")
    else:
        print(f"❌ PROBLEM: Update system is not detecting 1.2.6!")
        print(f"   Latest version found: {results.get('latest_version', 'None')}")
        print(f"   This indicates an issue with:")
        print(f"   - GitHub release configuration")
        print(f"   - Version comparison logic")
        print(f"   - API response parsing")
    
    print("\n🛠️  TROUBLESHOOTING STEPS:")
    print("1. Check if 1.2.6 release exists on GitHub")
    print("2. Verify release is not marked as prerelease (if include_prereleases=false)")
    print("3. Ensure release has proper assets attached")
    print("4. Check version tag format (should be 'v1.2.6' or '1.2.6')") 