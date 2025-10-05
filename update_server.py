#!/usr/bin/env python3
"""
TorqueByte Update Server
A simple HTTP server for hosting application updates and version information.
Run this on your update server to provide auto-update functionality.
"""

import os
import json
import hashlib
import zipfile
import shutil
from datetime import datetime
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import configparser

class UpdateServerHandler(SimpleHTTPRequestHandler):
    """Enhanced HTTP handler for update server functionality"""
    
    def __init__(self, *args, **kwargs):
        # Set server directory to the updates folder
        self.server_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'update_files')
        os.makedirs(self.server_root, exist_ok=True)
        os.chdir(self.server_root)
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Handle GET requests for version info and downloads"""
        if self.path == '/version.json' or self.path == '/updates.json':
            self.serve_version_info()
        elif self.path.startswith('/download/'):
            self.serve_download()
        elif self.path == '/':
            self.serve_status_page()
        else:
            super().do_GET()
    
    def serve_version_info(self):
        """Serve the latest version information"""
        try:
            version_info = self.get_latest_version_info()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(version_info, indent=2).encode())
        except Exception as e:
            self.send_error(500, f"Error getting version info: {str(e)}")
    
    def serve_download(self):
        """Serve update file downloads"""
        try:
            # Extract filename from path
            filename = self.path.split('/')[-1]
            file_path = os.path.join(self.server_root, 'releases', filename)
            
            if os.path.exists(file_path):
                self.send_response(200)
                self.send_header('Content-Type', 'application/zip')
                self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
                self.send_header('Content-Length', str(os.path.getsize(file_path)))
                self.end_headers()
                
                with open(file_path, 'rb') as f:
                    shutil.copyfileobj(f, self.wfile)
            else:
                self.send_error(404, "Update file not found")
        except Exception as e:
            self.send_error(500, f"Error serving download: {str(e)}")
    
    def serve_status_page(self):
        """Serve a simple status page"""
        try:
            version_info = self.get_latest_version_info()
            html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>TorqueByte Update Server</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 40px; }}
                    .info {{ background: #f0f0f0; padding: 20px; border-radius: 5px; }}
                    .version {{ font-size: 24px; color: #333; }}
                    .date {{ color: #666; }}
                </style>
            </head>
            <body>
                <h1>TorqueByte Update Server</h1>
                <div class="info">
                    <div class="version">Latest Version: {version_info.get('version', 'Unknown')}</div>
                    <div class="date">Build Date: {version_info.get('build_date', 'Unknown')}</div>
                    <div class="date">Server Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
                </div>
                <h2>Endpoints:</h2>
                <ul>
                    <li><a href="/version.json">Version Information (JSON)</a></li>
                    <li><a href="/releases/">Available Releases</a></li>
                </ul>
            </body>
            </html>
            """
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(html.encode())
        except Exception as e:
            self.send_error(500, f"Error serving status page: {str(e)}")
    
    def get_latest_version_info(self):
        """Get the latest version information from the server"""
        releases_dir = os.path.join(self.server_root, 'releases')
        version_file = os.path.join(self.server_root, 'version.json')
        
        # Create default version info if it doesn't exist
        if not os.path.exists(version_file):
            default_version = {
                "version": "1.2.1",
                "build_date": datetime.now().strftime('%Y-%m-%d'),
                "build_platform": "win32",
                "download_url": "http://localhost:8000/download/TorqueByte-1.2.1.zip",
                "release_notes": "Initial release with auto-update support",
                "size_mb": 25.0,
                "checksum": ""
            }
            with open(version_file, 'w') as f:
                json.dump(default_version, f, indent=2)
        
        with open(version_file, 'r') as f:
            return json.load(f)

def create_update_package(source_dir, version, output_dir=None):
    """Create an update package from the built application"""
    if output_dir is None:
        output_dir = os.path.join(os.path.dirname(__file__), 'update_files', 'releases')
    
    os.makedirs(output_dir, exist_ok=True)
    
    # Create the zip file
    zip_filename = f"TorqueByte-{version}.zip"
    zip_path = os.path.join(output_dir, zip_filename)
    
    print(f"Creating update package: {zip_path}")
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(source_dir):
            # Skip backup directories and temporary files
            dirs[:] = [d for d in dirs if d not in ['__pycache__', '.git', 'database_backups', 'logs']]
            
            for file in files:
                # Skip certain file types
                if file.endswith(('.pyc', '.log', '.tmp')):
                    continue
                
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, source_dir)
                zipf.write(file_path, arcname)
                print(f"  Added: {arcname}")
    
    # Calculate file size and checksum
    file_size = os.path.getsize(zip_path) / (1024 * 1024)  # Size in MB
    
    with open(zip_path, 'rb') as f:
        checksum = hashlib.sha256(f.read()).hexdigest()
    
    print(f"Package created successfully!")
    print(f"Size: {file_size:.1f} MB")
    print(f"Checksum: {checksum}")
    
    return {
        'filename': zip_filename,
        'path': zip_path,
        'size_mb': round(file_size, 1),
        'checksum': checksum
    }

def update_version_info(version, package_info, server_url="http://localhost:8000"):
    """Update the version.json file with new release information"""
    server_root = os.path.join(os.path.dirname(__file__), 'update_files')
    version_file = os.path.join(server_root, 'version.json')
    
    version_info = {
        "version": version,
        "build_date": datetime.now().strftime('%Y-%m-%d'),
        "build_platform": "win32",
        "download_url": f"{server_url}/download/{package_info['filename']}",
        "release_notes": f"Version {version} - Enhanced auto-update functionality",
        "size_mb": package_info['size_mb'],
        "checksum": package_info['checksum'],
        "critical_update": False,
        "minimum_version": "1.0.0"
    }
    
    os.makedirs(server_root, exist_ok=True)
    with open(version_file, 'w') as f:
        json.dump(version_info, f, indent=2)
    
    print(f"Version info updated: {version_file}")
    return version_info

def start_server(port=8000, host='localhost'):
    """Start the update server"""
    print(f"Starting TorqueByte Update Server on {host}:{port}")
    print(f"Server root: {os.path.join(os.path.dirname(__file__), 'update_files')}")
    print(f"Access at: http://{host}:{port}")
    print("Press Ctrl+C to stop the server")
    
    server_address = (host, port)
    httpd = HTTPServer(server_address, UpdateServerHandler)
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped by user")
        httpd.server_close()

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='TorqueByte Update Server')
    parser.add_argument('--port', type=int, default=8000, help='Server port (default: 8000)')
    parser.add_argument('--host', default='localhost', help='Server host (default: localhost)')
    parser.add_argument('--create-package', help='Create update package from directory')
    parser.add_argument('--version', help='Version for the package')
    
    args = parser.parse_args()
    
    if args.create_package:
        if not args.version:
            print("Error: --version is required when creating a package")
            exit(1)
        
        package_info = create_update_package(args.create_package, args.version)
        version_info = update_version_info(args.version, package_info)
        print("\nUpdate package created successfully!")
        print("You can now start the server to serve updates.")
    else:
        start_server(args.port, args.host) 