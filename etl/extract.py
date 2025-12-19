import requests
import datetime
from sqlalchemy.orm import sessionmaker
from models.models import init_db, User, Sensor, SensorUser, Reading, Notification

API_BASE = "https://servicoldingenieria.com/api"



def fetch_json(endpoint, params=None):
    try:
        url = f"{API_BASE}/{endpoint}"
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        # Handle wrapping if present (e.g. {"status": "ok", "data": [...]})
        if isinstance(data, dict):
            # Try common wrapper keys
            for key in ['data', 'users', 'sensors', 'readings', 'items']:
                if key in data and isinstance(data[key], list):
                    return data[key]
            
            # If no list found in dict, it might be an error message or single object?
            # Return IT AS IS. The caller handles parsing.
            return data 
            
        return data 
            
        return data
    except Exception as e:
        print(f"Error fetching {endpoint}: {e}")
        return None

def sync_users(session):
    print("Syncing Users...")
    data = fetch_json("listarUsuarios.php")
    if not data: return
    if not isinstance(data, list): return
    
    # Check structure of response. Assuming list of dicts.
    # If API returns { "status": "success", "data": [...] }, adjust accordingly.
    # Based on prompt, assume list.
    
    for item in data:
        # Map fields. 
        # API: id, nombre, correo, rol (based on description)
        user = session.query(User).filter_by(id=item.get('id')).first()
        if not user:
            user = User(id=item.get('id'))
            session.add(user)
        
        user.nombre = item.get('nombre')
        user.correo = item.get('correo')
        user.rol = item.get('rol')
    session.commit()

def sync_sensors(session):
    print("Syncing Sensors...")
    data = fetch_json("listarSensores.php")
    if not data: return
    if not isinstance(data, list): return

    for item in data:
        sensor = session.query(Sensor).filter_by(id=item.get('id')).first()
        if not sensor:
            sensor = Sensor(id=item.get('id'))
            session.add(sensor)
            
        sensor.nombre = item.get('nombre')
        sensor.tabla = item.get('tabla')
        sensor.tipo = item.get('tipo', 'temperatura') # Default?
        sensor.estado = int(item.get('estado', 1))
        sensor.umbral = float(item.get('umbral', 0))
        sensor.umbralMax = float(item.get('umbralMax', 100))
        sensor.codigo_unico = item.get('codigo_unico')
    session.commit()


def sync_permissions(session):
    print("Syncing Permissions...")
    users = session.query(User).all()
    for user in users:
        data = fetch_json("sensoresUsuarioById.php", {"usuario_id": user.id})
        if not data: continue
        if not isinstance(data, list): continue
        
        # Assuming data is list of sensors assigned to user
        for item in data:
            sensor_id = item.get('id')
            if not sensor_id: continue
            
            perm = session.query(SensorUser).filter_by(usuario_id=user.id, sensor_id=sensor_id).first()
            if not perm:
                perm = SensorUser(usuario_id=user.id, sensor_id=sensor_id)
                session.add(perm)
    session.commit()


def sync_readings(session, days=30):
    print("Syncing Readings...")
    sensors = session.query(Sensor).all()
    
    end_date = datetime.datetime.now()
    start_date = end_date - datetime.timedelta(days=days)
    
    str_start = start_date.strftime("%Y-%m-%d %H:%M")
    str_end = end_date.strftime("%Y-%m-%d %H:%M")


    total_sensors = len(sensors)
    print(f"DEBUG: Found {total_sensors} sensors to process.")

    for i, sensor in enumerate(sensors, 1):
        # Prompt said param is 'sensorName' but typically IDs are safer. 
        # Using sensorName as requested.
        print(f"[{i}/{total_sensors}] Fetching history for sensor: {sensor.nombre}...")
        
        params = {
            "sensorName": sensor.nombre, # or sensor.tabla? Using nombre as per prompt.
            "startDate": str_start,
            "endDate": str_end
        }
        data = fetch_json("getSensorDetails.php", params)
        if not data: 
            print("   -> No data returned.")
            continue
        

        # Optimization: fast duplicate check
        # Load existing dates for this sensor into a set
        existing_logs = session.query(Reading.fecha).filter_by(sensor_id=sensor.id).all()
        existing_dates = {row[0] for row in existing_logs}
        
        # Expected format: list of readings
        count = 0
        new_objects = []
        
        for item in data:
            # item keys: fecha_actual, Temperatura OR nivel_combustible
            fecha_str = item.get('fecha_actual')
            if not fecha_str: continue
            
            fecha = datetime.datetime.strptime(fecha_str, "%Y-%m-%d %H:%M:%S")
            
            if fecha in existing_dates:
                continue
            
            # Determine value
            val = None
            if 'Temperatura' in item:
                val = float(item['Temperatura'])
            elif 'nivel_combustible' in item:
                val = float(item['nivel_combustible'])
            
            if val is not None:
                r = Reading(sensor_id=sensor.id, fecha=fecha, valor=val)
                new_objects.append(r)
                existing_dates.add(fecha) # prevent dupes within the same batch
                count += 1
        
        if new_objects:
            session.bulk_save_objects(new_objects)
            print(f"   -> Added {count} new readings.")
        else:
            print("   -> No new readings.")
            
        session.commit()

