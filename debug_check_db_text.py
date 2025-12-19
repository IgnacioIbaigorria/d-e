from models.models import init_db, SensorStats
from sqlalchemy.orm import sessionmaker

def check_text():
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Search for the string
    search_term = "%Comparación%"
    results = session.query(SensorStats).filter(SensorStats.explanation.like(search_term)).all()
    
    print(f"Found {len(results)} entries with comparison text.")
    if results:
        print(f"Example: {results[0].explanation}")
        
    # Check if we should clean
    # confirm = input("Clean? (y/n)")
    # if confirm == 'y': ...
    
if __name__ == "__main__":
    check_text()
