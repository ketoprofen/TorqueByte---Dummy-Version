# TorqueByte Database Management System

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.6%2B-blue)](https://www.python.org/downloads/)
[![Database](https://img.shields.io/badge/database-PostgreSQL-316192.svg)](https://www.postgresql.org/)
[![GUI](https://img.shields.io/badge/GUI-PyQt5-41CD52)](https://pypi.org/project/PyQt5/)

## 📖 Overview

TorqueByte is a comprehensive B2B database management system designed for managing vehicle fleets, work orders, and business operations. The application provides a modern PyQt5-based GUI with integrated web server capabilities, automatic backup systems, multi-user management, and a sophisticated auto-update mechanism.

### Key Features

- **🚗 Fleet Management**: Complete vehicle and fleet data management
- **📋 Work Order Tracking**: Monitor work status and operations
- **👥 Multi-User System**: Role-based access control and user management
- **📊 Advanced Reporting**: Statistics, analytics, and Excel export/import
- **🌐 Integrated Web Server**: Remote access through built-in web interface
- **🔄 Auto-Update System**: Automatic application updates via GitHub releases
- **💾 Backup & Restore**: Automated database backup and restoration
- **📸 Photo Management**: Vehicle photo storage and management system
- **🔐 Security Features**: Encrypted passwords and secure database connections

## 🏗️ System Architecture

```
TorqueByte/
├── Core Application/
│   ├── main.py                    # Application entry point
│   ├── main_window.py             # Main GUI window
│   └── database.py                # Database connections
├── Database Management/
│   ├── db_connection.py           # Connection handling
│   ├── database_config.py         # Configuration management
│   └── backup_tab.py              # Backup operations
├── User Interface/
│   ├── base_widgets.py            # UI components
│   ├── config_tab.py              # Configuration interface
│   └── closeable_tab_widget.py    # Tab management
├── Update System/
│   ├── auto_updater.py            # Core update functionality
│   ├── update_manager.py          # Update management
│   ├── updates_tab.py             # Update UI
│   └── github_update_checker.py   # GitHub integration
├── Web Interface/
│   ├── stato_lavorazioni_*.py     # Web server components
│   └── templates/                 # Web templates
└── Build & Deployment/
    ├── build.py                   # Application builder
    ├── build_installer.py         # Installer creation
    └── config_manager.py          # Configuration utility
```

## 🛠️ Installation

### Prerequisites

- **Python 3.6 or higher**
- **PostgreSQL 9.6 or higher**
- **Windows, Linux, or macOS**

### Dependencies

```bash
pip install PyQt5 psycopg2-binary bcrypt configparser requests pillow
```

### Step 1: Clone the Repository

```bash
git clone https://github.com/ketoprofen/TorqueByte.git
cd TorqueByte
```

### Step 2: Install Python Dependencies

```bash
pip install -r requirements.txt
```

Or manually install:
```bash
pip install PyQt5==5.15.7
pip install psycopg2-binary==2.9.3
pip install bcrypt==4.0.1
pip install Pillow==9.3.0
pip install requests==2.28.1
```

### Step 3: Database Setup

1. **Install PostgreSQL** (if not already installed)
2. **Create a database** for TorqueByte:
   ```sql
   CREATE DATABASE torquebyte_db;
   CREATE USER torquebyte_user WITH PASSWORD 'your_password';
   GRANT ALL PRIVILEGES ON DATABASE torquebyte_db TO torquebyte_user;
   ```

### Step 4: Configuration

Create a `config.ini` file in the root directory:

```ini
[database]
name = torquebyte_db
user = torquebyte_user
password = your_password
host = localhost
port = 5432

[security]
master_password = 2510

[application]
version = 1.2.7
build_date = 2025-01-20

[updates]
auto_update = true
github_repo = ketoprofen/Torquebyte-releases
include_prereleases = true
check_interval_minutes = 30
update_server = https://api.github.com/repos/ketoprofen/Torquebyte-releases/releases/latest
backup_before_update = true
backup_dir = backups

[ui]
theme = default
language = it
remember_window_size = true
```

### Step 5: Initialize Database

Run the database initialization:
```bash
python database_config.py
```

This will create all necessary tables and load default configuration.

### Step 6: Run the Application

```bash
python main.py
```

## 🚀 Quick Start

### First Launch Configuration

1. **Start the application**: `python main.py`
2. **Configure database connection**: The app will prompt for database settings if `config.ini` is missing
3. **Create admin user**: Set up the first administrator account
4. **Test connection**: Verify database connectivity

### Basic Usage

1. **Login**: Use your credentials to access the system
2. **Navigate tabs**: Each tab provides different functionality:
   - **Data Entry**: Add new vehicles and work orders
   - **Work Status**: Monitor ongoing operations
   - **Fleet Management**: Manage vehicle fleets
   - **Statistics**: View reports and analytics
   - **Configuration**: Manage users and system settings
   - **Updates**: Check for and install updates
   - **Backup**: Create and restore database backups

## 📋 Features Documentation

### Multi-User Management

The system supports role-based access control with the following roles:
- **Admin**: Full system access and user management
- **User**: Standard operations with limited configuration access
- **Viewer**: Read-only access to data

User management is handled through the `config_tab.py` interface.

### Auto-Update System

TorqueByte includes a sophisticated auto-update mechanism:

- **Automatic checking**: Regular checks for new versions
- **GitHub integration**: Updates from GitHub releases
- **Backup before update**: Automatic backup creation
- **Rollback capability**: Restore previous version if needed
- **GUI integration**: Update management through the Updates tab

#### Update Configuration

Updates are managed through `updates_tab.py` and `auto_updater.py`:

```ini
[updates]
auto_update = true
check_interval_minutes = 30
include_prereleases = false
backup_before_update = true
```

### Photo Management System

Integrated photo storage for vehicles:
- Upload multiple photos per vehicle
- Thumbnail generation and management
- Database storage with metadata
- Integration with existing vehicle records

See `photo_integration_example.py` for implementation details.

### Web Interface

Built-in web server for remote access:
- Real-time work status monitoring
- Mobile-friendly interface  
- Secure authentication
- REST API endpoints

Web components are in `stato_lavorazioni_simple.py` and related files.

### Backup & Restore

Comprehensive backup system via `backup_tab.py`:
- **Automatic scheduling**: Regular backups
- **Manual backups**: On-demand backup creation
- **Full restore**: Complete database restoration
- **Incremental backups**: Save storage space
- **Compression**: Reduce backup file sizes

## 🔧 Development

### Building the Application

Use the build system to create distributable executables:

```bash
# Build standard version
python build.py

# Build installer
python build_installer.py

# Test build system
python build_update_system.py
```

### Project Structure

- **Core modules**: `main.py`, `main_window.py`, `database.py`
- **Database layer**: `db_connection.py`, `database_config.py`
- **UI components**: `base_widgets.py`, `closeable_tab_widget.py`
- **Business logic**: Tab-specific modules (`config_tab.py`, `backup_tab.py`, etc.)
- **Update system**: `auto_updater.py`, `update_manager.py`
- **Build tools**: `build.py`, `build_installer.py`

### Configuration Management

The application uses a dual configuration system:
1. **File-based**: `config.ini` for basic settings
2. **Database-based**: `DatabaseConfig` class for advanced configuration

### Adding New Features

1. **Create new tab module**: Follow existing tab patterns
2. **Add database migrations**: Use `add_groups_migration.py` as reference
3. **Update build system**: Modify `build.py` to include new files
4. **Test integration**: Use provided test scripts

## 🔒 Security

### Database Security

- **Encrypted passwords**: Bcrypt hashing for user passwords
- **SQL injection protection**: Parameterized queries throughout
- **Connection encryption**: SSL support for database connections
- **Access control**: Role-based permissions system

### Update Security

- **Checksum verification**: SHA256 verification for updates
- **Backup before update**: Automatic backup creation
- **Rollback capability**: Safe recovery from failed updates
- **Signature verification**: GitHub release verification

### Configuration Security

- **Master password**: Additional security layer
- **Configuration encryption**: Sensitive settings protection
- **Audit logging**: User action tracking

## 📊 Database Schema

The application creates and manages several key tables:

### Core Tables
- **`users`**: User accounts and authentication
- **`vehicles`**: Vehicle/fleet information
- **`work_orders`**: Work status and operations
- **`fleets`**: Fleet organization

### Configuration Tables  
- **`app_config`**: Application settings
- **`user_preferences`**: User-specific settings
- **`tab_states`**: UI state persistence

### Media Tables
- **`photos`**: Photo storage and metadata
- **`attachments`**: File attachments

### System Tables
- **`audit_log`**: User action logging
- **`backup_history`**: Backup tracking

## 🌐 Web Interface

The integrated web server provides:

### Features
- **Real-time monitoring**: Live work status updates
- **Mobile access**: Responsive design for mobile devices  
- **REST API**: Programmatic access to data
- **Authentication**: Secure login system

### Access
- **Local**: `http://localhost:8080`
- **Network**: `http://[server-ip]:8080`
- **Configuration**: Web server settings in `config.ini`

## 🔄 Update System

### Automatic Updates

The auto-update system provides:
- **GitHub integration**: Updates from GitHub releases
- **Background checking**: Silent update detection
- **User notifications**: Update availability alerts
- **Safe installation**: Backup and rollback capabilities

### Manual Updates

Updates can also be triggered manually:
```bash
# Check for updates
python auto_updater.py --check

# Force update check
python auto_updater.py --force

# Silent update
python auto_updater.py --silent
```

### Update Server

For testing and development, run a local update server:
```bash
python update_server.py
```

Access at `http://localhost:8000` to see available updates.

## 📦 Deployment

### Production Deployment

1. **Build installer**:
   ```bash
   python build_installer.py
   ```

2. **Distribute installer**: Share the generated installer file

3. **Configure production database**: Set up PostgreSQL server

4. **Deploy update server**: Host update infrastructure (optional)

### Docker Deployment (Optional)

Create a `Dockerfile`:
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "main.py"]
```

## 🛠️ Troubleshooting

### Common Issues

**Database Connection Failed**
```
Solution: Check PostgreSQL service and config.ini settings
Command: python db_connection.py
```

**Update Check Failed**
```  
Solution: Verify internet connection and GitHub API access
Check: Network settings and firewall configuration
```

**Import Errors**
```
Solution: Ensure all dependencies are installed
Command: pip install -r requirements.txt
```

**Permission Denied**
```
Solution: Run as administrator or check file permissions
Check: Database directory access rights
```

### Debug Mode

Enable debug mode for troubleshooting:
```bash
python main.py --debug
```

This provides:
- **Console output**: Detailed logging
- **Error traces**: Full exception information
- **SQL queries**: Database operation logging

### Log Files

Check log files for detailed error information:
- **Application logs**: `logs/torquebyte.log`
- **Update logs**: Available in Updates tab
- **Database logs**: PostgreSQL log directory

## 🤝 Contributing

### Development Setup

1. **Fork the repository**
2. **Create feature branch**: `git checkout -b feature/new-feature`
3. **Install dependencies**: `pip install -r requirements.txt`
4. **Run tests**: `python run_tests.py`
5. **Submit pull request**

### Code Standards

- **Python PEP 8**: Follow Python style guidelines
- **Documentation**: Comment complex functions
- **Testing**: Add tests for new features
- **Git commits**: Use descriptive commit messages

### Testing

Run the test suite:
```bash
python run_tests.py
```

Test individual components:
```bash
python test_database.py
python test_updates.py
python test_ui.py
```

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🔗 Links

- **Documentation**: See inline code documentation
- **Updates**: [GitHub Releases](https://github.com/ketoprofen/Torquebyte-releases/releases)
- **Issues**: [GitHub Issues](https://github.com/ketoprofen/TorqueByte/issues)

## 📞 Support

### Getting Help

- **Documentation**: This README and `AUTO_UPDATE_README.md`
- **Code comments**: Extensive inline documentation
- **Test scripts**: Use `build_update_system.py` for diagnostics
- **Configuration**: Check `config.ini` settings

### Reporting Issues

1. **Check existing issues**: Search GitHub issues first
2. **Gather information**: Include version, OS, and error messages  
3. **Provide logs**: Include relevant log files
4. **Steps to reproduce**: Detailed reproduction steps

---

## 🎯 Version Information

**Current Version**: 1.2.7  
**Build Date**: 2025-01-20  
**Python Version**: 3.6+  
**Database**: PostgreSQL 9.6+  
**GUI Framework**: PyQt5  

---

**© 2025 TorqueByte. All rights reserved.**