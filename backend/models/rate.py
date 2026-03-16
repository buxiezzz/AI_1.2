from sqlalchemy import Column, Integer, String, Float
from db.session import Base

class Material(Base):
    __tablename__ = "lib_materials"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    spec = Column(String)
    unit = Column(String)
    price = Column(Float, default=0.0)

class MachiningRate(Base):
    __tablename__ = "lib_machining"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    unit = Column(String)
    price = Column(Float, default=0.0)

class OutsourceRate(Base):
    __tablename__ = "lib_outsource"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    unit = Column(String)
    price = Column(Float, default=0.0)
