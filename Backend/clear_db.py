import psycopg2
from psycopg2 import sql
import os

# Read database URL from environment variable
DATABASE_URL = os.environ.get('DATABASE_URL')

if not DATABASE_URL:
    print("Error: DATABASE_URL environment variable is not set")
    exit(1)

try:
    # Parse the database URL
    # Remove the '+psycopg2' part if present
    db_url = DATABASE_URL.replace('postgresql+psycopg2://', 'postgresql://')
    
    # Connect to the database
    conn = psycopg2.connect(db_url)
    conn.autocommit = True  # Enable autocommit for TRUNCATE
    cursor = conn.cursor()
    
    # Option 1: TRUNCATE (faster, resets auto-increment)
    print("Clearing invoices table using TRUNCATE...")
    cursor.execute("TRUNCATE TABLE invoices;")
    print("✓ Invoices table cleared successfully using TRUNCATE")
    
    # Option 2: DELETE (slower, doesn't reset auto-increment)
    # Uncomment below if you prefer DELETE instead of TRUNCATE
    # print("Clearing invoices table using DELETE...")
    # cursor.execute("DELETE FROM invoices;")
    # print("✓ Invoices table cleared successfully using DELETE")
    
    # Close the connection
    cursor.close()
    conn.close()
    
except psycopg2.Error as e:
    print(f"Error connecting to PostgreSQL: {e}")