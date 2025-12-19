from models.models import init_db
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

def run_query():
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # SQL Query to prove synchronization
    # We join Sensors (with current thresholds) vs Stats (with calculated %)
    sql = text("""
        SELECT 
            s.id, 
            s.nombre, 
            s.umbral, 
            s.umbralMax, 
            st.month, 
            st.avg_value, 
            st.out_of_range_pct
        FROM sensors s
        JOIN sensor_stats st ON s.id = st.sensor_id
        WHERE st.month = '2025-12' OR st.month = '2025-11'
        ORDER BY s.id ASC
    """)
    
    result = session.execute(sql)
    
    print(f"{'ID':<4} | {'SENSOR':<20} | {'MIN':<6} | {'MAX':<6} | {'MES':<7} | {'AVG':<6} | {'% OUT':<6}")
    print("-" * 75)
    
    for row in result:
        # row is a tuple (id, nombre, umbral, umbralMax, month, avg, out_pct)
        # Handle tuple access by index or name depending on driver, SQLAlchemy returns RowProxy
        s_id, nombre, min_t, max_t, mes, avg, out_pct = row
        
        # Formatting
        name_short = (nombre[:18] + '..') if len(nombre) > 18 else nombre
        
        print(f"{s_id:<4} | {name_short:<20} | {min_t:<6.1f} | {max_t:<6.1f} | {mes:<7} | {avg:<6.1f} | {out_pct:<6.1f}")

if __name__ == "__main__":
    run_query()
