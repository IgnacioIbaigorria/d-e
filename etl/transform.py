import pandas as pd
from sqlalchemy.orm import sessionmaker
from sqlalchemy import and_
from models.models import init_db, Sensor, Reading, SensorStats, Notification
from datetime import timedelta

def calculate_metrics():
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    print("Loading data for transformation...")
    # Load data into Pandas
    query = session.query(Reading).statement
    df = pd.read_sql(query, session.bind)
    
    if df.empty:
        print("No readings found.")
        return

    # Ensure valid inputs
    df['fecha'] = pd.to_datetime(df['fecha'])
    
    # Get Sensors for thresholds
    sensors = session.query(Sensor).all()
    sensor_map = {s.id: s for s in sensors}

    # Group by Sensor and Month
    df['month'] = df['fecha'].dt.to_period('M')
    
    grouped = df.groupby(['sensor_id', 'month'])
    
    print("Calculating metrics...")
    stats_entries = []
    
    for (sensor_id, month), group in grouped:
        sensor = sensor_map.get(sensor_id)
        if not sensor: continue
        
        # FIX: Cast to native int for SQLAlchemy (Pandas uses numpy.int64)
        sensor_id = int(sensor_id)
        
        # 1. Average Value
        avg_val = group['valor'].mean()
        
        # 2. Out of Range %
        # umbral (min), umbralMax (max)
        out_of_range = group[
            (group['valor'] < sensor.umbral) | 
            (group['valor'] > sensor.umbralMax)
        ]
        out_of_range_pct = (len(out_of_range) / len(group)) * 100
        
        # 3. Offline % 
        group_sorted = group.sort_values('fecha')
        group_sorted['diff'] = group_sorted['fecha'].diff()
        
        total_time_seconds = 30 * 24 * 3600 # Approx month seconds
        gaps = group_sorted['diff'].dt.total_seconds()
        offline_time = gaps[gaps > 900].sum()
        
        if pd.isna(offline_time): offline_time = 0
        offline_pct = (offline_time / total_time_seconds) * 100
        
        # 4. EXPLICIT NOTIFICATION ANALYTICS (NEW)
        # Query notifications for this sensor and month
        month_start = month.start_time
        month_end = month.end_time
        
        alerts = session.query(Notification).filter(
            and_(
                Notification.sensor_id == sensor_id,
                Notification.fecha >= month_start,
                Notification.fecha <= month_end
            )
        ).all()
        
        if sensor_id == 20: 
            with open("debug_transform_log.txt", "a") as f:
                f.write(f"DEBUG: Sensor 20 | Month {month} | Range {month_start}-{month_end} | Found {len(alerts)} alerts\n")
                if len(alerts) > 0: f.write(f"   -> Sample: {alerts[0].fecha} - {alerts[0].tipo}\n")
            
        count_offline = sum(1 for n in alerts if n.tipo == 'offline')
        count_range = sum(1 for n in alerts if n.tipo == 'range')
        
        # 5. Business Intelligence: Health Score & Recommendation
        # Rules Engine
        score = 100
        issues = []
        
        # Penalty Logic
        if offline_pct > 0:
            deduction = offline_pct * 1.5
            score -= deduction
        
        # Heavy penalty for explicit offline ALERTS (confirmed incidents)
        if count_offline > 0:
            score -= (count_offline * 2) # -2 points per confirmed alert
        
        if out_of_range_pct > 0:
            deduction = out_of_range_pct * 3 
            score -= deduction
            
        score = int(max(0, min(100, score)))
        
        # Recommendation Generation
        if count_offline > 5:
            issues.append({
                "title": "Fallas Críticas de Red",
                "detail": f"Se registraron {count_offline} alertas de desconexión. La conectividad es inestable."
            })
        elif offline_pct > 15:
            issues.append({
                "title": "Baja Disponibilidad",
                "detail": f"El sensor estuvo offline {offline_pct:.1f}% del tiempo."
            })
            
        if count_range > 10:
             issues.append({
                "title": "Control de Temperatura Deficiente",
                "detail": f"Se generaron {count_range} alertas de temperatura fuera de rango."
            })
        elif out_of_range_pct > 10:
             issues.append({
                "title": "Falla Crítica de Equipo",
                "detail": f"El {out_of_range_pct:.1f}% de lecturas fuera de rango."
             })

        # Final Text Selection
        if not issues:
            if score < 90:
                rec_title = "Rendimiento Degradado"
                rec_detail = "Puntaje bajo sin alertas críticas. Revise historial."
            else:
                rec_title = "Operando Normalmente"
                rec_detail = "Parámetros óptimos."
        else:
            rec_title = issues[0]['title']
            rec_detail = issues[0]['detail']
            if len(issues) > 1:
                rec_detail += f" Además: {issues[1]['title']}."

        # Save to Stats Object
        stats_entries.append(SensorStats(
            sensor_id=sensor_id,
            month=str(month),
            avg_value=avg_val,
            out_of_range_pct=out_of_range_pct,
            offline_pct=offline_pct,
            health_score=score,
            recommendation=rec_title,
            explanation=rec_detail,
            alert_count_offline=count_offline,
            alert_count_range=count_range
        ))
        
    session.query(SensorStats).delete()
    session.bulk_save_objects(stats_entries)
    session.commit()
    print("Transformation Complete. Stats saved.")

if __name__ == "__main__":
    calculate_metrics()
