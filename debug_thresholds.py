from models.models import init_db, Sensor
from sqlalchemy.orm import sessionmaker

def check_thresholds():
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    sensors = session.query(Sensor).all()
    print(f"Checking {len(sensors)} sensors:")
    for s in sensors: 
        if s.id == 20 or s.nombre == 'El Nono' or s.id == 1:
            print(f"ID: {s.id} | Name: {s.nombre} | Min: {s.umbral} | Max: {s.umbralMax}")

if __name__ == "__main__":
    check_thresholds()
