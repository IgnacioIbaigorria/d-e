from models.models import init_db, Notification, SensorStats
from sqlalchemy.orm import sessionmaker

def check_data():
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    count = session.query(Notification).count()
    print(f"Total Notifications in DB: {count}")
    
    if count > 0:
        last = session.query(Notification).order_by(Notification.fecha.desc()).first()
        print(f"Latest Notification: {last.fecha} | Sensor: {last.sensor_id} | Type: {last.tipo}")
        
    # Check Stats
    stats = session.query(SensorStats).filter(SensorStats.alert_count_offline > 0).count()
    print(f"Stats entries with offline alerts > 0: {stats}")
    
    stats_all = session.query(SensorStats).count()
    print(f"Total Stats entries: {stats_all}")

if __name__ == "__main__":
    check_data()
