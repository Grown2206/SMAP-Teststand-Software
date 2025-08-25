from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from .database_manager import Base
from datetime import datetime

class Component(Base):
    __tablename__ = "components"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    serial_number = Column(String, unique=True, index=True)
    article_number = Column(String, nullable=True)
    manufacturer = Column(String, nullable=True)
    voltage = Column(String, nullable=True)
    current = Column(String, nullable=True)
    operating_pressure = Column(String, nullable=True)
    lifetime_cycles = Column(Integer, default=0)
    target_lifetime_cycles = Column(Integer, nullable=True)
    
    test_runs = relationship("TestRun", back_populates="component")

class TestRun(Base):
    __tablename__ = "test_runs"
    id = Column(Integer, primary_key=True, index=True)
    component_id = Column(Integer, ForeignKey("components.id"))
    total_cycles = Column(Integer)
    channel_config = Column(String, nullable=True)
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    status = Column(String, default="CREATED")
    current_cycle = Column(Integer, default=0)
    
    component = relationship("Component", back_populates="test_runs")
    cycle_data = relationship("TestCycleData", back_populates="test_run", cascade="all, delete-orphan")
    anomalies = relationship("Anomaly", back_populates="test_run", cascade="all, delete-orphan")
    force_data = relationship("ForceData", back_populates="test_run", cascade="all, delete-orphan")

class TestCycleData(Base):
    __tablename__ = "cycle_data"
    id = Column(Integer, primary_key=True, index=True)
    test_run_id = Column(Integer, ForeignKey("test_runs.id"))
    cycle_number = Column(Integer)
    channel_index = Column(Integer, default=0)
    measured_time_high_ms = Column(Float, nullable=True)
    measured_time_low_ms = Column(Float, nullable=True)
    measured_reaction_time_ms = Column(Float, nullable=True)
    
    test_run = relationship("TestRun", back_populates="cycle_data")
    anomaly = relationship("Anomaly", uselist=False, back_populates="cycle_data_ref", cascade="all, delete-orphan")

class Anomaly(Base):
    __tablename__ = "anomalies"
    id = Column(Integer, primary_key=True, index=True)
    test_run_id = Column(Integer, ForeignKey("test_runs.id"))
    cycle_data_id = Column(Integer, ForeignKey("cycle_data.id"))
    rule_violated = Column(String)
    details = Column(Text)
    
    test_run = relationship("TestRun", back_populates="anomalies")
    cycle_data_ref = relationship("TestCycleData", back_populates="anomaly")

class ForceData(Base):
    __tablename__ = "force_data"
    id = Column(Integer, primary_key=True, index=True)
    test_run_id = Column(Integer, ForeignKey("test_runs.id"))
    timestamp = Column(DateTime, default=datetime.utcnow)
    force_value = Column(Float)
    unit = Column(String)
    
    test_run = relationship("TestRun", back_populates="force_data")

class TestTemplate(Base):
    __tablename__ = "test_templates"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    total_cycles = Column(Integer)
    channel_config = Column(String, nullable=True)

class ForceTemplate(Base):
    __tablename__ = "force_templates"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    duration_sec = Column(Integer)
    interval_ms = Column(Integer)
    high_threshold = Column(Float, nullable=True)
    low_threshold = Column(Float, nullable=True)
