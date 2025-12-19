from etl.extract import fetch_json
from models.models import init_db, Sensor
from sqlalchemy.orm import sessionmaker

def test_api():
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Pick a sensor likely to have custom thresholds
    sensor = session.query(Sensor).filter(Sensor.id == 1).first()
    if not sensor:
        sensor = session.query(Sensor).first()
        
    print(f"Testing Sensor: {sensor.nombre} (ID: {sensor.id})")
    print(f"Current DB: {sensor.umbral} - {sensor.umbralMax}")
    
    # Test Name
    print("Fetching by Name...")
    data = fetch_json("getSensorThresholds.php", {"sensorName": sensor.nombre})
    print(f"Response: {data}")
    
    # Test ID
    print("Fetching by ID...")
    data_id = fetch_json("getSensorThresholds.php", {"id": sensor.id})
    print(f"Response (ID): {data_id}")

if __name__ == "__main__":
    test_api()
