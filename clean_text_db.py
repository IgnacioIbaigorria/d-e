from models.models import init_db, SensorStats
from sqlalchemy.orm import sessionmaker

def clean_db():
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Text to remove (including potential leading space/punctuation if it was " (Compar...)")
    # In previous logic it was likely appended like " (Comparación vs mes anterior)."
    # Let's try to remove precise substrings.
    
    entries = session.query(SensorStats).filter(SensorStats.explanation.like("%Comparación vs mes anterior%")).all()
    count = 0
    for s in entries:
        original = s.explanation
        # Clean various forms just in case
        cleaned = original.replace(" (Comparación vs mes anterior).", "")
        cleaned = cleaned.replace(" (Comparación vs mes anterior)", "")
        cleaned = cleaned.replace("Comparación vs mes anterior.", "")
        
        if cleaned != original:
            s.explanation = cleaned.strip()
            count += 1
            
    session.commit()
    print(f"Cleaned {count} entries.")

if __name__ == "__main__":
    clean_db()
