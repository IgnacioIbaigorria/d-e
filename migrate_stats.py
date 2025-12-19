from models.models import init_db
from sqlalchemy import text

def migrate():
    engine = init_db()
    with engine.connect() as conn:
        try:
            conn.execute(text("ALTER TABLE sensor_stats ADD COLUMN alert_count_offline INTEGER DEFAULT 0"))
            conn.execute(text("ALTER TABLE sensor_stats ADD COLUMN alert_count_range INTEGER DEFAULT 0"))
            print("Migration successful: Added columns.")
        except Exception as e:
            print(f"Migration failed (maybe columns exist): {e}")

if __name__ == "__main__":
    migrate()
