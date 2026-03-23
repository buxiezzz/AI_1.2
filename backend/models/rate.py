from sqlalchemy import Column, Integer, String, Float, DateTime
from db.session import Base
from datetime import datetime

class Material(Base):
    __tablename__ = "lib_materials"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    spec = Column(String)
    unit = Column(String)
    price = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.now)

class MachiningRate(Base):
    __tablename__ = "lib_machining"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    unit = Column(String)
    price = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.now)

class OutsourceRate(Base):
    __tablename__ = "lib_outsource"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    unit = Column(String)
    price = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.now)
