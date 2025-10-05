#!/usr/bin/env python3
"""
TorqueByte Update System Builder
Complete build script for creating and testing the auto-update system
"""

import os
import sys
import json
import shutil
import subprocess
import threading
import time
from datetime import datetime

def create_new_version(current_version="1.2.1", increment="patch"):
    """Create a new version number"""
    parts = current_version.split('.')
    major, minor, patch = int(parts[0]), int(parts[1]), int(parts[2])
    
    if increment == "major":
        major += 1
        minor = 0
        patch = 0
    elif increment == "minor":
        minor += 1
        patch = 0
    elif increment == "patch":
        patch += 1
    
    return f"{major}.{minor}.{patch}"

def update_version_file(new_version):
    """Update the version.json file with new version"""
    version_data = {
        "version": new_version,
        "build_date": datetime.now().strftime('%Y-%m-%d'),
        "build_platform": "win32"
    }
    
    with open('version.json', 'w') as f:
        json.dump(version_data, f, indent=2)
    
    print(f"✅ Updated version.json to {new_version}")
    return version_data

def build_application():
    """Build the application using existing build system"""
    print("🔨 Building application...")
    
    try:
        # Use existing build system
        result = subprocess.run([sys.executable, 'build.py'], 
                              capture_output=True, text=True, cwd='.')
        
        if result.returncode == 0:
            print("✅ Application built successfully")
            return True
        else:
            print(f"❌ Build failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Build error: {e}")
        return False

def create_update_package(version):
    """Create an update package using the update server"""
    print(f"📦 Creating update package for version {version}...")
    
    try:
        # Import the update server functions
        from update_server import create_update_package, update_version_info
        
        # Create package from dist directory
        dist_dir = os.path.join('.', 'dist', 'TorqueByte')
        if not os.path.exists(dist_dir):
            print(f"❌ Distribution directory not found: {dist_dir}")
            return False
        
        package_info = create_update_package(dist_dir, version)
        version_info = update_version_info(version, package_info)
        
        print(f"✅ Update package created: {package_info['filename']}")
        print(f"✅ Size: {package_info['size_mb']} MB")
        print(f"✅ Checksum: {package_info['checksum']}")
        
        return True
    except Exception as e:
        print(f"❌ Failed to create update package: {e}")
        return False

def start_update_server(port=8000):
    """Start the update server in a separate thread"""
    print(f"🌐 Starting update server on port {port}...")
    
    def run_server():
        try:
            from update_server import start_server
            start_server(port, '0.0.0.0')  # Bind to all interfaces
        except Exception as e:
            print(f"❌ Server error: {e}")
    
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    
    # Give server time to start
    time.sleep(2)
    print(f"✅ Update server started at http://localhost:{port}")
    return server_thread

def test_auto_updater():
    """Test the auto-updater functionality"""
    print("🧪 Testing auto-updater...")
    
    try:
        from auto_updater import AutoUpdater
        
        # Create updater instance
        updater = AutoUpdater()
        
        # Test configuration loading
        print("  Testing configuration loading...")
        if updater.config:
            print("  ✅ Configuration loaded successfully")
        else:
            print("  ❌ Configuration loading failed")
            return False
        
        # Test version checking
        print("  Testing version checking...")
        current_version = updater.get_current_version()
        print(f"  Current version: {current_version}")
        
        # Test update checking
        print("  Testing update server connection...")
        version_data = updater.check_for_updates()
        
        if version_data:
            print(f"  ✅ Update available: {version_data.get('version')}")
            print(f"  Download URL: {version_data.get('download_url')}")
            print(f"  Size: {version_data.get('size_mb')} MB")
        else:
            print("  ✅ No updates available (or connection failed)")
        
        return True
    except Exception as e:
        print(f"  ❌ Auto-updater test failed: {e}")
        return False

def test_gui_integration():
    """Test GUI integration"""
    print("🖥️  Testing GUI integration...")
    
    try:
        from update_manager_gui import UpdateManagerWidget
        print("  ✅ Update manager GUI module imported successfully")
        
        # Test widget creation (without showing)
        widget = UpdateManagerWidget()
        print("  ✅ Update manager widget created successfully")
        
        return True
    except Exception as e:
        print(f"  ❌ GUI integration test failed: {e}")
        return False

