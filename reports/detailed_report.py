from fpdf import FPDF
from sqlalchemy.orm import sessionmaker
from models.models import init_db, SensorStats, Sensor, Notification
import pandas as pd
import matplotlib.pyplot as plt
import os
import datetime

class DetailedPDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 14)
        self.cell(0, 10, 'Reporte Detallado de Sensor', 0, 1, 'C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Página {self.page_no()}', 0, 0, 'C')

def generate_sensor_report(sensor_id):
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    # Fetch Sensor Info
    sensor = session.query(Sensor).filter_by(id=sensor_id).first()
    if not sensor:
        print(f"Sensor {sensor_id} not found.")
        return

    # Fetch Stats History (All time)
    stats = session.query(SensorStats).filter_by(sensor_id=sensor_id).order_by(SensorStats.month.desc()).all()
    if not stats:
        print("No stats found for this sensor.")
        return

    # Convert to DataFrame for plotting
    data = []
    for s in stats:
        data.append({
            'month': s.month,
            'avg': s.avg_value,
            'off_pwd': s.offline_pct,
            'out_pct': s.out_of_range_pct,
            'alert_off': s.alert_count_offline,
            'alert_rng': s.alert_count_range
        })
    df = pd.DataFrame(data).sort_values('month')
    
    # Format Dates for Charts
    # If date parsing fails, keep original
    try:
        df['month_lbl'] = pd.to_datetime(df['month']).dt.strftime('%m/%Y')
    except:
        df['month_lbl'] = df['month']

    # Matplotlib Backend Fix (Must be before pyplot import or use)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    # Ensure temp directory
    if not os.path.exists('reports/temp'):
        os.makedirs('reports/temp')

    # Chart 1: Average Temperature (Trend)
    # Re-importing to ensure backend applies if not already loaded globally
    import matplotlib.pyplot as plt
    
    plt.figure(figsize=(10, 4))
    plt.plot(df['month_lbl'], df['avg'], marker='o', label='Promedio Mensual', color='blue')
    if sensor.umbral is not None:
        plt.axhline(y=sensor.umbral, color='r', linestyle='--', label=f'Min ({sensor.umbral})')
    if sensor.umbralMax is not None:
        plt.axhline(y=sensor.umbralMax, color='r', linestyle='--', label=f'Max ({sensor.umbralMax})')
        
    plt.title(f'Tendencia Térmica - {sensor.nombre}')
    plt.xticks(rotation=45)
    plt.tight_layout()
    chart1_path = f'reports/temp/chart_trend_{sensor_id}.png'
    plt.savefig(chart1_path)
    plt.close()

    # Chart 2: Alerts (Bar)
    plt.figure(figsize=(10, 4))
    plt.bar(df['month_lbl'], df['alert_off'], label='Desconexiones', color='salmon')
    plt.bar(df['month_lbl'], df['alert_rng'], bottom=df['alert_off'], label='Fallas Rango', color='orange')
    plt.title('Alertas Críticas por Mes')
    plt.legend()
    plt.xticks(rotation=45)
    plt.tight_layout()
    chart2_path = f'reports/temp/chart_alerts_{sensor_id}.png'
    plt.savefig(chart2_path)
    plt.close()

    # Build PDF
    pdf = DetailedPDF()
    pdf.add_page()
    
    # Section 1: Info
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, f"Sensor: {sensor.nombre} (ID: {sensor.id})", 0, 1)
    pdf.set_font("Arial", '', 10)
    pdf.cell(0, 6, f"Umbrales Configurados: {sensor.umbral:.1f}°C - {sensor.umbralMax:.1f}°C", 0, 1)
    pdf.cell(0, 6, f"Total Meses Registrados: {len(stats)}", 0, 1)
    pdf.ln(5)

    # Section 2: Charts
    pdf.image(chart1_path, x=10, w=190)
    pdf.ln(5)
    pdf.image(chart2_path, x=10, w=190)
    pdf.ln(5)
    
    # Section 3: Detailed Table
    pdf.add_page()
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(0, 10, "Historial Mensual Detallado", 0, 1, 'C')
    pdf.ln(5)
    
    # Helper for robust row printing
    def print_row(pdf, cells, widths, aligns, fill=False):
        # 1. Conservative Page Break Check
        # Estimate max lines based on strict char width
        # FPDF standard font width ~ approx 0.5 * ptsize? No, get_string_width is accurate.
        max_lines_est = 1
        for i, text in enumerate(cells):
            cw = pdf.get_string_width(str(text))
            # Conservative width: cell width - 4mm padding
            w_avail = widths[i] - 4
            if w_avail < 1: w_avail = 1
            lines = (cw / w_avail) // 1 + 1 # Floor div then add 1 -> conservative
            lines += str(text).count('\n')
            if lines > max_lines_est: max_lines_est = lines
            
        est_height = max_lines_est * 5 # 5mm per line
        
        # If not enough space, add page
        # A4 Height 297mm. Bottom margin usually 15-20mm.
        # pdf.get_y() returns current Y.
        if pdf.get_y() + est_height > 270:
            pdf.add_page()
            # Reprint Header if needed? Let's skip for simplicity or pass headers
            # (User didn't explicitly ask for repeated headers on break, but it's nice)
            
        # 2. Render Cells and Track Max Height
        x_start = pdf.get_x()
        y_start = pdf.get_y()
        max_y = y_start
        
        # Pass 1: Print Text
        curr_x = x_start
        for i, text in enumerate(cells):
            w = widths[i]
            align = aligns[i]
            
            # Move to cell start
            pdf.set_xy(curr_x, y_start)
            
            # Print
            # Note: MultiCell with border=0 won't draw box.
            # We assume text fits? If we underestimated page break, FPDF might break here.
            # We hope our estimate was conservative enough.
            if i == 4 or i == 5: # Alert Columns coloring (Hacky index check but effective)
                if isinstance(text, str) and text.isdigit() and int(text) > 0:
                    pdf.set_text_color(200, 0, 0)
                    pdf.set_font("Arial", 'B', 8)
                else: 
                     pdf.set_text_color(0, 0, 0)
                     pdf.set_font("Arial", '', 8)
            else:
                 pdf.set_text_color(0, 0, 0)
                 if fill and i < len(cells): # Header bold
                     pdf.set_font("Arial", 'B', 8)
                 else:
                     pdf.set_font("Arial", '', 8)
                     
            pdf.multi_cell(w, 5, str(text), 0, align, fill)
            
            # Track Y
            if pdf.get_y() > max_y:
                max_y = pdf.get_y()
                
            curr_x += w
            
        # 3. Draw Borders (Rects) covering the Max Height
        row_height = max_y - y_start
        curr_x = x_start
        pdf.set_xy(x_start, y_start)
        
        # Reset font/color for borders
        pdf.set_text_color(0, 0, 0)
        
        for i in range(len(cells)):
            w = widths[i]
            # Draw rect around the space we just used
            pdf.rect(curr_x, y_start, w, row_height)
            curr_x += w
            
        # 4. Move Cursor to next row
        pdf.set_y(y_start + row_height)
        pdf.set_x(x_start) # Reset X margin
        
        # Check alignment after printing (sometimes font sticks)
        pdf.set_font("Arial", '', 8)

    # UPDATED COLUMNS
    # Mes, Prom, %Off, %Rng, AlertOff, AlertRng, Diag, Rec
    w_mes = 18
    w_metric = 11
    w_alert = 14
    w_diag = 45 # Slightly expanded
    w_rec = 55  # Adjusted
    
    widths = [w_mes, w_metric, w_metric, w_metric, w_alert, w_alert, w_diag, w_rec]
    aligns = ['C', 'C', 'C', 'C', 'C', 'C', 'L', 'L']
    
    headers = [
        "Mes", "Prom", "%Off", "%Rng", 
        "Alertas\nOffline", "Alertas\nRango", 
        "Diagnóstico", "Recomendación"
    ]
    
    # Print Header
    pdf.set_fill_color(220, 220, 220)
    pdf.set_font("Arial", 'B', 8)
    
    # Header loop
    print_row(pdf, headers, widths, ['C']*8, fill=True)
    
    pdf.set_font("Arial", '', 8)
    
    for s in stats:
        # Format Month
        try:
            m_obj = datetime.datetime.strptime(s.month, "%Y-%m")
            m_str = m_obj.strftime("%m/%Y")
        except:
            m_str = s.month
            
        diag = s.recommendation if s.recommendation else ""
        rec = s.explanation if s.explanation else ""
        
        row_data = [
            m_str,
            f"{s.avg_value:.1f}",
            f"{s.offline_pct:.1f}%",
            f"{s.out_of_range_pct:.1f}%",
            str(s.alert_count_offline),
            str(s.alert_count_range),
            diag,
            rec
        ]
        
        print_row(pdf, row_data, widths, aligns, fill=False)

    output_file = f"reports/Reporte_Sensor_{sensor_id}.pdf"
    pdf.output(output_file)
    print(f"Report generated: {output_file}")
    return output_file

    output_file = f"reports/Reporte_Sensor_{sensor_id}.pdf"
    pdf.output(output_file)
    print(f"Report generated: {output_file}")
    return output_file 

if __name__ == "__main__":
    # Test with a specific ID
    generate_sensor_report(20)
