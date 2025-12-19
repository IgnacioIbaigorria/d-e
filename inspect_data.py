from models.models import init_db, Notification
from sqlalchemy.orm import sessionmaker

def inspect_notifications():
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Get a sample
    n = session.query(Notification).first()
    if n:
        print(f"ID: {n.id} (Type: {type(n.id)})")
        print(f"Sensor ID: {n.sensor_id} (Type: {type(n.sensor_id)})")
        print(f"Message: {n.mensaje}")
        print(f"Date: {n.fecha} (Type: {type(n.fecha)})")
        print(f"Type: {n.tipo}")
    count_20 = session.query(Notification).filter_by(sensor_id=20).count()
    print(f"Notifications for Sensor 20: {count_20}")
    
    count_all = session.query(Notification).count()
    print(f"Total Notifications: {count_all}")

if __name__ == "__main__":
    inspect_notifications()
