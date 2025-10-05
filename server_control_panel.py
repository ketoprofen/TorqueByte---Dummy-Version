from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
    QTextEdit, QLabel, QSpinBox, QGroupBox, QComboBox, QLineEdit
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, pyqtSlot
import socket
import threading
import time
import requests
from web_server import start_web_server, stop_web_server

class ServerLogThread(QThread):
    """Thread to capture and display server logs"""
    log_update = pyqtSignal(str)
    connection_update = pyqtSignal(list)
    
    def __init__(self):
        super().__init__()
        self.running = False
        self.connections = []
        self.server_running = False
        self.port = 5000
        self.host = '0.0.0.0'
        self.last_check_time = 0
    
    def run(self):
        self.running = True
        while self.running:
            # Check server status every 2 seconds
            time.sleep(2)
            
            if hasattr(self, 'server_running') and self.server_running:
                self.log_update.emit(f"Server running on {self.host}:{self.port}")
                
                # Check for active connections
                current_time = time.time()
                if current_time - self.last_check_time >= 5:  # Check every 5 seconds
                    self.last_check_time = current_time
                    try:
                        # Use netstat to check for connections to our port
                        import subprocess
                        import platform
                        
                        # Different command based on OS
                        if platform.system() == "Windows":
                            cmd = f"netstat -an | findstr :{self.port}"
                        else:
                            # For Linux/Mac
                            cmd = f"netstat -an | grep :{self.port}"
                        
                        result = subprocess.run(
                            cmd, 
                            shell=True, 
                            capture_output=True, 
                            text=True
                        )
                        
                        if result.returncode == 0:
                            connections = []
                            for line in result.stdout.splitlines():
                                # Check if this is a connection to our port
                                if f":{self.port}" in line:
                                    # Different parsing based on connection state
                                    if "ESTABLISHED" in line or "LISTEN" in line:
                                        parts = line.split()
                                        # Format varies by OS, try to extract the remote address
                                        remote_addr = None
                                        
                                        # Windows format: "TCP    127.0.0.1:5000         127.0.0.1:52066        ESTABLISHED"
                                        if len(parts) >= 3 and ":" in parts[2]:
                                            remote_addr = parts[2]
                                        # Linux format might be different
                                        elif len(parts) >= 5 and ":" in parts[4]:
                                            remote_addr = parts[4]
                                        
                                        if remote_addr and ":" in remote_addr:
                                            try:
                                                ip, port = remote_addr.split(":")
                                                # Don't include connections from localhost to itself
                                                if not (ip == "127.0.0.1" and self.host == "127.0.0.1"):
                                                    connections.append({
                                                        'ip': ip,
                                                        'port': port,
                                                        'time': time.strftime("%H:%M:%S"),
                                                        'state': 'ESTABLISHED' if 'ESTABLISHED' in line else 'CONNECTED'
                                                    })
                                            except:
                                                pass
                            
                            # Try an alternative approach - check if we can connect to the server
                            try:
                                # Make a request to the server to check if it's running
                                check_host = "localhost" if self.host == "0.0.0.0" else self.host
                                response = requests.get(f"http://{check_host}:{self.port}/stato_lavorazioni", timeout=1)
                                if response.status_code == 200:
                                    self.log_update.emit(f"Server is responding to requests")
                            except:
                                # Ignore connection errors
                                pass
                            
                            # Update connections
                            if connections:
                                self.connections = connections
                                self.connection_update.emit(connections)
                                self.log_update.emit(f"Found {len(connections)} active connections")
                            elif not self.connections:
                                # If no connections found but server is running, show a message
                                self.log_update.emit("No active connections detected")
                                # Add a placeholder to show the server is running but no connections
                                self.connections = [{
                                    'ip': 'No active connections',
                                    'port': '',
                                    'time': time.strftime("%H:%M:%S"),
                                    'state': 'WAITING'
                                }]
                                self.connection_update.emit(self.connections)
                    except Exception as e:
                        self.log_update.emit(f"Error checking connections: {str(e)}")
                        # Print the full error for debugging
                        import traceback
                        print(f"Connection check error: {traceback.format_exc()}")
            
    def stop(self):
        self.running = False
        self.wait()

