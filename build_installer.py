#!/usr/bin/env python3
"""
Build script for creating TorqueByte installer
This script builds the application and creates an NSIS installer
"""

import os
import sys
import shutil
import subprocess
import json
from datetime import datetime
from build import clean_build, VERSION
import PyInstaller.__main__
import configparser

def build_app_for_installer():
    """Build the application specifically for installer (force directory mode)"""
    print("Building application for installer (directory mode)...")
    
    # Import build functions
    from build import (ensure_config_file, create_version_info, ensure_web_server_structure,
                      check_stato_lavorazioni_files, verify_web_assets_included,
                      create_antivirus_friendly_build, create_code_signing_info,
                      optimize_for_antivirus, create_icon, collect_data_files)
    
    # Make sure config.ini exists and has all required sections
    ensure_config_file()
    
    # Create version info file
    create_version_info()
    
    # Ensure web server structure exists
    ensure_web_server_structure()
    
    # Check stato lavorazioni files
    check_stato_lavorazioni_files()
    
    # Verify web assets are included
    verify_web_assets_included()
    
    # Configure antivirus-friendly build
    manifest_path, temp_build_dir = create_antivirus_friendly_build()
    create_code_signing_info()
    optimizations = optimize_for_antivirus()
    
    # Create icon from logo_2.png
    has_icon = create_icon()
    
    # Collect data files
    data_files = collect_data_files()
    
    # Define app name
    app_name = "TorqueByte"
    
    # FORCE directory mode - don't use spec file
    args = [
        'main.py',                     # Main script
        f'--name={app_name}',          # Name of the executable
        '--clean',                      # Clean PyInstaller cache
        '--noconfirm',                  # Replace existing build without asking
        '--onedir',                     # FORCE directory mode
        '--windowed',                   # No console window
        '--add-data=logo_2.png;.',        # Include logo_2.png
        '--add-data=config.ini;.',      # Include config.ini
        '--add-data=version.json;.',    # Include version info
        f'--manifest={manifest_path}',  # Add Windows manifest
        '--noupx',                      # Disable UPX compression
        
        # Exclude modules that commonly trigger false positives
        '--exclude-module=tkinter',
        '--exclude-module=turtle', 
        '--exclude-module=test',
        '--exclude-module=unittest',
        '--exclude-module=doctest',
        '--exclude-module=pdb',
        '--exclude-module=profile',
        '--exclude-module=pstats',
        '--exclude-module=cProfile',
        
        # Hidden imports for all dependencies
        '--hidden-import=psycopg2',
        '--hidden-import=bcrypt',
        '--hidden-import=keyring',
        '--hidden-import=configparser',
        '--hidden-import=json',
        '--hidden-import=datetime',
        '--hidden-import=PyQt5.QtCore',
        '--hidden-import=PyQt5.QtGui',
        '--hidden-import=PyQt5.QtWidgets',
        '--hidden-import=PyQt5.QtNetwork',
        '--hidden-import=PyQt5.QtSql',
        '--hidden-import=pkg_resources.py2_warn',
        '--hidden-import=packaging.version',
        '--hidden-import=packaging.specifiers',
        '--hidden-import=packaging.requirements',
        '--hidden-import=win32timezone',
        '--hidden-import=win32api',
        '--hidden-import=win32con',
        '--hidden-import=pywintypes',
        '--hidden-import=os.path',
        '--hidden-import=mimetypes',
    ]
    
    # Add icon if available
    if has_icon:
        args.append('--icon=logo_2.ico')
    
    # Add all data files (with existence check)
    for src, dest in data_files:
        if os.path.exists(src):
            args.append(f'--add-data={src};{dest}')
        else:
            print(f"Warning: Skipping missing file: {src}")
    
    # Add specific data files for web functionality
    if os.path.exists('templates'):
        args.append('--add-data=templates;templates')
    if os.path.exists('static'):
        args.append('--add-data=static;static')
    if os.path.exists('assets'):
        args.append('--add-data=assets;assets')
    
    # Add any HTML files in root
    import glob
    html_files = glob.glob('*.html')
    for html_file in html_files:
        if os.path.exists(html_file):
            args.append(f'--add-data={html_file};.')
    
    # Add stato lavorazioni files specifically
    lavorazioni_files = glob.glob('*lavorazioni*')
    for lav_file in lavorazioni_files:
        if os.path.isfile(lav_file) and os.path.exists(lav_file):
            args.append(f'--add-data={lav_file};.')
    
    try:
        print("Running PyInstaller with directory mode...")
        print("This will create dist/TorqueByte/ directory instead of single exe")
        
        # Run PyInstaller
        PyInstaller.__main__.run(args)
        print("PyInstaller completed successfully!")
        return True
    except Exception as e:
        print(f"Error during build: {e}")
        return False

def prepare_installer_build():
    """Prepare the build for installer creation"""
    print("Preparing installer build...")
    
    # Clean previous builds
    clean_build()
    
    # Build the application in directory mode (forced)
    print("Building application in directory mode...")
    success = build_app_for_installer()
    
    if not success:
        print("Build failed! Cannot create installer.")
        return False
    
    # Verify the build exists
    dist_dir = os.path.join("dist", "TorqueByte")
    if not os.path.exists(dist_dir):
        print(f"Error: Build directory not found at {dist_dir}")
        print("Let's check what was actually created:")
        if os.path.exists("dist"):
            dist_contents = os.listdir("dist")
            print(f"Contents of dist/: {dist_contents}")
            
            # If we have a single exe, inform user
            if "TorqueByte.exe" in dist_contents:
                print("Found TorqueByte.exe instead of directory!")
                print("The build is still creating a single executable.")
                print("This might be due to spec file interference.")
        return False
    
    print(f"Application built successfully in {dist_dir}")
    return True

