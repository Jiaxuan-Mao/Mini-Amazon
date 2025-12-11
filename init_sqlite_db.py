#!/usr/bin/env python3
"""
Initialize SQLite database from create_sqlite.sql
"""
import sqlite3
import os

db_path = 'amazon.db'
sql_file = 'db/create_sqlite.sql'

# Remove existing database
if os.path.exists(db_path):
    os.remove(db_path)
    print(f"Removed existing {db_path}")

# Create new database
conn = sqlite3.connect(db_path)
print(f"Created new database: {db_path}")

# Read and execute SQL file
with open(sql_file, 'r') as f:
    sql_script = f.read()

# Execute SQL script
conn.executescript(sql_script)
conn.commit()
print("Database schema created successfully")

# Close connection
conn.close()
print("Database initialization complete!")
print(f"\nYou can now run: flask run")