def sync_notifications(session, limit=1000):
    print("Syncing Notifications...")
    users = session.query(User).all()
    
    # Notifications are per user, but often duplicated for the same event if multiple users are assigned.
    # Logic: Fetch for all users, but deduplicate by Notification ID.
    
    existing_ids = {r[0] for r in session.query(Notification.id).all()}
    count = 0
    
    for user in users:
        # User explicitly mentioned "se puede enviar limit como parametro"
        params = {"user_id": user.id, "limit": limit}
        data = fetch_json("getUserNotifications.php", params)
        
        if not data: continue
        
        new_objects = []
        for item in data:
            nid = int(item.get('id', 0))
            if nid in existing_ids: continue
            
            msg = item.get('mensaje', '')
            fecha_str = item.get('fecha')
            sensor_id = item.get('sensor_id')
            
            # Classification
            ntype = 'other'
            low_msg = msg.lower()
            if 'fuera de línea' in low_msg or 'offline' in low_msg:
                ntype = 'offline'
            elif 'temperatura' in low_msg or 'rango' in low_msg:
                ntype = 'range'
                
            n = Notification(
                id=nid,
                sensor_id=sensor_id,
                usuario_id=user.id,
                mensaje=msg,
                fecha=datetime.datetime.strptime(fecha_str, "%Y-%m-%d %H:%M:%S") if fecha_str else None,
                tipo=ntype
            )
            new_objects.append(n)
            existing_ids.add(nid)
            count += 1
            
        if new_objects:
             session.bulk_save_objects(new_objects)
             
    session.commit()
    print(f"   -> Added {count} new notifications.")

def sync_thresholds(session):
    print("Syncing Thresholds...")
    sensors = session.query(Sensor).all()
    count = 0
    for sensor in sensors:
        # endpoint: getSensorThresholds.php?sensorName=...
        # Result expected: {"umbral": X, "umbralMax": Y} or [{"umbral":...}]
        data = fetch_json("getSensorThresholds.php", {"sensorName": sensor.nombre})
        
        if not data:
            # Try with ID if Name failed? User said "sensorName" OR "id".
            # Let's try ID as fallback if data is None
            data = fetch_json("getSensorThresholds.php", {"id": sensor.id})
            
        if not data: continue
        
        # DEBUG
        # print(f"DEBUG {sensor.nombre}: Type {type(data)} Content {data}")
        
        # Data might be a list [ { ... } ] or dict { ... }
        if isinstance(data, list):
            if len(data) == 0: continue
            item = data[0]
        else:
            item = data
            
        if not isinstance(item, dict):
            print(f"   Skipping {sensor.nombre}: Expected dict, got {type(item)}")
            continue
            
        # Update
        try:
            u_min = float(item.get('umbral', 0))
            # Try 'umbralMax' (camel) or 'umbral_max' (snake)
            val_max = item.get('umbralMax')
            if val_max is None:
                val_max = item.get('umbral_max')
            if val_max is None:
                val_max = 100
                
            u_max = float(val_max)
            
            # Only update if different to avoid noise? Or just overwrite.
            sensor.umbral = u_min
            sensor.umbralMax = u_max
            count += 1
        except Exception as e:
            print(f"   Error parsing thresholds for {sensor.nombre}: {e}")
            
    session.commit()
    print(f"   -> Updated thresholds for {count} sensors.")

if __name__ == "__main__":
    engine = init_db()
    Session = sessionmaker(bind=engine)
    session = Session()
    
    sync_users(session)
    sync_sensors(session)
    sync_permissions(session)
    sync_thresholds(session) # New Step
    
    sync_notifications(session, limit=2000) # Fetch ample history
    
    # Yearly Backfill: Fetch last 365 days to ensure full history for analysis
    # Future/Cron runs can reduce this to 30 or 7.
    sync_readings(session, days=365)
    
    print("ETL Extraction Complete.")
