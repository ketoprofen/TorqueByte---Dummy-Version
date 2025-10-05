from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import psycopg2
import os
from datetime import datetime, timedelta
from functools import wraps
import threading
import json
import time
import random
import sys
import logging
import tempfile
import bcrypt  # Add bcrypt import

# Global variables
db_connection = None
server_thread = None

# Add detailed logging for debugging - with PyInstaller compatibility
def setup_logging():
    """Setup logging that works in both development and compiled environments"""
    try:
        # Create a logger
        logger = logging.getLogger(__name__)
        logger.setLevel(logging.INFO)  # Reduced from DEBUG to avoid spam
        
        # Clear any existing handlers
        logger.handlers.clear()
        
        # In compiled mode, use file logging to avoid stdout issues
        if getattr(sys, 'frozen', False):
            # Create a log file in temp directory
            log_dir = tempfile.gettempdir()
            log_file = os.path.join(log_dir, 'databaseb2b_web.log')
            
            # Create file handler
            file_handler = logging.FileHandler(log_file, mode='w', encoding='utf-8')
            file_handler.setLevel(logging.INFO)
            
            # Create formatter
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            file_handler.setFormatter(formatter)
            
            # Add handler to logger
            logger.addHandler(file_handler)
            
            print(f"Web server logging to: {log_file}")
        else:
            # In development, use console logging
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)
        
        return logger
    except Exception as e:
        print(f"Failed to setup logging: {e}")
        # Return a dummy logger that doesn't crash
        return logging.getLogger(__name__)

logger = setup_logging()

def safe_log_info(message):
    """Safely log info message without crashing"""
    try:
        logger.info(message)
    except:
        pass

def safe_log_error(message):
    """Safely log error message without crashing"""
    try:
        logger.error(message)
        print(f"ERROR: {message}")  # Also print to console as backup
    except:
        print(f"ERROR: {message}")  # Fallback to print

def safe_log_debug(message):
    """Safely log debug message without crashing"""
    try:
        logger.debug(message)
    except:
        pass

def get_resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        if getattr(sys, 'frozen', False):
            base_path = sys._MEIPASS
            safe_log_info(f"PyInstaller mode - base path: {base_path}")
        else:
            base_path = os.path.abspath(".")
            safe_log_info(f"Development mode - base path: {base_path}")
        
        full_path = os.path.join(base_path, relative_path)
        
        # Debug logging
        safe_log_info(f"Resource path request: {relative_path} -> {full_path}")
        safe_log_info(f"Path exists: {os.path.exists(full_path)}")
        
        return full_path
    except Exception as e:
        safe_log_error(f"Error getting resource path for {relative_path}: {e}")
        print(f"Error getting resource path for {relative_path}: {e}")
        return relative_path

# Create Flask app with proper template handling for PyInstaller
if getattr(sys, 'frozen', False):
    # Running in a bundle (compiled with PyInstaller)
    template_dir = os.path.join(sys._MEIPASS, 'templates')
    static_dir = os.path.join(sys._MEIPASS, 'static')
    safe_log_info(f"PyInstaller mode - Template dir: {template_dir}")
    safe_log_info(f"PyInstaller mode - Static dir: {static_dir}")
    safe_log_info(f"Template dir exists: {os.path.exists(template_dir)}")
    safe_log_info(f"Static dir exists: {os.path.exists(static_dir)}")
    
    # List contents for debugging
    if os.path.exists(template_dir):
        try:
            template_files = os.listdir(template_dir)
            safe_log_info(f"Template files found: {template_files}")
            print(f"Template files found: {template_files}")
        except Exception as e:
            safe_log_error(f"Error listing template directory: {e}")
            print(f"Error listing template directory: {e}")
    
    if os.path.exists(static_dir):
        try:
            static_files = os.listdir(static_dir)
            safe_log_info(f"Static files found: {static_files}")
            print(f"Static files found: {static_files}")
        except Exception as e:
            safe_log_error(f"Error listing static directory: {e}")
            print(f"Error listing static directory: {e}")
else:
    # Running in normal Python environment
    template_dir = 'templates'
    static_dir = 'static'
    safe_log_info(f"Development mode - Template dir: {template_dir}")
    safe_log_info(f"Development mode - Static dir: {static_dir}")
    print(f"Development mode - Template dir: {template_dir}")
    print(f"Development mode - Static dir: {static_dir}")

app = Flask(__name__, template_folder=template_dir, static_folder=static_dir)
app.secret_key = 'your-secret-key-here'  # Change this in production

# Active sessions tracking
active_sessions = {}
session_lock = threading.Lock()

def set_db_connection(conn):
    """Set the database connection to be used by the web server"""
    global db_connection
    db_connection = conn
    print("Database connection set for web server")
    return True

def get_db_connection():
    """Get the database connection"""
    global db_connection
    if db_connection:
        return db_connection
    return None

# Authentication decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

# Session tracking functions
def update_session_activity():
    """Update the current user's session activity timestamp"""
    if 'user_id' in session:
        with session_lock:
            user_id = session['user_id']
            username = session.get('username', 'Unknown')
            role = session.get('role', 'Unknown')
            ip_address = request.remote_addr
            active_sessions[user_id] = {
                'username': username,
                'role': role,
                'ip_address': ip_address,
                'last_activity': datetime.now(),
                'session_id': request.cookies.get('session', 'Unknown')
            }

def cleanup_expired_sessions():
    """Remove sessions that have been inactive for more than 30 minutes"""
    with session_lock:
        current_time = datetime.now()
        expired_ids = []
        for user_id, data in active_sessions.items():
            if (current_time - data['last_activity']).total_seconds() > 1800:  # 30 minutes
                expired_ids.append(user_id)
        
        for user_id in expired_ids:
            del active_sessions[user_id]

# Request hook to track user activity
@app.before_request
def before_request():
    update_session_activity()
    # Run cleanup every 5 minutes (not on every request, to avoid performance issues)
    if random.random() < 0.01:  # ~1% chance to run on each request
        cleanup_expired_sessions()