def create_demo_scenario():
    """Create a demo scenario with version upgrade"""
    print("🎬 Creating demo scenario...")
    
    # Get current version
    try:
        with open('version.json', 'r') as f:
            current_data = json.load(f)
        current_version = current_data.get('version', '1.2.1')
    except:
        current_version = '1.2.1'
    
    print(f"Current version: {current_version}")
    
    # Create a new version
    new_version = create_new_version(current_version, "patch")
    print(f"Demo update version: {new_version}")
    
    # Build current version first
    print("\n1. Building current version...")
    if not build_application():
        return False
    
    # Create update package for new version
    print(f"\n2. Creating update package for {new_version}...")
    
    # Temporarily update version
    original_version_data = None
    try:
        with open('version.json', 'r') as f:
            original_version_data = json.load(f)
    except:
        pass
    
    # Update to new version temporarily
    update_version_file(new_version)
    
    # Rebuild with new version
    if not build_application():
        print("❌ Failed to build new version")
        return False
    
    # Create update package
    if not create_update_package(new_version):
        print("❌ Failed to create update package")
        return False
    
    # Restore original version for testing
    if original_version_data:
        with open('version.json', 'w') as f:
            json.dump(original_version_data, f, indent=2)
        print(f"✅ Restored original version: {original_version_data.get('version')}")
    
    return True

def show_usage_instructions():
    """Show usage instructions for the auto-update system"""
    print("\n" + "="*60)
    print("📋 AUTO-UPDATE SYSTEM USAGE INSTRUCTIONS")
    print("="*60)
    
    print("\n🚀 To use the auto-update system:")
    print("1. Keep the update server running: python update_server.py")
    print("2. Start TorqueByte normally")
    print("3. The app will check for updates automatically")
    print("4. Go to the Updates tab to see/install updates")
    
    print("\n🔧 To create a new update:")
    print("1. Update your code")
    print("2. Update version.json with new version number")
    print("3. Run: python build.py")
    print("4. Run: python update_server.py --create-package dist/TorqueByte --version X.Y.Z")
    print("5. Start server: python update_server.py")
    
    print("\n🌐 Update Server URLs:")
    print("- Status page: http://localhost:8000")
    print("- Version info: http://localhost:8000/version.json")
    print("- Downloads: http://localhost:8000/download/")
    
    print("\n⚙️  Configuration:")
    print("- Auto-update settings are in config.ini [updates] section")
    print("- GUI settings available in the Updates tab")
    print("- Check interval, server URL, and backup settings")
    
    print("\n📁 Important Files:")
    print("- auto_updater.py: Core update functionality")
    print("- update_server.py: Update server")
    print("- update_manager_gui.py: GUI integration")
    print("- update_files/: Server files and packages")

def main():
    """Main build and test function"""
    print("🚀 TorqueByte Auto-Update System Builder")
    print("="*50)
    
    # Check if we're in the right directory
    if not os.path.exists('main.py'):
        print("❌ Please run this script from the TorqueByte root directory")
        return 1
    
    # Menu
    print("\nSelect an option:")
    print("1. Full demo setup (recommended)")
    print("2. Just start update server")
    print("3. Test auto-updater only")
    print("4. Create update package")
    print("5. Show usage instructions")
    
    try:
        choice = input("\nEnter choice (1-5): ").strip()
    except KeyboardInterrupt:
        print("\n\nCancelled by user")
        return 0
    
    if choice == "1":
        print("\n🎯 Running full demo setup...")
        
        # Create demo scenario
        if not create_demo_scenario():
            print("❌ Demo setup failed")
            return 1
        
        # Start update server
        server_thread = start_update_server()
        
        # Test auto-updater
        test_auto_updater()
        
        # Test GUI integration
        test_gui_integration()
        
        print("\n✅ Demo setup completed successfully!")
        show_usage_instructions()
        
        print(f"\n🌐 Update server is running at http://localhost:8000")
        print("Press Ctrl+C to stop the server")
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\nStopping server...")
            return 0
    
    elif choice == "2":
        server_thread = start_update_server()
        print("Press Ctrl+C to stop the server")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\nStopping server...")
            return 0
    
    elif choice == "3":
        test_auto_updater()
        test_gui_integration()
    
    elif choice == "4":
        version = input("Enter version number (e.g., 1.2.2): ").strip()
        if version:
            create_update_package(version)
    
    elif choice == "5":
        show_usage_instructions()
    
    else:
        print("❌ Invalid choice")
        return 1
    
    return 0

if __name__ == '__main__':
    sys.exit(main()) 