def copy_installer_files():
    """Copy necessary files to installer directory"""
    print("Copying installer files...")
    
    # Ensure installer directory exists
    installer_dir = "installer"
    if not os.path.exists(installer_dir):
        os.makedirs(installer_dir)
    
    # Copy icon if it exists
    if os.path.exists("logo_2.ico"):
        shutil.copy2("logo_2.ico", installer_dir)
    elif os.path.exists("logo_2.png"):
        # Convert PNG to ICO if needed
        try:
            from PIL import Image
            img = Image.open("logo_2.png")
            ico_path = os.path.join(installer_dir, "logo_2.ico")
            img.save(ico_path, format='ICO')
            print("Converted logo_2.png to logo_2.ico for installer")
        except ImportError:
            print("Warning: Could not convert logo_2.png to ICO (PIL not available)")
        except Exception as e:
            print(f"Warning: Could not convert logo: {e}")
    
    # Copy configuration dialog
    if os.path.exists("config_dialog.py"):
        shutil.copy2("config_dialog.py", installer_dir)
    
    # Copy version info
    if os.path.exists("version.json"):
        shutil.copy2("version.json", installer_dir)
    
    print("Installer files copied successfully")

def update_nsis_version():
    """Update version information in NSIS script"""
    nsi_file = os.path.join("installer", "TorqueByte.nsi")
    
    if not os.path.exists(nsi_file):
        print("Warning: NSIS script not found")
        return
    
    # Read version from version.json
    try:
        with open("version.json", 'r') as f:
            version_data = json.load(f)
            version = version_data.get('version', '1.0.0')
    except:
        version = VERSION
    
    # Parse version
    version_parts = version.split('.')
    major = version_parts[0] if len(version_parts) > 0 else "1"
    minor = version_parts[1] if len(version_parts) > 1 else "0"
    build = version_parts[2] if len(version_parts) > 2 else "0"
    
    # Read NSI file
    with open(nsi_file, 'r') as f:
        content = f.read()
    
    # Update version numbers
    content = content.replace("!define VERSIONMAJOR 1", f"!define VERSIONMAJOR {major}")
    content = content.replace("!define VERSIONMINOR 2", f"!define VERSIONMINOR {minor}")
    content = content.replace("!define VERSIONBUILD 1", f"!define VERSIONBUILD {build}")
    
    # Write back
    with open(nsi_file, 'w') as f:
        f.write(content)
    
    print(f"Updated NSIS script version to {version}")

def compile_installer():
    """Compile the NSIS installer"""
    print("Compiling NSIS installer...")
    
    # Check if NSIS is installed
    nsis_paths = [
        r"C:\Program Files (x86)\NSIS\makensis.exe",
        r"C:\Program Files\NSIS\makensis.exe",
        "makensis.exe"  # If in PATH
    ]
    
    makensis_path = None
    for path in nsis_paths:
        if os.path.exists(path) or path == "makensis.exe":
            try:
                # Test if makensis is available
                result = subprocess.run([path, "/VERSION"], 
                                     capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    makensis_path = path
                    break
            except (subprocess.TimeoutExpired, FileNotFoundError, subprocess.SubprocessError):
                continue
    
    if not makensis_path:
        print("Error: NSIS not found!")
        print("Please install NSIS from https://nsis.sourceforge.io/")
        print("After installation, NSIS should be available at one of these locations:")
        for path in nsis_paths[:-1]:  # Exclude the PATH version
            print(f"  {path}")
        return False
    
    # Compile the installer - use the simple version
    nsi_file = "TorqueByte_Simple.nsi"  # Use the working version
    
    try:
        cmd = [makensis_path, nsi_file]
        print(f"Running: {' '.join(cmd)} (from installer directory)")
        
        result = subprocess.run(cmd, cwd="installer", 
                              capture_output=True, text=True)
        
        if result.returncode == 0:
            print("Installer compiled successfully!")
            print(f"Installer created: installer/TorqueByte-Setup.exe")
            return True
        else:
            print("Error compiling installer:")
            print(result.stdout)
            print(result.stderr)
            return False
            
    except Exception as e:
        print(f"Error running NSIS compiler: {e}")
        return False

def create_installer():
    """Main function to create the installer"""
    print("="*60)
    print("TorqueByte Installer Build Process")
    print("="*60)
    
    # Step 1: Build the application
    if not prepare_installer_build():
        return False
    
    # Step 2: Copy installer files
    copy_installer_files()
    
    # Step 3: Update version in NSIS script
    update_nsis_version()
    
    # Step 4: Compile installer
    success = compile_installer()
    
    if success:
        print("\n" + "="*60)
        print("INSTALLER BUILD COMPLETED SUCCESSFULLY!")
        print("="*60)
        print("The installer has been created at: installer/TorqueByte-Setup.exe")
        print("\nNext steps:")
        print("1. Test the installer on a clean Windows system")
        print("2. Consider code signing for production release")
        print("3. Upload to your distribution server")
        print("="*60)
    else:
        print("\n" + "="*60)
        print("INSTALLER BUILD FAILED")
        print("="*60)
        print("Please check the error messages above and try again.")
    
    return success

if __name__ == "__main__":
    success = create_installer()
    sys.exit(0 if success else 1) 