@app.route('/')
def index():
    """Main page - redirects to login if not authenticated, otherwise to choice page"""
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('choice'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        if conn:
            try:
                cursor = conn.cursor()
                # Check if user exists in the main users table and verify password with bcrypt
                cursor.execute("SELECT id, username, role, password_hash FROM users WHERE username = %s", (username,))
                user = cursor.fetchone()
                cursor.close()
                
                if user:
                    user_id, username, role, password_hash = user
                    # Verify password using bcrypt
                    if bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8')):
                        session['user_id'] = user_id
                        session['username'] = username
                        session['role'] = role
                        update_session_activity()  # Update session activity on login
                        return redirect(url_for('choice'))
                    else:
                        error = 'Invalid password. Please try again.'
                else:
                    error = 'User does not exist. Please try again.'
            except Exception as e:
                error = f"Database error: {e}"
        else:
            error = "Could not connect to database"
    
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    """Logout user"""
    if 'user_id' in session:
        with session_lock:
            if session['user_id'] in active_sessions:
                del active_sessions[session['user_id']]
    
    session.pop('user_id', None)
    session.pop('username', None)
    session.pop('role', None)
    return redirect(url_for('login'))

@app.route('/choice')
@login_required
def choice():
    """Choice page between stato lavorazioni and stato lavorazioni 2"""
    username = session.get('username', 'User')
    return render_template('choice.html', username=username)

@app.route('/api/active_connections')
def get_active_connections():
    """API endpoint to get all active user connections"""
    with session_lock:
        # Convert datetime objects to strings for JSON serialization
        connections = []
        for user_id, data in active_sessions.items():
            connection_data = data.copy()
            connection_data['last_activity'] = connection_data['last_activity'].strftime('%Y-%m-%d %H:%M:%S')
            connection_data['user_id'] = user_id
            connections.append(connection_data)
        
        return jsonify({
            'active_connections': connections,
            'count': len(connections),
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })

@app.route('/static/templates/stato_lavorazioni_template.html')
def stato_lavorazioni_template():
    """The stato lavorazioni template to make it easier to update"""
    js_content = """
    <div class="grid-container">
        <div class="column-header" v-for="status in statusColumns">{{ status }}</div>
        
        <template v-for="status in statusColumns">
            <div class="status-column">
                <div v-for="vehicle in statusVehicles[status]" 
                     class="vehicle-item"
                     :style="{ backgroundColor: vehicle.color }">
                    <div class="vehicle-targa">{{ vehicle.display_targa }}</div>
                </div>
            </div>
        </template>
        
        <div class="column-footer" v-for="status in statusColumns">
            {{ statusCounts[status] || 0 }}
        </div>
    </div>
    
    <div class="total-footer">
        <div class="total-label">Total: {{ totalCount }}</div>
        <div class="legend">
            <div class="legend-item"><span class="color-box lightblue"></span> 0-5 giorni</div>
            <div class="legend-item"><span class="color-box yellow"></span> 6-10 giorni</div>
            <div class="legend-item"><span class="color-box orange"></span> 11-15 giorni</div>
            <div class="legend-item"><span class="color-box red"></span> >15 giorni</div>
            <div class="legend-item"><span class="color-box green"></span> Pronta/Consegnata</div>
        </div>
    </div>
    """
    return js_content, 200, {'Content-Type': 'text/html'}

@app.route('/stato_lavorazioni')
@login_required
def stato_lavorazioni():
    """Main stato lavorazioni page - login required"""
    try:
        username = session.get('username', 'User')
        safe_log_info(f"Accessing stato_lavorazioni page, username: {username}")
        safe_log_info(f"Template folder configured as: {app.template_folder}")
        
        # Check if template exists
        template_path = os.path.join(app.template_folder, 'stato_lavorazioni.html')
        safe_log_info(f"Looking for template at: {template_path}")
        safe_log_info(f"Template exists: {os.path.exists(template_path)}")
        
        return render_template('stato_lavorazioni.html', username=username)
    except Exception as e:
        safe_log_error(f"Error in stato_lavorazioni route: {e}")
        print(f"Error in stato_lavorazioni route: {e}")
        import traceback
        traceback.print_exc()
        return f"Internal Server Error: {str(e)}", 500

@app.route('/stato_lavorazioni_2')
@login_required
def stato_lavorazioni_2():
    """Stato lavorazioni 2 page with flotta-based coloring - login required"""
    try:
        username = session.get('username', 'User')
        safe_log_info(f"Accessing stato_lavorazioni_2 page, username: {username}")
        
        return render_template('stato_lavorazioni_2.html', username=username)
    except Exception as e:
        safe_log_error(f"Error in stato_lavorazioni_2 route: {e}")
        print(f"Error in stato_lavorazioni_2 route: {e}")
        import traceback
        traceback.print_exc()
        return f"Internal Server Error: {str(e)}", 500

@app.route('/static/js/stato_lavorazioni.js')
def stato_lavorazioni_js():
    """Serve the JavaScript for stato_lavorazioni page"""
    js_content = """
// Vue app for stato lavorazioni grid
const app = {
    // Initialize the application
    init: function() {
        this.setupEventListeners();
        this.fetchData();
        
        // Auto refresh every 60 seconds
        setInterval(function() {
            app.fetchData();
        }, 60000);
    },
    
    // Setup event listeners
    setupEventListeners: function() {
        document.getElementById('reset-filters').addEventListener('click', this.resetFilters);
        document.getElementById('search-input').addEventListener('input', this.handleSearchInput);
    },
    
    // Fetch grid data from API
    fetchData: function() {
        const loading = document.getElementById('loading-spinner');
        const gridContainer = document.getElementById('grid-table-container');
        
        // Show loading spinner
        loading.style.display = 'flex';
        gridContainer.style.display = 'none';
        
        // Get search filter
        const searchInput = document.getElementById('search-input').value.trim();
        let url = '/api/grid_data';
        
        if (searchInput) {
            url += `?search=${encodeURIComponent(searchInput)}`;
        }
        
        fetch(url)
            .then(response => response.json())
            .then(data => {
                this.renderGrid(data);
                loading.style.display = 'none';
                gridContainer.style.display = 'block';
                
                // Update last updated time and total count in header
                const now = new Date();
                document.getElementById('last-updated').innerHTML = 
                    `Ultimo aggiornamento: ${now.toLocaleTimeString()}<br/>Totale veicoli: ${data.total_count}`;
            })
            .catch(error => {
                console.error('Errore nel caricamento dei dati:', error);
                loading.style.display = 'none';
                gridContainer.innerHTML = '<div class="alert alert-danger">Errore nel caricamento dei dati. Riprova più tardi.</div>';
                gridContainer.style.display = 'block';
            });
    },
    
    // Render the grid
    renderGrid: function(data) {
        const { status_columns, status_vehicles, status_counts, total_count } = data;
        const tableContainer = document.getElementById('grid-table-container');
        
        // Create table
        let tableHTML = '<table id="grid-table" class="grid-table"><thead><tr>';
        
        // Add column headers (removed row numbering)
        for (const status of status_columns) {
            tableHTML += `<th>${status}</th>`;
        }
        tableHTML += '</tr></thead><tbody>';
        
        // Determine the maximum number of vehicles in any column
        let maxVehicles = 0;
        for (const status of status_columns) {
            const vehicles = status_vehicles[status] || [];
            maxVehicles = Math.max(maxVehicles, vehicles.length);
        }
        
        // Add vehicle rows
        for (let i = 0; i < maxVehicles; i++) {
            tableHTML += '<tr>';
            
            for (const status of status_columns) {
                const vehicles = status_vehicles[status] || [];
                const vehicle = vehicles[i];
                
                if (vehicle) {
                    // Determine CSS class based on color property (hex colors)
                    let cssClass = '';
                    if (vehicle.color === '#ADD8E6') cssClass = 'days-0-5';
                    else if (vehicle.color === '#FFFF00') cssClass = 'days-6-10';
                    else if (vehicle.color === '#FFA500') cssClass = 'days-11-15';
                    else if (vehicle.color === '#FF0000') cssClass = 'days-16-plus';
                    else if (vehicle.color === '#008000') cssClass = 'status-consegnata';
                    else if (vehicle.color === '#808080') cssClass = 'status-non-autorizzata';
                    
                    tableHTML += `<td>
                        <div class="grid-cell ${cssClass}" 
                             title="Targa: ${vehicle.targa} | Flotta: ${vehicle.flotta || 'N/A'} | Modello: ${vehicle.modello || 'N/A'} | Ditta: ${vehicle.ditta || 'N/A'}">
                            ${vehicle.display_targa}
                        </div>
                    </td>`;
                } else {
                    tableHTML += '<td></td>';
                }
            }
            
            tableHTML += '</tr>';
        }
        
        // Add footer row with counts
        tableHTML += '<tr class="footer-row">';
        for (const status of status_columns) {
            tableHTML += `<td>${status_counts[status] || 0}</td>`;
        }
        tableHTML += '</tr>';
        
        tableHTML += '</tbody></table>';
        
        // Add legend
        tableHTML += `
        <div class="legend-container mt-2">
            <div class="d-flex flex-wrap justify-content-between align-items-center">
                <div>
                    <div class="legend-item"><div class="legend-color days-0-5"></div> 0-5 giorni</div>
                    <div class="legend-item"><div class="legend-color days-6-10"></div> 6-10 giorni</div>
                    <div class="legend-item"><div class="legend-color days-11-15"></div> 11-15 giorni</div>
                    <div class="legend-item"><div class="legend-color days-16-plus"></div> >15 giorni</div>
                    <div class="legend-item"><div class="legend-color status-consegnata"></div> Pronta/Consegnata</div>
                    <div class="legend-item"><div class="legend-color status-non-autorizzata"></div> Non Autorizzata</div>
                </div>
                <div class="connection-count">
                    <span id="last-updated">Ultimo aggiornamento: ${new Date().toLocaleTimeString()}</span>
                </div>
            </div>
        </div>`;
        
        tableContainer.innerHTML = tableHTML;
    },
    
    // Reset all filters
    resetFilters: function() {
        document.getElementById('search-input').value = '';
        app.fetchData();
    },
    
    // Handle search input
    handleSearchInput: function(event) {
        // Debounce implementation
        clearTimeout(app.searchTimeout);
        app.searchTimeout = setTimeout(function() {
            app.fetchData();
        }, 500);
    }
};

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    app.init();
});
    """
    return js_content, 200, {'Content-Type': 'application/javascript'}

@app.route('/templates/stato_lavorazioni.html')
def stato_lavorazioni_html():
    """Serve the stato_lavorazioni.html template directly from the templates folder"""
    try:
        safe_log_info("Accessing direct template route")
        
        # Use the resource path helper
        template_path = get_resource_path(os.path.join('templates', 'stato_lavorazioni.html'))
        safe_log_info(f"Attempting to load template from: {template_path}")
        
        with open(template_path, 'r', encoding='utf-8') as file:
            content = file.read()
        safe_log_info(f"Successfully loaded template: {len(content)} characters")
        return content, 200, {'Content-Type': 'text/html'}
    except Exception as e:
        safe_log_error(f"Error reading template from {template_path}: {e}")
        print(f"Error reading template from {template_path}: {e}")
        
        # Try alternative methods for debugging
        alternative_paths = [
            os.path.join(app.template_folder, 'stato_lavorazioni.html'),
            os.path.join('templates', 'stato_lavorazioni.html'),
            'stato_lavorazioni.html'
        ]
        
        for alt_path in alternative_paths:
            try:
                safe_log_info(f"Trying alternative path: {alt_path}")
                print(f"Trying alternative path: {alt_path}")
                with open(alt_path, 'r', encoding='utf-8') as file:
                    content = file.read()
                safe_log_info(f"Successfully loaded template from: {alt_path}")
                print(f"Successfully loaded template from: {alt_path}")
                return content, 200, {'Content-Type': 'text/html'}
            except Exception as e2:
                safe_log_error(f"Alternative path {alt_path} failed: {e2}")
                print(f"Alternative path {alt_path} failed: {e2}")
                continue
        
        # If all paths fail, list available files for debugging
        try:
            if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
                safe_log_info(f"PyInstaller temp directory contents:")
                print(f"PyInstaller temp directory contents:")
                for root, dirs, files in os.walk(sys._MEIPASS):
                    level = root.replace(sys._MEIPASS, '').count(os.sep)
                    indent = ' ' * 2 * level
                    safe_log_info(f"{indent}{os.path.basename(root)}/")
                    print(f"{indent}{os.path.basename(root)}/")
                    subindent = ' ' * 2 * (level + 1)
                    for file in files:
                        safe_log_info(f"{subindent}{file}")
                        print(f"{subindent}{file}")
        except Exception as debug_error:
            safe_log_error(f"Debug listing failed: {debug_error}")
            print(f"Debug listing failed: {debug_error}")
        
        return f"Error reading template: {e}", 500

@app.route('/api/grid_data')
def get_grid_data():
    """API endpoint to get vehicle data organized by status columns for grid layout"""
    try:
        safe_log_info("Accessing grid_data API endpoint")
        
        conn = get_db_connection()
        if not conn:
            safe_log_error("Database connection failed in grid_data")
            return jsonify({"error": "Database connection failed"}), 500
        
        safe_log_info("Database connection successful")
        
        # Get search filter
        search_filter = request.args.get('search', '').strip()
        safe_log_info(f"Search filter: '{search_filter}'")
        
        # Get today's date
        today_str = datetime.now().strftime('%d/%m/%Y')
        today_date = datetime.now().date()
        safe_log_info(f"Today's date: {today_str}")
        
        # Define the exact same headers as in the PyQt app
        always_show_headers = [
            "01 In Stock Luxardo",
            "02 Attesa Perizia", 
            "03 Attesa Autoriz.",
            "04 Iniziare Carr."
        ]
        
        conditional_headers = [
            "11 Attesa Ricambi",
            "12 Collaudo Carr.",
            "13 Iniziare Mecc.",
            "14 In Meccanica",
            "15 Collaudo Mecc.",
            "16 Rettifica cerchi",
            "17 Altri lavori",
            "18 In Casa Madre",
            "19 Lavaggio",
            "20 Controllo Finale",
            "21 Photoshooting"
        ]
        
        today_only_states = [
            "22 Pronta Oggi",
            "23 Pronta da riconsegnare", 
            "24 Riconsegnata lavorata",
            "25 Riconsegnata da Stock",
            "26 Non Autorizzata",
            "27 Gestione Altri Reparti"
        ]
        
        # In Carr headers with company names - using original company names
        in_carr_headers = [
            "05 In Carr. B2B",
            "06 In Carr. HPSV",
            "07 In Carr. PIBO",
            "08 In Carr. ENTERPRISE",
            "09 In Carr. REDCAR",
            "10 In Carr. B2C"
        ]
        
        # Create all headers list
        all_headers = always_show_headers + in_carr_headers + conditional_headers + today_only_states
        
        # Create a dictionary to store records for each column
        records_by_column = {header: [] for header in all_headers}
        
        # Initialize variables
        regular_rows = []
        pronta_oggi_rows = []
        pronta_da_riconsegnare_rows = []
        riconsegnata_da_stock_rows = []
        non_autorizzata_rows = []
        gestione_altri_reparti_rows = []
        
        # Fetch all vehicle records using the same logic as PyQt app
        with conn:
            cursor = conn.cursor()
            
            try:
                # Get all regular (non-today-only) records - same logic as PyQt app
                if search_filter:
                    cursor.execute('''
                        SELECT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock,
                        data_attesa_autorizzazione, data_pronta_da_riconsegnare, id
                        FROM dati
                        WHERE (UPPER(targa) LIKE UPPER(%s) OR UPPER(flotta) LIKE UPPER(%s))
                        AND LOWER(stato) NOT IN ('riconsegnata lavorata', '24 riconsegnata lavorata', 'riconsegnata da stock', '25 riconsegnata da stock', 'non autorizzata', '26 non autorizzata')
                    ''', (f'%{search_filter}%', f'%{search_filter}%'))
                else:
                    cursor.execute('''
                        SELECT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock,
                        data_attesa_autorizzazione, data_pronta_da_riconsegnare, id
                        FROM dati
                        WHERE LOWER(stato) NOT IN ('riconsegnata lavorata', '24 riconsegnata lavorata', 'riconsegnata da stock', '25 riconsegnata da stock', 'non autorizzata', '26 non autorizzata')
                    ''')
                
                all_regular_rows = cursor.fetchall()
                
                # Process records with the same targa - same logic as PyQt app
                targa_grouped_records = {}
                for row in all_regular_rows:
                    targa = row[0]  # targa is first column
                    if targa not in targa_grouped_records:
                        targa_grouped_records[targa] = []
                    targa_grouped_records[targa].append(row)
                
                # Apply targa grouping rules
                regular_rows = []
                for targa, records in targa_grouped_records.items():
                    # Sort by ID descending (most recent first), handling None values
                    try:
                        records.sort(key=lambda r: r[25] if r[25] is not None else 0, reverse=True)  # id is index 25 now
                    except Exception as sort_error:
                        print(f"Error sorting records for targa {targa}: {sort_error}")
                        # If sorting fails, just use the records as-is
                        pass
                    
                    # Check if we have multiple records and any of them are not "Consegnata"
                    try:
                        non_consegnata_records = [r for r in records if r[3] and r[3].lower() != 'consegnata']  # stato is index 3
                        
                        if non_consegnata_records:
                            # Add all in-process records
                            for record in non_consegnata_records:
                                regular_rows.append(record)
                        else:
                            # If all are consegnata, add only the most recent one
                            regular_rows.append(records[0])
                    except Exception as filter_error:
                        print(f"Error filtering records for targa {targa}: {filter_error}")
                        # If filtering fails, just add the first record
                        if records:
                            regular_rows.append(records[0])
                
            except Exception as e:
                print(f"Error fetching regular records: {e}")
                regular_rows = []

            # Get "Pronta Oggi" records
            try:
                if search_filter:
                    cursor.execute('''
                        SELECT DISTINCT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                        FROM dati
                        WHERE (UPPER(targa) LIKE UPPER(%s) OR UPPER(flotta) LIKE UPPER(%s))
                        AND LOWER(stato) = 'pronta' AND data_pronta = %s
                    ''', (f'%{search_filter}%', f'%{search_filter}%', today_str))
                else:
                    cursor.execute('''
                        SELECT DISTINCT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                        FROM dati
                        WHERE LOWER(stato) = 'pronta' AND data_pronta = %s
                    ''', (today_str,))
                
                pronta_oggi_rows = cursor.fetchall()
            except Exception as e:
                print(f"Error fetching pronta oggi records: {e}")
                pronta_oggi_rows = []

            # Get other special state records
            try:
                # Pronta da riconsegnare
                if search_filter:
                    cursor.execute('''
                        SELECT DISTINCT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                        FROM dati
                        WHERE (UPPER(targa) LIKE UPPER(%s) OR UPPER(flotta) LIKE UPPER(%s))
                        AND LOWER(stato) = 'pronta da riconsegnare'
                    ''', (f'%{search_filter}%', f'%{search_filter}%'))
                else:
                    cursor.execute('''
                        SELECT DISTINCT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                        FROM dati
                        WHERE LOWER(stato) = 'pronta da riconsegnare'
                    ''')
                
                pronta_da_riconsegnare_rows = cursor.fetchall()
            except Exception as e:
                print(f"Error fetching pronta da riconsegnare records: {e}")
                pronta_da_riconsegnare_rows = []

            # Get "Riconsegnata lavorata" records for today only (like PyQt app)
            try:
                if search_filter:
                    cursor.execute('''
                        SELECT DISTINCT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                        FROM dati
                        WHERE (UPPER(targa) LIKE UPPER(%s) OR UPPER(flotta) LIKE UPPER(%s))
                        AND LOWER(stato) IN ('riconsegnata lavorata', '24 riconsegnata lavorata') AND data_consegnata = %s
                    ''', (f'%{search_filter}%', f'%{search_filter}%', today_str))
                else:
                    cursor.execute('''
                        SELECT DISTINCT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                        FROM dati
                        WHERE LOWER(stato) IN ('riconsegnata lavorata', '24 riconsegnata lavorata') AND data_consegnata = %s
                    ''', (today_str,))
                
                riconsegnata_lavorata_rows = cursor.fetchall()
            except Exception as e:
                print(f"Error fetching riconsegnata lavorata records: {e}")
                riconsegnata_lavorata_rows = []
            
            # Get "Riconsegnata da Stock" records for today only (like PyQt app)
            try:
                if search_filter:
                    cursor.execute('''
                        SELECT DISTINCT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                        FROM dati
                        WHERE (UPPER(targa) LIKE UPPER(%s) OR UPPER(flotta) LIKE UPPER(%s))
                        AND LOWER(stato) IN ('riconsegnata da stock', '25 riconsegnata da stock') AND data_riconsegnata_da_stock = %s
                    ''', (f'%{search_filter}%', f'%{search_filter}%', today_str))
                else:
                    cursor.execute('''
                        SELECT DISTINCT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                        FROM dati
                        WHERE LOWER(stato) IN ('riconsegnata da stock', '25 riconsegnata da stock') AND data_riconsegnata_da_stock = %s
                    ''', (today_str,))
                
                riconsegnata_da_stock_rows = cursor.fetchall()
            except Exception as e:
                print(f"Error fetching riconsegnata da stock records: {e}")
                riconsegnata_da_stock_rows = []

            try:
                # Non Autorizzata records for today
                if search_filter:
                    cursor.execute('''
                        SELECT DISTINCT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                        FROM dati
                        WHERE (UPPER(targa) LIKE UPPER(%s) OR UPPER(flotta) LIKE UPPER(%s))
                        AND LOWER(stato) = 'non autorizzata' AND data_non_autorizzata = %s
                    ''', (f'%{search_filter}%', f'%{search_filter}%', today_str))
                else:
                    cursor.execute('''
                        SELECT DISTINCT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                        FROM dati
                        WHERE LOWER(stato) = 'non autorizzata' AND data_non_autorizzata = %s
                    ''', (today_str,))
                
                non_autorizzata_rows = cursor.fetchall()
            except Exception as e:
                print(f"Error fetching non autorizzata records: {e}")
                non_autorizzata_rows = []

            try:
                # Gestione Altri Reparti records for today
                if search_filter:
                    cursor.execute('''
                        SELECT DISTINCT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                        FROM dati
                        WHERE (UPPER(targa) LIKE UPPER(%s) OR UPPER(flotta) LIKE UPPER(%s))
                        AND LOWER(stato) = 'gestione altri reparti' AND data_gestione_altri_reparti = %s
                    ''', (f'%{search_filter}%', f'%{search_filter}%', today_str))
                else:
                    cursor.execute('''
                        SELECT DISTINCT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock
                        FROM dati
                        WHERE LOWER(stato) = 'gestione altri reparti' AND data_gestione_altri_reparti = %s
                    ''', (today_str,))
                
                gestione_altri_reparti_rows = cursor.fetchall()
            except Exception as e:
                print(f"Error fetching gestione altri reparti records: {e}")
                gestione_altri_reparti_rows = []

            # Special handling for "Attesa Autorizzazione" - exact same query as PyQt app
            try:
                if search_filter:
                    cursor.execute('''
                        SELECT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock,
                        data_attesa_autorizzazione, data_pronta_da_riconsegnare, id
                        FROM dati
                        WHERE (UPPER(targa) LIKE UPPER(%s) OR UPPER(flotta) LIKE UPPER(%s))
                        AND (LOWER(stato) LIKE '%%attesa autoriz%%' OR LOWER(stato) LIKE '%%attesa autorizzazione%%' OR LOWER(stato) = '03 attesa autoriz.')
                    ''', (f'%{search_filter}%', f'%{search_filter}%'))
                else:
                    cursor.execute('''
                        SELECT targa, flotta, modello, stato, data_incarico, data_consegnata, ditta, entrata,
                        inizio_carr, inizio_mecc, data_lavorazione_cerchi, data_casa_madre, data_lavaggio, 
                        data_controllo_finale, data_photoshooting, data_altri_lavori, data_collaudo_mecc, data_collaudo_carr,
                        data_pronta, data_non_autorizzata, data_gestione_altri_reparti, data_iniziare_mecc, data_riconsegnata_da_stock,
                        data_attesa_autorizzazione, data_pronta_da_riconsegnare, id
                        FROM dati
                        WHERE (LOWER(stato) LIKE '%%attesa autoriz%%' OR LOWER(stato) LIKE '%%attesa autorizzazione%%' OR LOWER(stato) = '03 attesa autoriz.')
                    ''')
                
                # Add these additional records for "Attesa Autorizzazione" to the regular rows
                attesa_autorizzazione_rows = cursor.fetchall()
                
                # Track IDs we already have to avoid duplications (id is now at index 25)
                existing_ids = {row[25] for row in regular_rows if len(row) > 25 and row[25] is not None}
                
                # Only add records that aren't already in regular_rows
                for row in attesa_autorizzazione_rows:
                    if len(row) > 25 and row[25] is not None and row[25] not in existing_ids:
                        regular_rows.append(row)
                        existing_ids.add(row[25])
            except Exception as e:
                print(f"Error fetching attesa autorizzazione records: {e}")
                import traceback
                traceback.print_exc()

        # Add source tracking to records to avoid redundant date checking (like PyQt app)
        # Convert to list of dictionaries for easier manipulation
        def row_to_dict(row, source='regular'):
            return {
                'targa': row[0],
                'flotta': row[1],
                'modello': row[2],
                'stato': row[3],
                'data_incarico': row[4],
                'data_consegnata': row[5],
                'ditta': row[6],
                'entrata': row[7],
                'inizio_carr': row[8],
                'inizio_mecc': row[9],
                'data_lavorazione_cerchi': row[10] if len(row) > 10 else None,
                'data_casa_madre': row[11] if len(row) > 11 else None,
                'data_lavaggio': row[12] if len(row) > 12 else None,
                'data_controllo_finale': row[13] if len(row) > 13 else None,
                'data_photoshooting': row[14] if len(row) > 14 else None,
                'data_altri_lavori': row[15] if len(row) > 15 else None,
                'data_collaudo_mecc': row[16] if len(row) > 16 else None,
                'data_collaudo_carr': row[17] if len(row) > 17 else None,
                'data_pronta': row[18] if len(row) > 18 else None,
                'data_non_autorizzata': row[19] if len(row) > 19 else None,
                'data_gestione_altri_reparti': row[20] if len(row) > 20 else None,
                'data_iniziare_mecc': row[21] if len(row) > 21 else None,
                'data_riconsegnata_da_stock': row[22] if len(row) > 22 else None,
                'data_attesa_autorizzazione': row[23] if len(row) > 23 else None,
                'data_pronta_da_riconsegnare': row[24] if len(row) > 24 else None,
                'id': row[25] if len(row) > 25 else None,  # ID is at index 25
                '_source': source
            }
        
        # Convert all rows to dictionaries with source tracking
        rows = []
        for row in regular_rows:
            rows.append(row_to_dict(row, 'regular'))
        for row in pronta_oggi_rows:
            rows.append(row_to_dict(row, 'pronta_oggi'))
        for row in pronta_da_riconsegnare_rows:
            rows.append(row_to_dict(row, 'pronta_da_riconsegnare'))
        for row in riconsegnata_lavorata_rows:
            rows.append(row_to_dict(row, 'today_only_24'))
        for row in riconsegnata_da_stock_rows:
            rows.append(row_to_dict(row, 'today_only_25'))
        for row in non_autorizzata_rows:
            rows.append(row_to_dict(row, 'today_only_26'))
        for row in gestione_altri_reparti_rows:
            rows.append(row_to_dict(row, 'gestione_altri_reparti'))

        def match_state_to_column(stato, ditta=None):
            """Match a state to the appropriate column based on the state mapping - matches PyQt app exactly"""
            stato_lower = stato.lower()
            
            # Special handling for "in carr" or "lavorazione carr" states
            if "lavorazione carr" in stato_lower:
                if ditta:
                    # Map specific company names to their correct headers
                    ditta_upper = ditta.upper()
                    
                    # Specific matches for each company
                    if "B2B" in ditta_upper:
                        return "05 In Carr. B2B"
                    elif any(x in ditta_upper for x in ["HPS", "HPSV"]):
                        return "06 In Carr. HPSV"
                    elif "PIBO" in ditta_upper:
                        return "07 In Carr. PIBO"
                    elif "ENTERPRISE" in ditta_upper or "INTER" in ditta_upper:
                        return "08 In Carr. ENTERPRISE"
                    elif "REDCAR" in ditta_upper or "RED CAR" in ditta_upper:
                        return "09 In Carr. REDCAR"
                    elif "B2C" in ditta_upper:
                        return "10 In Carr. B2C"
                    
                    # If no specific match was found, try numeric code matching
                    if ditta.isdigit():
                        if ditta == "1":
                            return "05 In Carr. B2B"
                        elif ditta == "2":
                            return "06 In Carr. HPSV"
                        elif ditta == "3":
                            return "07 In Carr. PIBO"
                        elif ditta == "4":
                            return "08 In Carr. ENTERPRISE"
                        elif ditta == "5":
                            return "09 In Carr. REDCAR"
                        elif ditta == "6":
                            return "10 In Carr. B2C"
                    
                    # Final fallback - use first character but be more strict
                    first_char = ditta[0].upper()
                    if first_char == "B" and len(ditta) > 1:
                        # Check second character to differentiate B2B from B2C
                        if len(ditta) > 2 and ditta[1:3] == "2B":
                            return "05 In Carr. B2B"
                        elif len(ditta) > 2 and ditta[1:3] == "2C":
                            return "10 In Carr. B2C"
                        else:
                            # Generic B ditta goes to B2B
                            return "05 In Carr. B2B"
                    elif first_char == "H":
                        return "06 In Carr. HPSV"
                    elif first_char == "P":
                        return "07 In Carr. PIBO"
                    elif first_char == "I" or first_char == "E":
                        return "08 In Carr. ENTERPRISE"
                    elif first_char == "R":
                        return "09 In Carr. REDCAR"
                    elif first_char == "C":
                        return "10 In Carr. B2C"
                    
                    # If still no match, use default
                    return "04 Iniziare Carr."
                else:
                    # No ditta specified, use default
                    return "04 Iniziare Carr."
            
            # Special handling for attesa autorizzazione
            if "attesa autorizzazione" in stato_lower or "autorizzazione" in stato_lower:
                return "03 Attesa Autoriz."

            # Special handling for lavorazione cerchi / rettifica cerchi
            if "lavorazione cerchi" in stato_lower or "rettifica cerchi" in stato_lower:
                return "16 Rettifica cerchi"
                
            # Special handling for in meccanica / lavorazione mecc
            if "in meccanica" in stato_lower or "lavorazione mecc" in stato_lower:
                return "14 In Meccanica"
                
            # Special handling for in casa madre / casa madre
            if "in casa madre" in stato_lower or "casa madre" in stato_lower:
                return "18 In Casa Madre"
                
            # Special handling for iniziare carr
            if "iniziare carr" in stato_lower:
                return "04 Iniziare Carr."
                
            # Special handling for collaudo carr
            if "collaudo carr" in stato_lower:
                return "12 Collaudo Carr."
                
            # Special handling for iniziare mecc
            if "iniziare mecc" in stato_lower:
                return "13 Iniziare Mecc."
                
            # Special handling for collaudo mecc
            if "collaudo mecc" in stato_lower:
                return "15 Collaudo Mecc."
                
            # Special handling for pronta da riconsegnare
            if "pronta da riconsegnare" in stato_lower:
                return "23 Pronta da riconsegnare"
                
            # Special handling for riconsegnata da stock
            if "riconsegnata da stock" in stato_lower:
                return "25 Riconsegnata da Stock"
            
            # Define state mapping exactly as in PyQt app
            state_mapping = {
                "01 in stock luxardo": ["01 in stock luxardo", "in stock", "stock luxardo"],
                "02 attesa perizia": ["02 attesa perizia", "attesa perizia", "perizia"],
                "03 attesa autoriz": ["03 attesa autoriz", "attesa autorizzazione", "autorizzazione"],
                "04 iniziare carr": ["04 iniziare carr", "iniziare carr"],
                "11 attesa ricambi": ["11 attesa ricambi", "attesa ricambi"],
                "12 collaudo carr": ["12 collaudo carr", "collaudo carr"],
                "13 iniziare mecc": ["13 iniziare mecc", "iniziare mecc"],
                "14 in meccanica": ["14 in meccanica", "in meccanica", "lavorazione mecc"],
                "15 collaudo mecc": ["15 collaudo mecc", "collaudo mecc"],
                "16 rettifica cerchi": ["16 rettifica cerchi", "rettifica cerchi", "lavorazione cerchi"],
                "17 altri lavori": ["17 altri lavori", "altri lavori"],
                "18 in casa madre": ["18 in casa madre", "in casa madre", "casa madre"],
                "19 lavaggio": ["19 lavaggio", "lavaggio"],
                "20 controllo finale": ["20 controllo finale", "controllo finale"],
                "21 photoshooting": ["21 photoshooting", "photoshooting"],
                "22 pronta oggi": ["22 pronta oggi", "pronta oggi", "pronta"],
                "23 pronta da riconsegnare": ["23 pronta da riconsegnare", "pronta da riconsegnare"],
                "24 riconsegnata lavorata": ["24 riconsegnata lavorata", "riconsegnata lavorata"],
                "25 riconsegnata da stock": ["25 riconsegnata da stock", "riconsegnata da stock"],
                "26 non autorizzata": ["26 non autorizzata", "non autorizzata"],
                "27 gestione altri reparti": ["27 gestione altri reparti", "gestione altri reparti"]
            }
            
            # Check for matches in state mapping
            for column_key, terms in state_mapping.items():
                if any(term in stato_lower for term in terms):
                    # Map to the appropriate column header
                    for header in all_headers:
                        if header.lower().endswith(column_key.lower().replace("01 ", "").replace("02 ", "").replace("03 ", "").replace("04 ", "").replace("11 ", "").replace("12 ", "").replace("13 ", "").replace("14 ", "").replace("15 ", "").replace("16 ", "").replace("17 ", "").replace("18 ", "").replace("19 ", "").replace("20 ", "").replace("21 ", "").replace("22 ", "").replace("23 ", "").replace("24 ", "").replace("25 ", "").replace("26 ", "").replace("27 ", "")):
                            return header
            
            return None
        
        # Process each vehicle record to determine which column it belongs in
        for row in rows:
            targa = row['targa']
            flotta = row['flotta']
            modello = row['modello']
            stato = row['stato'].strip() if row['stato'] else ''
            data_incarico = row['data_incarico']
            ditta = row['ditta']
            
            # Find the appropriate column for this record
            target_column = None
            stato_lower = stato.lower()
            
            # Use source tracking like PyQt app to prevent incorrect assignment
            record_source = row.get('_source', 'regular')
            if record_source == 'today_only_24':
                target_column = "24 Riconsegnata lavorata"
            elif record_source == 'today_only_25':
                target_column = "25 Riconsegnata da Stock"
            elif record_source == 'today_only_26':
                target_column = "26 Non Autorizzata"
            # Handle attesa autorizzazione FIRST to ensure proper matching
            elif 'attesa autoriz' in stato_lower or 'attesa autorizzazione' in stato_lower or stato_lower == '03 attesa autoriz.':
                target_column = "03 Attesa Autoriz."
            # Handle always-show and specific states
            elif 'pronta da riconsegnare' in stato_lower:
                target_column = "23 Pronta da riconsegnare"
            elif 'pronta' in stato_lower:  # This will catch 'pronta oggi' and 'pronta'
                target_column = "22 Pronta Oggi"
            elif 'gestione altri reparti' in stato_lower:
                target_column = "27 Gestione Altri Reparti"
            # Check if any today-only states are leaking from regular records
            elif stato.lower() in ['riconsegnata lavorata', 'riconsegnata da stock', 'non autorizzata']:
                # Don't assign these to any column - they should come from today-only queries
                target_column = None
            # For all other records, use the regular state matching
            else:
                target_column = match_state_to_column(stato, ditta)
                
                # Check if match_state_to_column is trying to assign today-only states
                if target_column in ["24 Riconsegnata lavorata", "25 Riconsegnata da Stock", "26 Non Autorizzata"]:
                    target_column = None  # Block the assignment
            
            # If we found a matching column, add the record
            if target_column and target_column in records_by_column:
                records_by_column[target_column].append({
                    'targa': targa,
                    'flotta': flotta,
                    'modello': modello,
                    'stato': stato,
                    'data_incarico': data_incarico,
                    'ditta': ditta,
                    'entrata': row['entrata'],
                    'inizio_carr': row['inizio_carr'],
                    'inizio_mecc': row['inizio_mecc'],
                })
        
        # Filter the headers based on which ones have records
        active_headers = []
        
        # Always show headers if they have records
        for header in always_show_headers:
            if records_by_column[header]:
                active_headers.append(header)
        
        # Show "In Carr." headers only if they have records
        for header in in_carr_headers:
            if header in records_by_column and records_by_column[header]:
                active_headers.append(header)
        
        # Add other conditional headers only if they have records
        for header in conditional_headers:
            if header in records_by_column and records_by_column[header]:
                active_headers.append(header)
        
        # Add today-only states only if they have records
        for header in today_only_states:
            if header in records_by_column and records_by_column[header]:
                active_headers.append(header)
        
        # Function to calculate working days (same as PyQt app)
        def calculate_working_days(start_date, end_date):
            if start_date == end_date:
                return 1
            earlier_date = min(start_date, end_date)
            later_date = max(start_date, end_date)
            total_days = (later_date - earlier_date).days + 1
            day_gen = (earlier_date + timedelta(days=x) for x in range(total_days))
            days = sum(1 for d in day_gen if d.weekday() < 5)
            return max(1, days)
        
        # Function to get color (same logic as PyQt app)
        def get_color_for_targa(header, stato, entrata, today_date):
            header_lower = header.lower()
            header_num = header.split()[0] if " " in header else ""
            
            # Special states with fixed colors (exact same as PyQt app)
            if "pronta" in stato.lower() or "pronta" in header_lower:
                return "#008000"  # Dark Green - QColor(0, 128, 0)
            elif "consegnata" in stato.lower() or "consegnata" in header_lower:
                return "#008000"  # Dark Green - QColor(0, 128, 0)
            elif "riconsegnata da stock" in stato.lower() or "riconsegnata da stock" in header_lower:
                return "#008000"  # Dark Green - QColor(0, 128, 0)
            elif "non autorizzata" in stato.lower() or "non autorizzata" in header_lower:
                return "#808080"  # Gray - QColor(128, 128, 128)
            
            try:
                # Special handling for "In Carr" (Lavorazione) records
                if "in carr" in header_lower and header_num in ["05", "06", "07", "08", "09", "10"]:
                    if entrata:
                        entrata_date = datetime.strptime(entrata, '%d/%m/%Y').date()
                        actual_days = calculate_working_days(entrata_date, today_date)
                        days_remaining = 5 - actual_days  # 5-day countdown for Lavorazione
                        
                        # Color logic for Lavorazione records
                        if days_remaining >= 0:
                            # Within 5-day window, show normal countdown
                            return "#ADD8E6"  # Light Blue for on time - QColor(173, 216, 230)
                        else:
                            # After 5 days, show overtime with red color
                            return "#FF0000"  # Red for overdue - QColor(255, 0, 0)
                    else:
                        return "#ADD8E6"  # Default to light blue
                
                # Special handling for "In Meccanica" states
                elif "in meccanica" in header_lower or header_num == "14":
                    if entrata:
                        entrata_date = datetime.strptime(entrata, '%d/%m/%Y').date()
                        actual_days = calculate_working_days(entrata_date, today_date)
                        days_remaining = 6 - actual_days
                        
                        # Color logic for In Meccanica based on days remaining
                        if days_remaining <= 0:
                            return "#FF0000"  # Red for overdue - QColor(255, 0, 0)
                        else:
                            return "#ADD8E6"  # Light Blue for on time - QColor(173, 216, 230)
                    else:
                        return "#ADD8E6"  # Default to light blue
                
                # For all other states, calculate days since entry
                days = 1  # Default
                if entrata:
                    try:
                        entrata_date = datetime.strptime(entrata, '%d/%m/%Y').date()
                        days = calculate_working_days(entrata_date, today_date)
                    except (ValueError, TypeError):
                        pass
                
                # Apply color based on days (exact same as PyQt app)
                if days <= 5:
                    return "#ADD8E6"      # Light Blue for 0-5 days - QColor(173, 216, 230)
                elif days <= 10:
                    return "#FFFF00"      # Yellow for 6-10 days - QColor(255, 255, 0)
                elif days <= 15:
                    return "#FFA500"      # Orange for 11-15 days - QColor(255, 165, 0)
                else:
                    return "#FF0000"      # Red for 16+ days - QColor(255, 0, 0)
                    
            except (ValueError, TypeError):
                return "#ADD8E6"  # Default to light blue
            
            return "#ADD8E6"  # Default color
        
        # Prepare the response data
        status_vehicles = {}
        status_counts = {}
        
        for header in active_headers:
            vehicles = records_by_column[header]
            status_counts[header] = len(vehicles)
            
            # Sort vehicles by days since entry date (from entrata)
            sorted_vehicles = []
            for vehicle in vehicles:
                targa = vehicle['targa']
                entrata = vehicle['entrata']
                days = 0
                
                # Calculate days since entry
                if entrata:
                    try:
                        entrata_date = datetime.strptime(entrata, '%d/%m/%Y').date()
                        days = calculate_working_days(entrata_date, today_date)
                    except (ValueError, TypeError):
                        pass
                        
                # Add days as sorting key
                sorted_vehicles.append((days, vehicle))
            
            # Sort by days (descending - more days at top)
            sorted_vehicles.sort(reverse=True, key=lambda x: x[0])
            
            # Format display data for each vehicle - with days formatting like PyQt app
            vehicle_list = []
            for days, vehicle in sorted_vehicles:
                targa = vehicle['targa']
                flotta = vehicle['flotta']
                modello = vehicle['modello']
                stato = vehicle['stato']
                entrata = vehicle['entrata']
                data_incarico = vehicle['data_incarico']
                
                # Format display text with days like PyQt app
                header_lower = header.lower()
                header_num = header.split()[0] if " " in header else ""
                
                # For special states like pronta, consegnata, etc., show just the targa
                if ("pronta" in stato.lower() or "consegnata" in stato.lower() or 
                    "riconsegnata" in stato.lower() or "non autorizzata" in stato.lower() or
                    "gestione altri reparti" in stato.lower()):
                    display_text = targa
                else:
                    # For all other states, show targa with days
                    if days > 0:
                        display_text = f"{targa} - {days} GG"
                    else:
                        display_text = targa
                
                # Get the color for this vehicle
                color = get_color_for_targa(header, stato, entrata, today_date)
                
                vehicle_list.append({
                    'targa': targa,
                    'flotta': flotta,
                    'modello': modello,
                    'display_targa': display_text,
                    'color': color,
                    'days': days
                })
            
            status_vehicles[header] = vehicle_list
        
        # Calculate total count
        total_count = sum(len(vehicles) for vehicles in status_vehicles.values())
        
        return jsonify({
            'status_columns': active_headers,
            'status_vehicles': status_vehicles,
            'status_counts': status_counts,
            'total_count': total_count
        })
        
    except Exception as e:
        safe_log_error(f"Error in get_grid_data: {e}")
        print(f"Error in get_grid_data: {e}")
        import traceback
        safe_log_error(traceback.format_exc())
        traceback.print_exc()
        return jsonify({"error": f"Failed to fetch grid data: {str(e)}"}), 500

@app.route('/api/grid_data_flotta')
@login_required
def get_grid_data_flotta():
    """API endpoint to get vehicle data with flotta-based coloring for stato lavorazioni 2"""
    try:
        safe_log_info("Accessing grid_data_flotta API endpoint")
        
        conn = get_db_connection()
        if not conn:
            safe_log_error("Database connection failed in grid_data_flotta")
            return jsonify({"error": "Database connection failed"}), 500
        
        safe_log_info("Database connection successful")
        
        # Get search filter
        search_filter = request.args.get('search', '').strip()
        safe_log_info(f"Search filter: '{search_filter}'")
        
        # Get today's date
        today_str = datetime.now().strftime('%d/%m/%Y')
        today_date = datetime.now().date()
        safe_log_info(f"Today's date: {today_str}")
        
        # Use the same data fetching logic as the regular grid
        # Define the exact same headers as in the PyQt app
        always_show_headers = [
            "01 In Stock Luxardo",
            "02 Attesa Perizia", 
            "03 Attesa Autoriz.",
            "04 Iniziare Carr."
        ]
        
        conditional_headers = [
            "11 Attesa Ricambi",
            "12 Collaudo Carr.",
            "13 Iniziare Mecc.",
            "14 In Meccanica",
            "15 Collaudo Mecc.",
            "16 Rettifica cerchi",
            "17 Altri lavori",
            "18 In Casa Madre",
            "19 Lavaggio",
            "20 Controllo Finale",
            "21 Photoshooting"
        ]
        
        today_only_states = [
            "22 Pronta Oggi",
            "23 Pronta da riconsegnare", 
            "24 Riconsegnata lavorata",
            "25 Riconsegnata da Stock",
            "26 Non Autorizzata",
            "27 Gestione Altri Reparti"
        ]
        
        # In Carr headers with company names
        in_carr_headers = [
            "05 In Carr. B2B",
            "06 In Carr. HPSV",
            "07 In Carr. PIBO",
            "08 In Carr. ENTERPRISE",
            "09 In Carr. REDCAR",
            "10 In Carr. B2C"
        ]
        
        # Create all headers list
        all_headers = always_show_headers + in_carr_headers + conditional_headers + today_only_states
        
        # Create a dictionary to store records for each column
        records_by_column = {header: [] for header in all_headers}
        
        # Use the same data fetching logic as the regular API but without the complex queries
        # We'll reuse the existing get_grid_data logic by calling it internally
        try:
            # Temporarily store the current request args
            original_args = request.args
            
            # Call the regular grid data function with the same parameters
            with app.test_request_context(f'/api/grid_data?search={search_filter}'):
                regular_response = get_grid_data()
                regular_data = regular_response.get_json()
        except Exception as e:
            safe_log_error(f"Error getting regular grid data: {e}")
            return jsonify({"error": "Failed to fetch base data"}), 500
        
        # Function to get flotta-based color (same logic as PyQt stato_lavorazioni_2)
        def get_flotta_color(flotta, stato):
            """Get color based on flotta with special state overrides"""
            # Check for special states first (these override flotta colors)
            if stato:
                stato_lower = stato.lower()
                if 'pronta' in stato_lower and 'riconsegnare' not in stato_lower:
                    return "#90EE90"  # Light green
                elif 'consegnata' in stato_lower and 'riconsegnata' not in stato_lower:
                    return "#FFD700"  # Gold
                elif 'riconsegnata da stock' in stato_lower:
                    return "#FFA500"  # Orange
                elif 'non autorizzata' in stato_lower:
                    return "#FF6B6B"  # Light red
                elif 'gestione altri reparti' in stato_lower:
                    return "#D3D3D3"  # Light gray
            
            # Use flotta-based coloring (same as PyQt app)
            if not flotta:
                return "#CCCCCC"  # Light gray for unknown flotta
            
            flotta_upper = flotta.upper()
            if 'DRIVALIA' in flotta_upper:
                return "#B3FFB3"  # Light bright green
            elif 'ALD' in flotta_upper:
                return "#FFE066"  # Light yellow
            elif 'AUTOTORINO' in flotta_upper:
                return "#FFB366"  # Light orange
            elif 'STELLANTIS' in flotta_upper:
                return "#D9B3FF"  # Light purple
            elif 'LEONORI' in flotta_upper:
                return "#FF9999"  # Light red/pink
            elif 'MIRAUTO' in flotta_upper:
                return "#66B3FF"  # Light blue
            elif 'AUTOMOBILE ROMA' in flotta_upper:
                return "#66FFFF"  # Light cyan
            elif 'FLEXAUTO' in flotta_upper:
                return "#FF66FF"  # Light magenta
            else:
                return "#CCCCCC"  # Light gray for other flotte
        
        # Process the regular data but apply flotta-based coloring
        if 'status_vehicles' in regular_data:
            status_vehicles_flotta = {}
            for status, vehicles in regular_data['status_vehicles'].items():
                flotta_vehicles = []
                for vehicle in vehicles:
                    # Apply flotta-based coloring
                    flotta_color = get_flotta_color(vehicle.get('flotta'), vehicle.get('stato'))
                    
                    # Create new vehicle dict with flotta color
                    flotta_vehicle = vehicle.copy()
                    flotta_vehicle['color'] = flotta_color
                    flotta_vehicles.append(flotta_vehicle)
                
                status_vehicles_flotta[status] = flotta_vehicles
            
            # Return the data with flotta-based coloring
            return jsonify({
                'status_columns': regular_data.get('status_columns', []),
                'status_vehicles': status_vehicles_flotta,
                'status_counts': regular_data.get('status_counts', {}),
                'total_count': regular_data.get('total_count', 0)
            })
        else:
            return jsonify({"error": "No vehicle data available"}), 500
        
    except Exception as e:
        safe_log_error(f"Error in get_grid_data_flotta: {e}")
        print(f"Error in get_grid_data_flotta: {e}")
        import traceback
        safe_log_error(traceback.format_exc())
        traceback.print_exc()
        return jsonify({"error": f"Failed to fetch flotta grid data: {str(e)}"}), 500

@app.route('/api/vehicles')
def get_vehicles():
    """API endpoint to get vehicle data - no login required"""
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cursor = conn.cursor()
        
        # Get filter parameters
        status = request.args.get('status', None)
        flotta = request.args.get('flotta', None)
        
        # Base query
        query = """
            SELECT id, flotta, targa, modello, entrata, data_incarico, ditta, 
                   stato, prev_uscita, data_pronta, data_consegnata,
                   telaio, km, provenienza, incarico_filiale, venduta
            FROM dati
        """
        
        # Add filters
        params = []
        where_clauses = []
        
        if status:
            where_clauses.append("stato = %s")
            params.append(status)
        
        if flotta:
            where_clauses.append("flotta ILIKE %s")
            params.append(f"%{flotta}%")
        
        if where_clauses:
            query += " WHERE " + " AND ".join(where_clauses)
        
        # Add ordering
        query += " ORDER BY entrata DESC"
        
        cursor.execute(query, params)
        columns = [desc[0] for desc in cursor.description]
        
        # Fetch all results before closing the cursor
        rows = cursor.fetchall()
        vehicles = []
        
        for row in rows:
            vehicle = dict(zip(columns, row))
            
            # Format dates for JSON
            for date_field in ['entrata', 'data_incarico', 'prev_uscita', 'data_pronta', 'data_consegnata']:
                if vehicle.get(date_field):
                    try:
                        # Ensure date is in dd/mm/yyyy format
                        date_obj = datetime.strptime(vehicle[date_field], '%d/%m/%Y')
                        vehicle[date_field] = date_obj.strftime('%d/%m/%Y')
                    except:
                        pass
            
            vehicles.append(vehicle)
        
        cursor.close()
        return jsonify(vehicles)
    
    except Exception as e:
        # Log the error for debugging
        print(f"Error in get_vehicles: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/status_counts')
def get_status_counts():
    """API endpoint to get counts of vehicles by status - no login required"""
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cursor = conn.cursor()
        
        # Get filter parameter
        flotta = request.args.get('flotta', None)
        
        # Base query
        query = """
            SELECT stato, COUNT(*) as count
            FROM dati
        """
        
        # Add filter
        params = []
        if flotta:
            query += " WHERE flotta ILIKE %s"
            params.append(f"%{flotta}%")
        
        # Group by status
        query += " GROUP BY stato ORDER BY stato"
        
        cursor.execute(query, params)
        # Fetch all results before closing the cursor
        results = cursor.fetchall()
        status_counts = {row[0]: row[1] for row in results}
        cursor.close()
        
        return jsonify(status_counts)
    
    except Exception as e:
        # Log the error for debugging
        print(f"Error in get_status_counts: {str(e)}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/flotte')
def get_flotte():
    """API endpoint to get list of flotte - no login required"""
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cursor = conn.cursor()
        
        query = """
            SELECT DISTINCT flotta
            FROM dati
            WHERE flotta IS NOT NULL AND flotta != ''
            ORDER BY flotta
        """
        
        cursor.execute(query)
        # Fetch all results before closing the cursor
        flotte = [row[0] for row in cursor.fetchall()]
        cursor.close()
        
        return jsonify(flotte)
    
    except Exception as e:
        # Log the error for debugging
        print(f"Error in get_flotte: {str(e)}")
        return jsonify({"error": str(e)}), 500

def create_web_users_table():
    """Create the users table if it doesn't exist and ensure admin user exists"""
    conn = get_db_connection()
    if not conn:
        print("Failed to connect to database to create users table")
        return False
    
    try:
        cursor = conn.cursor()
        
        # Check if users table exists
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables
                WHERE table_name = 'users'
            )
        """)
        table_exists = cursor.fetchone()[0]
        
        if not table_exists:
            # Create users table with bcrypt password hashing
            cursor.execute("""
                CREATE TABLE users (
                    id SERIAL PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'consulente_tecnico', 'direzione', 'cliente', 'piazzalista')),
                    created_by VARCHAR(50),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print("Created users table successfully")
        
        # Check if admin user 'alex' exists
        cursor.execute("SELECT COUNT(*) FROM users WHERE username = 'alex'")
        admin_exists = cursor.fetchone()[0] > 0
        
        if not admin_exists:
            # Create admin user 'alex' with the correct password
            admin_password = '2580v'  # Using the correct password
            hashed_password = bcrypt.hashpw(admin_password.encode('utf-8'), bcrypt.gensalt())
            cursor.execute("""
                INSERT INTO users (username, password_hash, role, created_by)
                VALUES (%s, %s, %s, %s)
            """, ('alex', hashed_password.decode('utf-8'), 'admin', 'system'))
            print("Created admin user 'alex' successfully")
        else:
            print("Admin user 'alex' already exists")
        
        conn.commit()
        cursor.close()
        return True
    
    except Exception as e:
        print(f"Error creating users table: {e}")
        return False

def stop_web_server():
    """Stop the web server"""
    global server_thread
    
    if server_thread and server_thread.is_alive():
        try:
            # First try to make a request to the shutdown endpoint
            try:
                import requests
                requests.get('http://localhost:5000/shutdown', timeout=1)
            except:
                pass
            
            # Wait a bit for the server to shut down
            time.sleep(1)
            
            # If the thread is still alive, terminate it
            if server_thread.is_alive():
                # Instead of using _stop flag, we'll use a more graceful approach
                server_thread.join(timeout=2)  # Wait up to 2 seconds for the thread to stop
                if server_thread.is_alive():
                    # If still alive after timeout, we need to force stop
                    import ctypes
                    ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_long(server_thread.ident), ctypes.py_object(SystemExit))
            
            server_thread = None
            print("Web server shutdown initiated")
            return True
        except Exception as e:
            print(f"Failed to stop web server: {e}")
            return False
    else:
        print("Web server is not running")
        return True

