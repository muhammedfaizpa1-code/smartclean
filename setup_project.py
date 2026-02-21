#!/usr/bin/env python
"""
Automated setup script for SmartClean project.
- Installs dependencies
- Sets up the database (MySQL)
- Runs migrations
- Loads demo data
"""
import os
import sys
import subprocess
import platform

def run_command(cmd, shell=False):
    print(f"\n>>> Running: {' '.join(cmd) if isinstance(cmd, list) else cmd}")
    result = subprocess.run(cmd, shell=shell, check=False)
    if result.returncode != 0:
        print(f"\n❌ Command failed: {' '.join(cmd) if isinstance(cmd, list) else cmd}")
        sys.exit(result.returncode)

def install_dependencies():
    print("\n=== Installing Python dependencies ===")
    pip_cmd = [sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt']
    run_command(pip_cmd)

def setup_database():
    print("\n=== Setting up the database (MySQL) ===")
    # Use environment variables or prompt for DB credentials
    db_name = os.environ.get('DB_NAME') or input('Enter DB name [smartclean]: ') or 'smartclean'
    db_user = os.environ.get('DB_USER') or input('Enter DB user [root]: ') or 'root'
    db_pass = os.environ.get('DB_PASS') or input('Enter DB password [empty for none]: ')
    db_host = os.environ.get('DB_HOST') or input('Enter DB host [localhost]: ') or 'localhost'
    db_port = os.environ.get('DB_PORT') or input('Enter DB port [3306]: ') or '3306'

    import MySQLdb
    try:
        conn = MySQLdb.connect(host=db_host, user=db_user, passwd=db_pass, port=int(db_port))
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` DEFAULT CHARACTER SET 'utf8mb4';")
        print(f"Database '{db_name}' is ready.")
        conn.close()
    except Exception as e:
        print(f"❌ Could not create/connect to database: {e}")
        sys.exit(1)

def run_migrations():
    print("\n=== Running makemigrations and migrate ===")
    run_command([sys.executable, 'manage.py', 'makemigrations'])
    run_command([sys.executable, 'manage.py', 'migrate'])

def load_demo_data():
    print("\n=== Loading demo data ===")
    run_command([sys.executable, 'setup_demo_data.py'])

def main():
    print("\nSmartClean Project Setup\n========================")
    install_dependencies()
    setup_database()
    run_migrations()
    load_demo_data()
    print("\n✅ Project setup complete! You can now run the server with:\n\n    python manage.py runserver\n")

if __name__ == '__main__':
    main() 