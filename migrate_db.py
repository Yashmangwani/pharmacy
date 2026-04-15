import sqlite3
from pathlib import Path

# Connect to the database
db_path = Path("instance/pharmacy.db")
if db_path.exists():
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    try:
        # Check if columns already exist
        cursor.execute("PRAGMA table_info(products)")
        columns = cursor.fetchall()
        column_names = [col[1] for col in columns]
        
        print("Current columns in products table:")
        for col in column_names:
            print(f"  - {col}")
        
        # Add salt_composition column if it doesn't exist
        if 'salt_composition' not in column_names:
            print("\nAdding salt_composition column...")
            cursor.execute("ALTER TABLE products ADD COLUMN salt_composition VARCHAR(255)")
            print("✓ salt_composition column added")
        
        # Add discount column if it doesn't exist
        if 'discount' not in column_names:
            print("Adding discount column...")
            cursor.execute("ALTER TABLE products ADD COLUMN discount FLOAT DEFAULT 0")
            print("✓ discount column added")
        
        conn.commit()
        print("\n✓ Database migration completed successfully!")
        
    except Exception as e:
        print(f"✗ Error during migration: {e}")
        conn.rollback()
    finally:
        conn.close()
else:
    print("Database file not found. Running the app will create it automatically.")