@app.route('/shutdown')
def shutdown():
    """Shutdown the server"""
    try:
        # Get the werkzeug server
        func = request.environ.get('werkzeug.server.shutdown')
        if func is None:
            # For newer Flask versions, we need to use a different approach
            # Instead of os._exit(0), we'll raise a SystemExit
            raise SystemExit(0)
        func()
        return 'Server shutting down...'
    except:
        return 'Server shutting down...'

def start_web_server(conn, host='0.0.0.0', port=5000):
    """Start the web server in a separate thread"""
    global server_thread
    
    try:
        # Set the database connection
        if not set_db_connection(conn):
            print("ERROR: Failed to set database connection for web server")
            return False
        
        # Test database connection
        try:
            test_conn = get_db_connection()
            if test_conn:
                cursor = test_conn.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchone()
                cursor.close()
                print("✓ Database connection test successful")
            else:
                print("ERROR: Database connection test failed - no connection")
                return False
        except Exception as db_error:
            print(f"ERROR: Database connection test failed: {db_error}")
            return False
        
        # Create web_users table if it doesn't exist
        if not create_web_users_table():
            print("WARNING: Failed to create users table (may already exist)")
        
        # Test template directory
        try:
            template_path = app.template_folder
            if os.path.exists(template_path):
                print(f"✓ Template directory found: {template_path}")
            else:
                print(f"WARNING: Template directory not found: {template_path}")
        except Exception as template_error:
            print(f"ERROR: Template directory check failed: {template_error}")
        
        # Start Flask app in a separate thread
        def run_app():
            try:
                print(f"Starting Flask server on {host}:{port}")
                app.run(host=host, port=port, debug=False, use_reloader=False, threaded=True)
            except SystemExit:
                print("Web server shutting down...")
            except Exception as e:
                print(f"Web server error: {e}")
                import traceback
                traceback.print_exc()
        
        # Stop any existing server thread
        if server_thread and server_thread.is_alive():
            print("Stopping existing web server...")
            stop_web_server()
            time.sleep(2)
        
        server_thread = threading.Thread(target=run_app)
        server_thread.daemon = True  # Thread will exit when main program exits
        server_thread.start()
        
        # Wait a moment to check if server started successfully
        time.sleep(1)
        if server_thread.is_alive():
            print(f"✓ Web server started successfully on http://{host}:{port}")
            return True
        else:
            print("ERROR: Web server failed to start")
            return False
            
    except Exception as e:
        print(f"ERROR: Exception in start_web_server: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    # For testing the web server standalone
    import configparser
    
    config = configparser.ConfigParser()
    config.read('config.ini')
    
    try:
        # Connect to the database using actual config values
        conn = psycopg2.connect(
            host=config.get('database', 'host', fallback='localhost'),
            port=config.get('database', 'port', fallback='5432'),
            database=config.get('database', 'name', fallback='RctopcarDB1'),  # Fixed: use 'name' not 'database'
            user=config.get('database', 'user', fallback='postgres'),
            password=config.get('database', 'password', fallback='')
        )
        
        # Set the connection for the web server
        set_db_connection(conn)
        
        # Create web_users table
        create_web_users_table()
        
        # Run the Flask app
        app.run(host='0.0.0.0', port=5000, debug=True)
    except Exception as e:
        print(f"Error connecting to database: {e}")