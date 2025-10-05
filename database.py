import configparser
from sqlalchemy import create_engine

import configparser
from sqlalchemy import create_engine
import os
import sys

def resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller."""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# Load database configuration from config.ini
config = configparser.ConfigParser()
config.read('config.ini')  # Adjust path if necessary

# Ensure that the 'database' section exists in the configuration
if 'database' not in config:
    raise KeyError("The configuration file does not contain a 'database' section.")

# Retrieve credentials from config
db_config = config['database']
DATABASE_URI = f"postgresql://{db_config['user']}:{db_config['password']}@{db_config['host']}:{db_config['port']}/{db_config['name']}"

# Create SQLAlchemy engine
engine = create_engine(DATABASE_URI)


