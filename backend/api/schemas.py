from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import List, Optional, Tuple, Dict, Any
from enum import Enum

model_config = ConfigDict(from_attributes=True, arbitrary_types_allowed=True, use_enum_values=True)

# --- Enums für Konfigurationen ---
class MeasurementType(str, Enum):
    CYCLE_TIME = "CYCLE_TIME"
    REACTION_TIME = "REACTION_TIME"

# --- Schemas für Statistiken & Live-Daten ---
class ChannelStatisticsSet(BaseModel):
    high: Dict[str, Any]
    low: Dict[str, Any]

class ChannelStatistics(BaseModel):
    channel_index: int
    high: Optional[Dict[str, Any]] = None
    low: Optional[Dict[str, Any]] = None
    reaction: Optional[Dict[str, Any]] = None # NEU

class RecentCycleDataPoint(BaseModel):
    cycle_number: int
    channel_index: int
    high: Optional[float] = None
    low: Optional[float] = None
    reaction: Optional[float] = None # NEU

class TestRunStatus(BaseModel):
    id: int; status: str; current_cycle: int; total_cycles: int
    recent_cycle_data: List[RecentCycleDataPoint]

# --- Schemas für Kraftmessung ---
class ForceDataPoint(BaseModel):
    success: bool
    value: float
    unit: str
    raw: str

class ForceTemplateBase(BaseModel):
    name: str
    duration_sec: int
    interval_ms: int
    high_threshold: Optional[float] = None
    low_threshold: Optional[float] = None

class ForceTemplateCreate(ForceTemplateBase):
    pass

class ForceTemplate(ForceTemplateBase):
    id: int
    model_config = model_config

# --- Andere Schemas ---
class IOStatus(BaseModel): pin: int; type: str; state: int

class ChannelConfig(BaseModel):
    measurement_type: MeasurementType = MeasurementType.CYCLE_TIME
    actuator_pin: int
    sensor_pin: int
    # Für CYCLE_TIME
    time_high_ms: Optional[int] = 50
    time_low_ms: Optional[int] = 50
    # Für REACTION_TIME
    actuator_start_state: Optional[int] = 1 # 1 für HIGH, 0 für LOW
    sensor_target_state: Optional[int] = 1  # 1 für HIGH, 0 für LOW
    timeout_ms: Optional[int] = 1000
    
    wait_ms: int = 0
    upper_threshold_high: Optional[float] = None

class IOPair(BaseModel): actuator_pin: int; sensor_pin: int
class ArduinoConfig(BaseModel): port: str; baudrate: int; io_pairs: List[IOPair]
class ForceGaugeConfig(BaseModel): port: str; baudrate: int;

class HardwareSettings(BaseModel): 
    mode: str
    arduino_config: Optional[ArduinoConfig] = None
    force_gauge_config: Optional[ForceGaugeConfig] = None

class Settings(BaseModel): ANOMALY_UPPER_THRESHOLD_MS: float; ANOMALY_MIN_CYCLES_FOR_STATS: int; ANOMALY_STD_DEV_FACTOR: float
class ComponentBase(BaseModel): name: str; serial_number: str; article_number: Optional[str] = None; manufacturer: Optional[str] = None; voltage: Optional[str] = None; current: Optional[str] = None; operating_pressure: Optional[str] = None; target_lifetime_cycles: Optional[int] = None
class ComponentCreate(ComponentBase): pass
class Component(ComponentBase): id: int; lifetime_cycles: int; model_config = model_config
class ComponentDetails(Component): remaining_cycles: Optional[int] = None; lifetime_progress_percent: Optional[float] = None
class TestTemplateBase(BaseModel): name: str; total_cycles: int; channel_config: List[ChannelConfig]
class TestTemplateCreate(TestTemplateBase): pass
class TestTemplate(TestTemplateBase): id: int; model_config = model_config
class TestRunBase(BaseModel): component_id: int; total_cycles: int; channel_config: List[ChannelConfig]
class TestRunCreate(TestRunBase): pass
class TestRun(TestRunBase): id: int; start_time: Optional[datetime] = None; end_time: Optional[datetime] = None; status: str; current_cycle: Optional[int] = 0; component: Component; model_config = model_config

class TestCycleDataBase(BaseModel):
    cycle_number: int
    channel_index: int
    measured_time_high_ms: Optional[float] = None
    measured_time_low_ms: Optional[float] = None
    measured_reaction_time_ms: Optional[float] = None # NEU

class TestCycleData(TestCycleDataBase): 
    id: int
    test_run_id: int
    model_config = model_config

class Anomaly(BaseModel):
    id: int
    test_run_id: int
    cycle_data_id: int
    rule_violated: str
    details: str
    cycle_data_ref: TestCycleData
    model_config = model_config

class HardwareDeviceStatus(BaseModel): name: str; status: str
