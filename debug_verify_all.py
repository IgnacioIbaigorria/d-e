from models.models import init_db, SensorStats, Sensor
from sqlalchemy.orm import sessionmaker
from sqlalchemy import func

def verify_all():
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Count distinct sensors in Stats
    count_sensors_with_stats = session.query(func.count(func.distinct(SensorStats.sensor_id))).scalar()
    
    # Count total rows
    total_stats = session.query(SensorStats).count()
    
    # Get total sensors in DB
    total_sensors_in_db = session.query(Sensor).count()
    
    print("=== GLOBAL STATS VERIFICATION ===")
    print(f"Total Sensors in DB: {total_sensors_in_db}")
    print(f"Sensors with Calculated Stats: {count_sensors_with_stats}")
    print(f"Total Monthly Records Generated: {total_stats}")
    
    print("\n--- Sample Checks (First 5 Sensors with Stats) ---")
    
    # Get List of IDs with stats
    ids = [r[0] for r in session.query(func.distinct(SensorStats.sensor_id)).limit(5).all()]
    
    for s_id in ids:
        s_name = session.query(Sensor.nombre).filter_by(id=s_id).scalar()
        # Get latest stat
        stat = session.query(SensorStats).filter_by(sensor_id=s_id).order_by(SensorStats.month.desc()).first()
        if stat:
             print(f"ID {s_id} ({s_name}): Analyzed Month {stat.month} | Health Score: {stat.health_score}")

if __name__ == "__main__":
    verify_all()
