import sqlite3
from models.models import init_db

def fix():
    db_path = 'sensores_data.db'
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Check tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    print(f"Tables before drop: {tables}")
    
    # Drop
    cursor.execute("DROP TABLE IF EXISTS sensor_stats")
    conn.commit()
    print("Dropped sensor_stats.")
    
    conn.close()
    
    # Recreate
    print("Re-initializing DB (creating missing tables)...")
    init_db()
    
    # Verify
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(sensor_stats)")
    columns = [row[1] for row in cursor.fetchall()]
    print(f"Columns in sensor_stats: {columns}")
    
    if 'health_score' in columns:
        print("SUCCESS: health_score column exists.")
    else:
        print("FAILURE: health_score missing.")
    conn.close()

if __name__ == "__main__":
    fix()
