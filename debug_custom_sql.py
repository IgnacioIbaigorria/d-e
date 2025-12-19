from models.models import init_db
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

def test_sql():
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()

    # Query to calculate % out of range manually
    sql = text("""
        SELECT 
            s.id,
            s.nombre,
            strftime('%Y-%m', r.fecha) as mes,
            COUNT(*) as total_lecturas,
            SUM(CASE WHEN r.valor < s.umbral OR r.valor > s.umbralMax THEN 1 ELSE 0 END) as fuera_rango,
            ROUND((CAST(SUM(CASE WHEN r.valor < s.umbral OR r.valor > s.umbralMax THEN 1 ELSE 0 END) AS FLOAT) / COUNT(*)) * 100, 1) as porcentaje_real
        FROM readings r
        JOIN sensors s ON r.sensor_id = s.id
        GROUP BY s.id, mes
        ORDER BY s.id, mes DESC
        LIMIT 10
    """)
    
    result = session.execute(sql)
    
    print(f"{'ID':<4} | {'SENSOR':<15} | {'MES':<7} | {'TOT':<5} | {'OUT':<5} | {'% PCT'}")
    print("-" * 60)
    for row in result:
        print(f"{row[0]:<4} | {row[1][:15]:<15} | {row[2]:<7} | {row[3]:<5} | {row[4]:<5} | {row[5]}%")

if __name__ == "__main__":
    test_sql()
