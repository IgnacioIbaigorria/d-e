from models.models import init_db, SensorStats, Sensor
from sqlalchemy.orm import sessionmaker

def check_stats():
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Check Sensor 20
    s_id = 20
    sensor = session.query(Sensor).filter_by(id=s_id).first()
    if not sensor:
        print("Sensor 20 not found.")
        return
        
    print(f"Sensor: {sensor.nombre} | ID: {sensor.id}")
    print(f"Current Thresholds: {sensor.umbral} to {sensor.umbralMax}")
    
    stats = session.query(SensorStats).filter_by(sensor_id=s_id).order_by(SensorStats.month.desc()).all()
    
    print(f"\nFound {len(stats)} monthly records.")
    for s in stats[:5]:
        print(f"Month: {s.month} | Avg: {s.avg_value:.1f} | OutRange%: {s.out_of_range_pct:.1f}% | Health: {s.health_score}")

if __name__ == "__main__":
    check_stats()
