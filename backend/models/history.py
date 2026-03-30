import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, Boolean
from db.session import Base

class PricingHistory(Base):
    __tablename__ = "pricing_history"
    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=datetime.datetime.now)
    file_name = Column(String)
    part_name = Column(String)
    material = Column(String)
    surface_treatment = Column(String)
    process = Column(String)
    quantity = Column(Float)
    unit_price = Column(Float)
    total_price = Column(Float)
    weight = Column(String)
    net_weight = Column(String)
    machining_hours = Column(Text)
    notes = Column(Text)
    raw_json = Column(Text)
    archived = Column(Boolean, default=False, nullable=False)