class ServerControlPanel(QWidget):
    """Panel to control the web server"""
    
    def __init__(self, db_connection):
        super().__init__()
        self.db_connection = db_connection
        self.server_running = False
        self.server_thread = None
        self.log_thread = None
        self.port = 5000
        self.host = '0.0.0.0'
        
        self.init_ui()
        
    def init_ui(self):
        # Main layout
        main_layout = QVBoxLayout()
        
        # Server control group
        control_group = QGroupBox("Server Control")
        control_layout = QVBoxLayout()
        
        # Connection settings layout
        connection_layout = QHBoxLayout()
        
        # Host selection
        host_layout = QHBoxLayout()
        host_label = QLabel("Host:")
        self.host_combo = QComboBox()
        
        # Get available network interfaces
        self.available_hosts = self.get_available_hosts()
        for host, ip in self.available_hosts:
            self.host_combo.addItem(f"{host} ({ip})", ip)
        
        # Add manual IP option
        self.host_combo.addItem("Custom IP", "custom")
        self.host_combo.currentIndexChanged.connect(self.host_selection_changed)
        
        # Custom IP input field
        self.custom_ip = QLineEdit()
        self.custom_ip.setPlaceholderText("Enter custom IP")
        self.custom_ip.setText("127.0.0.1")
        self.custom_ip.setVisible(False)
        
        host_layout.addWidget(host_label)
        host_layout.addWidget(self.host_combo, 1)
        host_layout.addWidget(self.custom_ip, 1)
        
        # Port selection
        port_layout = QHBoxLayout()
        port_label = QLabel("Port:")
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1024, 65535)
        self.port_spin.setValue(5000)
        self.port_spin.valueChanged.connect(self.update_port)
        port_layout.addWidget(port_label)
        port_layout.addWidget(self.port_spin, 1)
        
        # Add host and port layouts to connection layout
        connection_layout.addLayout(host_layout, 2)
        connection_layout.addLayout(port_layout, 1)
        
        # Button layout
        button_layout = QHBoxLayout()
        
        # Start button
        self.start_button = QPushButton("Start Server")
        self.start_button.clicked.connect(self.start_server)
        
        # Stop button
        self.stop_button = QPushButton("Stop Server")
        self.stop_button.clicked.connect(self.stop_server)
        self.stop_button.setEnabled(False)
        
        button_layout.addWidget(self.start_button)
        button_layout.addWidget(self.stop_button)
        
        # Add layouts to control group
        control_layout.addLayout(connection_layout)
        control_layout.addLayout(button_layout)
        control_group.setLayout(control_layout)
        
        # Server log
        log_group = QGroupBox("Server Log")
        log_layout = QVBoxLayout()
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        
        # Connections group
        connections_group = QGroupBox("Active Connections")
        connections_layout = QVBoxLayout()
        self.connections_text = QTextEdit()
        self.connections_text.setReadOnly(True)
        connections_layout.addWidget(self.connections_text)
        connections_group.setLayout(connections_layout)
        
        # Add all groups to main layout
        main_layout.addWidget(control_group)
        main_layout.addWidget(log_group, 2)
        main_layout.addWidget(connections_group, 1)
        
        self.setLayout(main_layout)
        
        # Initialize log thread
        self.log_thread = ServerLogThread()
        self.log_thread.log_update.connect(self.update_log)
        self.log_thread.connection_update.connect(self.update_connections)
        self.log_thread.start()
        
        # Add initial log message
        self.log("Server control initialized. Click 'Start Server' to begin.")
    
    def get_available_hosts(self):
        """Get available network interfaces and their IP addresses"""
        hosts = []
        try:
            # Add default options
            hosts.append(("All Interfaces", "0.0.0.0"))
            hosts.append(("Localhost", "127.0.0.1"))
            
            # Get all network interfaces
            hostname = socket.gethostname()
            hosts.append((f"This Computer ({hostname})", socket.gethostbyname(hostname)))
            
            # Try to get all available IPs
            for ip in socket.getaddrinfo(socket.gethostname(), None):
                if ip[0] == socket.AF_INET:  # Only IPv4
                    ip_addr = ip[4][0]
                    if ip_addr not in [h[1] for h in hosts]:
                        hosts.append((f"Interface {len(hosts)}", ip_addr))
        except Exception as e:
            print(f"Error getting network interfaces: {e}")
        
        return hosts
    
    def host_selection_changed(self, index):
        """Handle host selection change"""
        selected_data = self.host_combo.itemData(index)
        if selected_data == "custom":
            self.custom_ip.setVisible(True)
            self.host = self.custom_ip.text()
        else:
            self.custom_ip.setVisible(False)
            self.host = selected_data
    
    def update_port(self, port):
        """Update the server port"""
        self.port = port
    
    def start_server(self):
        """Start the web server"""
        if self.server_running:
            self.log("Server is already running")
            return
        
        # Get the selected host
        if self.host_combo.currentData() == "custom":
            self.host = self.custom_ip.text()
        else:
            self.host = self.host_combo.currentData()
        
        try:
            # Check if port is available on the selected host
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            
            # For 0.0.0.0, check if the port is available on localhost
            check_host = "127.0.0.1" if self.host == "0.0.0.0" else self.host
            
            result = sock.connect_ex((check_host, self.port))
            sock.close()
            
            if result == 0:
                self.log(f"Error: Port {self.port} is already in use on {check_host}")
                return
            
            # Start the web server
            success = start_web_server(self.db_connection, host=self.host, port=self.port)
            
            if success:
                self.server_running = True
                
                # Display different URLs based on the host
                if self.host == "0.0.0.0":
                    # Get the machine's hostname and IP for display purposes
                    hostname = socket.gethostname()
                    local_ip = socket.gethostbyname(hostname)
                    self.log(f"Server started on all interfaces (port {self.port})")
                    self.log(f"Access locally at: http://localhost:{self.port}")
                    self.log(f"Access on network at: http://{local_ip}:{self.port}")
                elif self.host == "127.0.0.1":
                    self.log(f"Server started on http://localhost:{self.port}")
                    self.log("Note: Server is only accessible from this computer")
                else:
                    self.log(f"Server started on http://{self.host}:{self.port}")
                
                self.log(f"Web interface available at http://{self.host if self.host != '0.0.0.0' else 'IP_ADDRESS'}:{self.port}/stato_lavorazioni")
                
                # Update UI
                self.start_button.setEnabled(False)
                self.stop_button.setEnabled(True)
                self.port_spin.setEnabled(False)
                self.host_combo.setEnabled(False)
                self.custom_ip.setEnabled(False)
                
                # Update log thread
                self.log_thread.server_running = True
                self.log_thread.port = self.port
                self.log_thread.host = self.host
            else:
                self.log("Failed to start server")
        except Exception as e:
            self.log(f"Error starting server: {str(e)}")
    
    def stop_server(self):
        """Stop the web server"""
        if not self.server_running:
            self.log("Server is not running")
            return
        
        try:
            # Stop the web server
            success = stop_web_server()
            
            if success:
                self.server_running = False
                self.log("Server stopped")
                
                # Update UI
                self.start_button.setEnabled(True)
                self.stop_button.setEnabled(False)
                self.port_spin.setEnabled(True)
                self.host_combo.setEnabled(True)
                self.custom_ip.setEnabled(True)
                
                # Update log thread
                self.log_thread.server_running = False
            else:
                self.log("Failed to stop server")
        except Exception as e:
            self.log(f"Error stopping server: {str(e)}")
    
    @pyqtSlot(str)
    def update_log(self, message):
        """Update the log text edit with a new message"""
        self.log(message)
    
    @pyqtSlot(list)
    def update_connections(self, connections):
        """Update the connections text edit with new connections"""
        self.connections_text.clear()
        
        if not connections:
            self.connections_text.append("No active connections")
            return
            
        for conn in connections:
            if 'state' in conn and conn['state'] == 'WAITING':
                self.connections_text.append(f"{conn['ip']} - {conn['time']}")
            else:
                state = conn.get('state', '')
                state_text = f" ({state})" if state else ""
                self.connections_text.append(f"{conn['ip']}:{conn['port']}{state_text} - {conn['time']}")
    
    def log(self, message):
        """Add a message to the log"""
        timestamp = time.strftime("%H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}") 