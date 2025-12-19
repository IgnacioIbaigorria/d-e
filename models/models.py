from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    nombre = Column(String)
    correo = Column(String)
    rol = Column(String)
    
    # Relationship to sensors (Many-to-Many ideally, but for staging we might just store the link table or list)
    # Storing the link table:
    sensor_permissions = relationship("SensorUser", back_populates="user")

class Sensor(Base):
    __tablename__ = 'sensors'
    
    id = Column(Integer, primary_key=True)
    nombre = Column(String)
    tabla = Column(String) # Source table name
    tipo = Column(String) # 'temperatura' or 'combustible'
    estado = Column(Integer) # 0 or 1
    umbral = Column(Float)
    umbralMax = Column(Float)
    codigo_unico = Column(String)
    
    readings = relationship("Reading", back_populates="sensor")
    user_permissions = relationship("SensorUser", back_populates="sensor")

class SensorUser(Base):
    __tablename__ = 'sensor_users'
    
    usuario_id = Column(Integer, ForeignKey('users.id'), primary_key=True)
    sensor_id = Column(Integer, ForeignKey('sensors.id'), primary_key=True)
    
    user = relationship("User", back_populates="sensor_permissions")
    sensor = relationship("Sensor", back_populates="user_permissions")

class Reading(Base):
    __tablename__ = 'readings'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    sensor_id = Column(Integer, ForeignKey('sensors.id'))
    fecha = Column(DateTime)
    valor = Column(Float) # Stores Temperature or Fuel Level
    
    sensor = relationship("Sensor", back_populates="readings")

class SensorStats(Base):
    __tablename__ = 'sensor_stats'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    sensor_id = Column(Integer, ForeignKey('sensors.id'))
    month = Column(String) # YYYY-MM
    avg_value = Column(Float)
    out_of_range_pct = Column(Float)
    offline_pct = Column(Float)
    health_score = Column(Integer) # 0-100
    recommendation = Column(String)
    explanation = Column(String) # Detailed description for App
    alert_count_offline = Column(Integer, default=0)
    alert_count_range = Column(Integer, default=0)
    
    sensor = relationship("Sensor")

class Notification(Base):
    __tablename__ = 'notifications'
    id = Column(Integer, primary_key=True)
    sensor_id = Column(Integer, ForeignKey('sensors.id'))
    usuario_id = Column(Integer)
    mensaje = Column(String)
    fecha = Column(DateTime)
    tipo = Column(String) # 'offline', 'range', 'other'

def init_db(db_path='sqlite:///sensores_data.db'):
    engine = create_engine(db_path)
    Base.metadata.create_all(engine)
    return engine
