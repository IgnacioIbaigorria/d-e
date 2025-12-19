from fpdf import FPDF
from sqlalchemy.orm import sessionmaker
from models.models import init_db, SensorStats, Sensor
import pandas as pd
import matplotlib.pyplot as plt
import os

class PDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.cell(0, 10, 'Reporte Mensual de Sensores', 0, 1, 'C')
        self.ln(10)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', 0, 0, 'C')


def generate_report(target_month=None):
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Fetch Data
    query = session.query(SensorStats).statement
    df = pd.read_sql(query, session.bind)
    
    if df.empty:
        print("No stats data available.")
        return

    # Fetch Sensor Names
    sensors = session.query(Sensor).all()
    sensor_map = {s.id: s.nombre for s in sensors}
    

    # Fix Types for Mapping
    def safe_int(x):
        try:
            if pd.isna(x): return 0
            if isinstance(x, bytes):
                return int.from_bytes(x, "little")
            return int(x)
        except:
            return 0
            
    df['sensor_id'] = df['sensor_id'].apply(safe_int)
    df['sensor_name'] = df['sensor_id'].map(sensor_map).fillna("Unknown")

    # Determine "Current Month" (Latest available in stats or Target)
    if df['month'].empty:
        print("No months found.")
        return
        
    if target_month:
        latest_month_str = target_month
        if latest_month_str not in df['month'].values:
            print(f"Warning: Data for {latest_month_str} not found in database.")
    else:
        latest_month_str = df['month'].max() # "YYYY-MM"
    
    # Calculate Previous Month
    # Convert 'YYYY-MM' to date, subtract 1 month, back to str
    try:
        y, m = map(int, latest_month_str.split('-'))
        dt_current = pd.Timestamp(year=y, month=m, day=1)
        dt_prev = dt_current - pd.DateOffset(months=1)
        prev_month_str = dt_prev.strftime("%Y-%m")
    except Exception as e:
        print(f"Error calculating dates: {e}")
        return
    
    print(f"Generating report for {latest_month_str} (vs {prev_month_str})")
    
    # Filter Dataframes
    df_curr = df[df['month'] == latest_month_str].set_index('sensor_id')
    df_prev = df[df['month'] == prev_month_str].set_index('sensor_id')
    
    # Merge
    # We want rows for all sensors present in Current Month
    merged = df_curr.join(df_prev, lsuffix='_curr', rsuffix='_prev')
    
    # Format Month for Display MM/YYYY
    month_disp = dt_current.strftime("%m/%Y")

    # 1. Create Charts (Global Offline % for current month)
    if not os.path.exists('reports/temp'):
        os.makedirs('reports/temp')
        
    plt.figure(figsize=(10, 6))
    plt.bar(merged['sensor_name_curr'], merged['offline_pct_curr'], color='salmon')
    plt.title(f'Porcentaje de Tiempo Offline ({month_disp})')
    plt.ylabel('% Offline')
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    chart_path = 'reports/temp/offline_chart.png'
    plt.savefig(chart_path)
    plt.close()

    # 2. Build PDF
    pdf = PDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page(orientation='L') # Landscape for more columns
    pdf.set_font("Arial", size=12)
    
    pdf.cell(0, 10, f"Reporte Mensual de Sensores - {month_disp}", 0, 1, 'C')
    pdf.ln(5)
    
    # Table Header
    pdf.set_fill_color(200, 220, 255)
    
    # Define Column Widths
    # ID(12), Name(45), Avg(15), Out(15), Off(15), #Off(12), #Tmp(12), Score(15), Rec(80)
    w_id = 12
    w_name = 45
    w_val = 15
    w_cnt = 12
    w_rec = 80
    
    headers = [
        ("ID", w_id), ("Sensor", w_name), 
        ("Avg", w_val), ("Out%", w_val), ("Off%", w_val),
        ("#Off", w_cnt), ("#Tmp", w_cnt),
        ("Salud", w_val), ("Recomendacion", w_rec)
    ]
    
    pdf.set_font("Arial", 'B', 8)
    for title, w in headers:
        pdf.cell(w, 10, title, 1, 0, 'C', 1)
    pdf.ln()
    
    # Table Rows
    pdf.set_font("Arial", size=8)
    
    for sensor_id, row in merged.iterrows():
        name = str(row['sensor_name_curr'])[:25] 
        
        # Helper to format value
        def fmt(val, is_pct=False):
            if pd.isna(val): return "-"
            suffix = "%" if is_pct else ""
            return f"{val:.1f}{suffix}"

        avg_c = fmt(row['avg_value_curr'])
        out_c = fmt(row['out_of_range_pct_curr'], True)
        off_c = fmt(row['offline_pct_curr'], True)
        
        # Alerts
        # Handle nan/float mismatch by filling na and casting
        a_off = int(row.get('alert_count_offline_curr', 0)) if not pd.isna(row.get('alert_count_offline_curr')) else 0
        a_rng = int(row.get('alert_count_range_curr', 0)) if not pd.isna(row.get('alert_count_range_curr')) else 0
        
        score = row.get('health_score_curr', 100)
        if pd.isna(score): score = 100
        
        rec = row.get('recommendation_curr', "")
        if pd.isna(rec): rec = ""
        
        pdf.cell(w_id, 10, str(int(sensor_id)), 1, 0, 'C')
        pdf.cell(w_name, 10, name, 1)
        pdf.cell(w_val, 10, avg_c, 1, 0, 'C')
        pdf.cell(w_val, 10, out_c, 1, 0, 'C')
        pdf.cell(w_val, 10, off_c, 1, 0, 'C')
        
        # Alert Counts (Highlight if > 0)
        if a_off > 0: pdf.set_text_color(255, 0, 0)
        pdf.cell(w_cnt, 10, str(a_off), 1, 0, 'C')
        pdf.set_text_color(0, 0, 0)
        
        if a_rng > 0: pdf.set_text_color(255, 128, 0)
        pdf.cell(w_cnt, 10, str(a_rng), 1, 0, 'C')
        pdf.set_text_color(0, 0, 0)
        
        pdf.cell(w_val, 10, str(int(score)), 1, 0, 'C')
        pdf.cell(w_rec, 10, str(rec)[:55], 1, 1, 'L')

    pdf.ln(10)
    pdf.image(chart_path, x=10, w=200) # Adjusted width for Landscape
    
    output_path = "reports/reporte_mensual_comparativo.pdf"
    pdf.output(output_path)
    print(f"Report generated: {output_path}")

if __name__ == "__main__":
    generate_report()
