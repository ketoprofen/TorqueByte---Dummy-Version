#!/usr/bin/env python3
"""
Antivirus False Positive Mitigation Tool for TorqueByte
========================================================

This script provides tools and information to help deal with antivirus
false positives when running the compiled TorqueByte executable.
"""

import os
import sys
import subprocess
import hashlib
import json
from datetime import datetime

class AntivirusMitigation:
    def __init__(self):
        self.exe_name = "TorqueByte.exe"
        self.exe_path = os.path.join("dist", self.exe_name)
        
    def check_exe_exists(self):
        """Check if the executable exists"""
        return os.path.exists(self.exe_path)
    
    def calculate_file_hash(self):
        """Calculate SHA256 hash of the executable"""
        if not self.check_exe_exists():
            return None
            
        sha256_hash = hashlib.sha256()
        try:
            with open(self.exe_path, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except Exception as e:
            print(f"Error calculating hash: {e}")
            return None
    
    def create_windows_defender_exclusion(self):
        """Create Windows Defender exclusion for the executable"""
        try:
            # Add process exclusion
            cmd1 = ["powershell", "-Command", f"Add-MpPreference -ExclusionProcess '{self.exe_name}'"]
            result1 = subprocess.run(cmd1, capture_output=True, text=True)
            
            # Add path exclusion
            current_dir = os.path.abspath(".")
            cmd2 = ["powershell", "-Command", f"Add-MpPreference -ExclusionPath '{current_dir}'"]
            result2 = subprocess.run(cmd2, capture_output=True, text=True)
            
            if result1.returncode == 0 and result2.returncode == 0:
                print("✓ Successfully added Windows Defender exclusions")
                return True
            else:
                print("✗ Failed to add exclusions. You may need to run as Administrator.")
                if result1.stderr:
                    print(f"Process exclusion error: {result1.stderr}")
                if result2.stderr:
                    print(f"Path exclusion error: {result2.stderr}")
                return False
        except Exception as e:
            print(f"Error creating exclusions: {e}")
            return False
    
    def submit_to_virustotal(self):
        """Provide instructions for VirusTotal submission"""
        file_hash = self.calculate_file_hash()
        if file_hash:
            vt_url = f"https://www.virustotal.com/gui/file/{file_hash}"
            print(f"\nVirusTotal Analysis:")
            print(f"File Hash: {file_hash}")
            print(f"Check analysis at: {vt_url}")
            print("\nIf not analyzed yet, you can upload the file to VirusTotal")
            print("to get a multi-engine analysis and help whitelist the file.")
    
    def create_false_positive_report(self):
        """Create a false positive report for antivirus vendors"""
        file_hash = self.calculate_file_hash()
        file_size = os.path.getsize(self.exe_path) if self.check_exe_exists() else 0
        
        report = {
            "application_name": "TorqueByte",
            "version": "1.1.7",
            "file_name": self.exe_name,
            "file_hash_sha256": file_hash,
            "file_size_bytes": file_size,
            "build_tool": "PyInstaller 6.12.0",
            "python_version": "3.13",
            "report_date": datetime.now().isoformat(),
            "false_positive_reason": "PyInstaller bundled executable",
            "legitimate_software": True,
            "developer": "TorqueByte Development Team",
            "description": "Business database management application",
            "common_false_positive": True,
            "mitigation_applied": [
                "Disabled UPX compression",
                "Added Windows manifest",
                "Excluded common trigger modules",
                "Applied antivirus-friendly build settings"
            ]
        }
        
        report_file = "false_positive_report.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n✓ Created false positive report: {report_file}")
        print("You can submit this report to antivirus vendors for whitelisting.")
        return report_file
    
    def show_vendor_submission_info(self):
        """Show information about submitting to antivirus vendors"""
        vendors = {
            "Windows Defender": "https://www.microsoft.com/en-us/wdsi/filesubmission",
            "Norton": "https://submit.norton.com/",
            "McAfee": "https://www.mcafee.com/enterprise/en-us/threat-center/report-false-positive.html",
            "Kaspersky": "https://support.kaspersky.com/virlab",
            "Avast": "https://www.avast.com/false-positive-file-form.php",
            "AVG": "https://www.avg.com/false-positive-file-form",
            "Bitdefender": "https://www.bitdefender.com/consumer/support/answer/29358/",
            "ESET": "https://support.eset.com/en/exclude-files-or-websites-from-scanning",
        }
        
        print("\nAntivirus Vendor False Positive Submission URLs:")
        print("="*50)
        for vendor, url in vendors.items():
            print(f"{vendor:15}: {url}")
        
        print("\nWhen submitting:")
        print("- Include the false_positive_report.json file")
        print("- Mention it's a PyInstaller-generated executable")
        print("- Provide the file hash for verification")
        print("- Explain it's legitimate business software")
    
    def run_interactive_menu(self):
        """Run an interactive menu for antivirus mitigation"""
        while True:
            print("\n" + "="*60)
            print("TorqueByte Antivirus Mitigation Tool")
            print("="*60)
            print("1. Check executable and calculate hash")
            print("2. Add Windows Defender exclusions")
            print("3. Create false positive report")
            print("4. Show VirusTotal information")
            print("5. Show vendor submission information")
            print("6. Exit")
            print("-"*60)
            
            choice = input("Select an option (1-6): ").strip()
            
            if choice == "1":
                if self.check_exe_exists():
                    file_hash = self.calculate_file_hash()
                    file_size = os.path.getsize(self.exe_path)
                    print(f"\n✓ Executable found: {self.exe_path}")
                    print(f"File size: {file_size:,} bytes")
                    print(f"SHA256: {file_hash}")
                else:
                    print(f"\n✗ Executable not found: {self.exe_path}")
                    print("Make sure you've built the application first.")
            
            elif choice == "2":
                if not self.check_exe_exists():
                    print(f"\n✗ Executable not found: {self.exe_path}")
                    continue
                    
                print("\nAdding Windows Defender exclusions...")
                print("Note: You may need to run this script as Administrator")
                self.create_windows_defender_exclusion()
            
            elif choice == "3":
                if not self.check_exe_exists():
                    print(f"\n✗ Executable not found: {self.exe_path}")
                    continue
                self.create_false_positive_report()
            
            elif choice == "4":
                if not self.check_exe_exists():
                    print(f"\n✗ Executable not found: {self.exe_path}")
                    continue
                self.submit_to_virustotal()
            
            elif choice == "5":
                self.show_vendor_submission_info()
            
            elif choice == "6":
                print("\nExiting antivirus mitigation tool.")
                break
            
            else:
                print("\nInvalid choice. Please select 1-6.")

def main():
    """Main function"""
    mitigation = AntivirusMitigation()
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        if command == "hash":
            file_hash = mitigation.calculate_file_hash()
            if file_hash:
                print(file_hash)
            else:
                print("Error: Could not calculate hash")
                sys.exit(1)
        elif command == "exclude":
            success = mitigation.create_windows_defender_exclusion()
            sys.exit(0 if success else 1)
        elif command == "report":
            mitigation.create_false_positive_report()
        else:
            print(f"Unknown command: {command}")
            print("Available commands: hash, exclude, report")
            sys.exit(1)
    else:
        mitigation.run_interactive_menu()

if __name__ == "__main__":
    main() 