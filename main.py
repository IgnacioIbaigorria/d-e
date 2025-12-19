import sys
from models.models import init_db
from sqlalchemy.orm import sessionmaker
from etl.extract import sync_users, sync_sensors, sync_permissions, sync_readings
from etl.transform import calculate_metrics
from reports.pdf_generator import generate_report

def main():
    print("Starting Data Engineering Pipeline...")
    
    # 1. Initialize DB
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        # 2. Extract (ETL)
        # Note: sync_readings default pulls last 30 days. 
        # For initial run you might want to increase this.
        sync_users(session)
        sync_sensors(session)
        sync_permissions(session)
        sync_readings(session, days=30) 
        
        # 3. Transform
        calculate_metrics()
        
        # 4. Report
        generate_report()
        
        print("Pipeline finished successfully.")
        
    except Exception as e:
        print(f"Pipeline failed: {e}")
    finally:
        session.close()

if __name__ == "__main__":
    main()
