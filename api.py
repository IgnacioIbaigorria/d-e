from fastapi import FastAPI, Depends
from fastapi.responses import FileResponse
from models.models import init_db, SensorStats, Sensor
from sqlalchemy.orm import sessionmaker
import datetime
import uvicorn
import os

from reports.pdf_generator import generate_report
from reports.detailed_report import generate_sensor_report

app = FastAPI()

def get_db():
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()

@app.get("/health-report")
def get_health_report():
    """
    Returns the latest health report for all sensors (Dashboard View).
    """
    session = next(get_db())
    
    # Get latest month per sensor logic
    # Fetch all stats
    all_stats = session.query(SensorStats).all()
    
    # Filter in Python (simpler for this scale) to get max month per sensor
    latest_per_sensor = {}
    for s in all_stats:
        # Check if we have this sensor already
        if s.sensor_id not in latest_per_sensor:
            latest_per_sensor[s.sensor_id] = s
        else:
            # Compare months (String comparison YYYY-MM works)
            if s.month > latest_per_sensor[s.sensor_id].month:
                latest_per_sensor[s.sensor_id] = s
    
    stats = list(latest_per_sensor.values())
    
    # Validation Helper
    def safe_int(x):
        try:
            if isinstance(x, bytes):
                return int.from_bytes(x, "little")
            return int(x)
        except:
            return 0

    result = []
    for s in stats:
        # Check ID type
        clean_id = safe_int(s.sensor_id)
        
        # Get Sensor Name manually if relation failed due to type mismatch
        # or use the relation if it worked.
        name = "Unknown"
        if s.sensor:
            name = s.sensor.nombre
        else:
            # Fallback lookup
            sensor_obj = session.query(Sensor).filter_by(id=clean_id).first()
            if sensor_obj:
                name = sensor_obj.nombre
        
        result.append({
            "sensor_id": clean_id,
            "sensor_name": name,
            "month": s.month,
            "health_score": s.health_score,
            "recommendation": s.recommendation,
            "explanation": s.explanation,
            "metrics": {
                "avg_value": s.avg_value,
                "offline_pct": s.offline_pct,
                "out_of_range_pct": s.out_of_range_pct
            }
        })
    return result

@app.get("/history/{sensor_id}")
def get_sensor_history(sensor_id: int):
    """
    Returns full monthly history for a specific sensor (Yearly View).
    """
    session = next(get_db())
    
    all_stats = session.query(SensorStats).all()
    
    def safe_int(x):
        try:
            if isinstance(x, bytes):
                return int.from_bytes(x, "little")
            return int(x)
        except:
            return 0
            
    result = []
    for s in all_stats:
        if safe_int(s.sensor_id) == sensor_id:
             result.append({
                "month": s.month,
                "health_score": s.health_score,
                "avg_value": s.avg_value,
                "metrics": {
                    "offline_pct": s.offline_pct,
                    "out_of_range_pct": s.out_of_range_pct
                }
            })
            
    # Sort by month
    result.sort(key=lambda x: x['month'])
    return result

@app.get("/analysis/yearly/{sensor_id}")
def get_yearly_analysis(sensor_id: int, year: str = "2025"):
    """
    Returns advanced yearly analysis:
    - Annual Average Temperature/Level
    - Monthly Variations (Delta from Avg)
    - Decision Insights
    """
    session = next(get_db())
    
    # Fetch all stats for this sensor
    # (Reusing safe_int logic manually involves duplicate code, but good for safety if not refactored)
    all_stats = session.query(SensorStats).all()
    
    def safe_int(x):
        try:
            if isinstance(x, bytes):
                return int.from_bytes(x, "little")
            return int(x)
        except:
            return 0
    
    # Filter by sensor and year
    sensor_data = []
    for s in all_stats:
        if safe_int(s.sensor_id) == sensor_id and s.month.startswith(year):
            sensor_data.append(s)
            
    if not sensor_data:
        return {"error": "No data for this sensor/year"}

    # Fetch Sensor Thresholds
    # We need the sensor info to compare
    sensor_obj = session.query(Sensor).filter_by(id=sensor_id).first()
    # Default thresholds if not found/set?
    u_min = sensor_obj.umbral if sensor_obj else 0
    u_max = sensor_obj.umbralMax if sensor_obj else 100
        
    # Calculate Annual Average
    values = [s.avg_value for s in sensor_data]
    yearly_avg = sum(values) / len(values)
    
    analysis = []
    for s in sensor_data:
        delta = s.avg_value - yearly_avg
        pct_var = (delta / yearly_avg) * 100 if yearly_avg != 0 else 0
        
        # Insight logic
        insights = []
        
        # 1. Variance from Year Avg
        if pct_var > 10: insights.append("Consumo/Temp Elevado")
        elif pct_var < -10: insights.append("Bajo Promedio")
        
        # 2. Threshold Analysis (User Request)
        # Check if near or outside limits
        # "Near" defined as within 10% of the range?
        rng = u_max - u_min
        if rng == 0: rng = 1 # avoid div zero
        
        if s.avg_value > u_max:
             insights.append("CRITICO: Supera Máximo")
        elif s.avg_value < u_min:
             insights.append("CRITICO: Debajo Mínimo")
        elif s.avg_value > (u_max - (rng * 0.1)):
             insights.append("Alerta: Cerca del Límite Max")
        elif s.avg_value < (u_min + (rng * 0.1)):
             insights.append("Alerta: Cerca del Límite Min")
             
        insight_text = " | ".join(insights) if insights else "Estable"
        
        analysis.append({
            "month": s.month,
            "avg_value": s.avg_value,
            "variation_from_yearly_avg": delta,
            "variation_pct": pct_var,
            "insight": insight_text,
            "alerts": {
                "offline": s.alert_count_offline,
                "range": s.alert_count_range
            }
        })
        
    return {
        "sensor_id": sensor_id,
        "year": year,
        "yearly_average": yearly_avg,
        "thresholds": {"min": u_min, "max": u_max},
        "monthly_breakdown": sorted(analysis, key=lambda x: x['month'])
    }

from reports.pdf_generator import generate_report

@app.get("/report/pdf")
def download_pdf(month: str = None):
    """
    Downloads the detailed monthly PDF report.
    Optional: month=YYYY-MM (e.g., 2025-11). Defaults to latest.
    """
    # Trigger generation (On-demand)
    generate_report(target_month=month)
    
    file_path = "reports/reporte_mensual_comparativo.pdf"
    if os.path.exists(file_path):
        filename = f"reporte_mensual_{month}.pdf" if month else "reporte_mensual_latest.pdf"
        return FileResponse(file_path, media_type='application/pdf', filename=filename)
    return {"error": "Report not found"}

@app.get("/report/detailed/{sensor_id}")
def download_detailed_report(sensor_id: int):
    try:
        pdf_path = generate_sensor_report(sensor_id)
        if not pdf_path or not os.path.exists(pdf_path):
             return {"error": "Report generation failed or no data"}
        return FileResponse(pdf_path, filename=f"Reporte_Sensor_{sensor_id}.pdf")
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)