from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
import json
import random
import asyncio

import global_settings
from backend.database.database_manager import get_db
from backend.database import models
from . import schemas
from backend.test_control import test_runner
from backend.services import report_service
from backend.analysis import data_processor, statistics_calculator
from backend.hardware_interface.hardware_manager import HW_MANAGER
from backend.hardware_interface.arduino_handler import arduino_handler

api_router = APIRouter()

# Einfacher In-Memory-Status für die Simulation des Digitalen Zwillings
SIMULATED_IO_STATE = {}

# --- Kraftmessungs-Endpunkte ---
@api_router.post("/force-measurement/start/{test_run_id}")
async def start_force_measurement(test_run_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    if FORCE_MEASUREMENT_STATE["is_running"]:
        raise HTTPException(status_code=400, detail="Eine Kraftmessung läuft bereits.")
    
    FORCE_MEASUREMENT_STATE["is_running"] = True
    FORCE_MEASUREMENT_STATE["test_run_id"] = test_run_id
    background_tasks.add_task(_collect_force_data, db, test_run_id)
    
    return {"message": "Kraftmessung gestartet."}

@api_router.post("/force-measurement/stop")
async def stop_force_measurement():
    if not FORCE_MEASUREMENT_STATE["is_running"]:
        raise HTTPException(status_code=400, detail="Keine Kraftmessung aktiv.")
    
    FORCE_MEASUREMENT_STATE["is_running"] = False
    FORCE_MEASUREMENT_STATE["test_run_id"] = None
    return {"message": "Kraftmessung gestoppt."}

@api_router.get("/force-measurement/live-data", response_model=schemas.ForceDataPoint)
async def get_live_force_data():
    if not FORCE_MEASUREMENT_STATE["is_running"]:
        # Im Sim-Modus trotzdem einen Wert liefern für die UI
        if HW_MANAGER.config.get("HARDWARE_SETTINGS", {}).get("mode") == "simulated":
             force_gauge = HW_MANAGER.get_device("force_gauge")
             return force_gauge.read_force_value()
        raise HTTPException(status_code=400, detail="Keine Kraftmessung aktiv.")
        
    force_gauge = HW_MANAGER.get_device("force_gauge")
    return force_gauge.read_force_value()

# --- Einstellungs-Endpunkte ---
@api_router.get("/settings/", response_model=schemas.Settings)
def get_settings():
    config = global_settings.load_config()
    return {
        "ANOMALY_UPPER_THRESHOLD_MS": config.get("ANOMALY_UPPER_THRESHOLD_MS", 150.0),
        "ANOMALY_MIN_CYCLES_FOR_STATS": config.get("ANOMALY_MIN_CYCLES_FOR_STATS", 50),
        "ANOMALY_STD_DEV_FACTOR": config.get("ANOMALY_STD_DEV_FACTOR", 3.0)
    }

@api_router.post("/settings/", response_model=schemas.Settings)
def update_settings(settings: schemas.Settings):
    config = global_settings.load_config()
    config.update(settings.dict())
    global_settings.save_config(config)
    global_settings.config = global_settings.load_config()
    return global_settings.config

# --- Komponenten Endpunkte ---
@api_router.get("/components/", response_model=List[schemas.Component])
def read_components(db: Session = Depends(get_db)): return db.query(models.Component).all()
@api_router.post("/components/", response_model=schemas.Component)
def create_component(component: schemas.ComponentCreate, db: Session = Depends(get_db)):
    db_component = models.Component(**component.dict()); db.add(db_component); db.commit(); db.refresh(db_component); return db_component
@api_router.get("/components/{component_id}/details", response_model=schemas.ComponentDetails)
def get_component_details(component_id: int, db: Session = Depends(get_db)):
    comp = db.query(models.Component).filter(models.Component.id == component_id).first()
    if not comp: raise HTTPException(status_code=404, detail="Component not found")
    details = schemas.ComponentDetails.from_orm(comp)
    if comp.target_lifetime_cycles and comp.target_lifetime_cycles > 0:
        details.remaining_cycles = comp.target_lifetime_cycles - comp.lifetime_cycles
        details.lifetime_progress_percent = min(100, (comp.lifetime_cycles / comp.target_lifetime_cycles) * 100)
    return details

# --- Testvorlagen Endpunkte ---
@api_router.post("/templates/", response_model=schemas.TestTemplate)
def create_template(template: schemas.TestTemplateCreate, db: Session = Depends(get_db)):
    template_data = template.dict()
    template_data['channel_config'] = json.dumps([ch.dict() for ch in template.channel_config])
    db_template = models.TestTemplate(**template_data)
    db.add(db_template); db.commit(); db.refresh(db_template)
    db_template.channel_config = json.loads(db_template.channel_config)
    return db_template
@api_router.get("/templates/", response_model=List[schemas.TestTemplate])
def read_templates(db: Session = Depends(get_db)):
    templates = db.query(models.TestTemplate).order_by(models.TestTemplate.name).all()
    for t in templates: t.channel_config = json.loads(t.channel_config) if t.channel_config else []
    return templates
@api_router.get("/templates/{template_id}", response_model=schemas.TestTemplate)
def read_template(template_id: int, db: Session = Depends(get_db)):
    template = db.query(models.TestTemplate).filter(models.TestTemplate.id == template_id).first()
    if not template: raise HTTPException(status_code=404, detail="Template not found")
    template.channel_config = json.loads(template.channel_config) if template.channel_config else []
    return template
@api_router.put("/templates/{template_id}", response_model=schemas.TestTemplate)
def update_template(template_id: int, template: schemas.TestTemplateCreate, db: Session = Depends(get_db)):
    db_template = db.query(models.TestTemplate).filter(models.TestTemplate.id == template_id).first()
    if not db_template: raise HTTPException(status_code=404, detail="Template not found")
    update_data = template.dict()
    update_data['channel_config'] = json.dumps([ch.dict() for ch in template.channel_config])
    for key, value in update_data.items():
        setattr(db_template, key, value)
    db.commit(); db.refresh(db_template)
    db_template.channel_config = json.loads(db_template.channel_config) if db_template.channel_config else []
    return db_template
@api_router.delete("/templates/{template_id}", status_code=204)
def delete_template(template_id: int, db: Session = Depends(get_db)):
    db_template = db.query(models.TestTemplate).filter(models.TestTemplate.id == template_id).first()
    if not db_template: raise HTTPException(status_code=404, detail="Template not found")
    db.delete(db_template); db.commit(); return None

# --- Testlauf Endpunkte ---
@api_router.post("/test-runs/", response_model=schemas.TestRun)
def create_test_run(test_run: schemas.TestRunCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    db_test_run = test_runner.create_test_run(db, test_run)
    if not db_test_run: raise HTTPException(status_code=404, detail="Component not found")
    background_tasks.add_task(test_runner.run_test_cycle, db_test_run.id); return db_test_run
@api_router.get("/test-runs/", response_model=List[schemas.TestRun])
def read_test_runs(search: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(models.TestRun).options(joinedload(models.TestRun.component))
    if search: query = query.join(models.Component).filter(models.Component.name.contains(search) | models.Component.serial_number.contains(search))
    runs = query.order_by(models.TestRun.id.desc()).all()
    for r in runs: r.channel_config = json.loads(r.channel_config) if r.channel_config else []
    return runs
@api_router.get("/test-runs/{test_run_id}", response_model=schemas.TestRun)
def read_test_run(test_run_id: int, db: Session = Depends(get_db)):
    db_test_run = db.query(models.TestRun).options(joinedload(models.TestRun.component)).filter(models.TestRun.id == test_run_id).first()
    if not db_test_run: raise HTTPException(status_code=404, detail="Test run not found")
    db_test_run.channel_config = json.loads(db_test_run.channel_config) if db_test_run.channel_config else []
    return db_test_run

# --- Hardware & Einstellungs-Endpunkte ---
@api_router.get("/hardware/io-status", response_model=List[schemas.IOStatus])
def get_io_status():
    """
    KORREKTUR: Gibt den I/O-Status sowohl für den Arduino- als auch für den Simulationsmodus zurück.
    """
    if HW_MANAGER.config.get("HARDWARE_SETTINGS", {}).get("mode") == "arduino":
        return arduino_handler.get_io_status() if arduino_handler else []
    else:
        # Simulierter Modus
        hw_settings = HW_MANAGER.config.get("HARDWARE_SETTINGS", {})
        io_pairs = hw_settings.get("arduino_config", {}).get("io_pairs", [{"actuator_pin": 8, "sensor_pin": 2}])
        
        status_list = []
        for pair in io_pairs:
            actuator_pin = pair['actuator_pin']
            
            # Simuliere einen zufällig wechselnden Zustand für den Aktor
            if actuator_pin not in SIMULATED_IO_STATE:
                SIMULATED_IO_STATE[actuator_pin] = 0
            if random.random() < 0.2: # 20% Chance pro Aufruf, den Zustand zu wechseln
                SIMULATED_IO_STATE[actuator_pin] = 1 - SIMULATED_IO_STATE[actuator_pin]

            status_list.append({"pin": actuator_pin, "type": "OUT", "state": SIMULATED_IO_STATE[actuator_pin]})
            # Der Sensor folgt im simulierten Modus einfach dem Aktor
            status_list.append({"pin": pair['sensor_pin'], "type": "IN", "state": SIMULATED_IO_STATE[actuator_pin]})
        return status_list

@api_router.get("/hardware/log", response_model=List[str])
def get_hardware_log(): return arduino_handler.get_log() if arduino_handler else []
@api_router.get("/hardware/settings", response_model=schemas.HardwareSettings)
def get_hardware_settings(): return global_settings.load_config().get("HARDWARE_SETTINGS", {})
@api_router.post("/hardware/settings", response_model=schemas.HardwareSettings)
def update_hardware_settings(hw_settings: schemas.HardwareSettings):
    config = global_settings.load_config(); config["HARDWARE_SETTINGS"] = hw_settings.dict(); global_settings.save_config(config)
    HW_MANAGER.reload_hardware(); return hw_settings
@api_router.get("/hardware/status", response_model=List[schemas.HardwareDeviceStatus])
def get_hardware_status():
    devices = HW_MANAGER.get_all_devices(); status_list = []
    if 'oscilloscopes' in devices:
        for i, _ in enumerate(devices['oscilloscopes']): status_list.append({"name": f"Kanal {i+1}", "status": "OK"})
    if 'force_gauge' in devices:
        status_list.append({"name": "Kraftmessgerät", "status": "OK"})
    return status_list
@api_router.get("/test-runs/{test_run_id}/statistics", response_model=List[schemas.ChannelStatistics])
def get_test_run_statistics(test_run_id: int, db: Session = Depends(get_db)):
    df = data_processor.get_cycle_data_as_dataframe(db, test_run_id)
    if df.empty: return []
    return statistics_calculator.calculate_statistics(df)
@api_router.get("/test-runs/{test_run_id}/data", response_model=List[schemas.TestCycleData])
def read_cycle_data(test_run_id: int, db: Session = Depends(get_db)): return db.query(models.TestCycleData).filter(models.TestCycleData.test_run_id == test_run_id).all()

@api_router.get("/test-runs/{test_run_id}/anomalies", response_model=List[schemas.Anomaly])
def get_test_run_anomalies(test_run_id: int, db: Session = Depends(get_db)):
    return db.query(models.Anomaly).options(joinedload(models.Anomaly.cycle_data_ref)).filter(models.Anomaly.test_run_id == test_run_id).all()

@api_router.post("/test-runs/{test_run_id}/stop", response_model=schemas.TestRun)
def stop_test_run(test_run_id: int, db: Session = Depends(get_db)): return test_runner.stop_test(db, test_run_id)
@api_router.get("/test-runs/{test_run_id}/status", response_model=schemas.TestRunStatus)
def get_test_run_status(test_run_id: int, db: Session = Depends(get_db)):
    test_run = db.query(models.TestRun).filter(models.TestRun.id == test_run_id).first()
    if not test_run: raise HTTPException(status_code=404, detail="Test run not found")
    cycle_data_points = db.query(models.TestCycleData.cycle_number, models.TestCycleData.channel_index, models.TestCycleData.measured_time_high_ms, models.TestCycleData.measured_time_low_ms).filter(models.TestCycleData.test_run_id == test_run_id).order_by(models.TestCycleData.id.desc()).limit(100).all()
    return schemas.TestRunStatus(id=test_run.id, status=test_run.status, current_cycle=test_run.current_cycle or 0, total_cycles=test_run.total_cycles, recent_cycle_data=[schemas.RecentCycleDataPoint(cycle_number=d.cycle_number, channel_index=d.channel_index, high=d.measured_time_high_ms, low=d.measured_time_low_ms) for d in reversed(cycle_data_points)])
@api_router.post("/reports/{format}/{test_run_id}")
def generate_report_endpoint(format: str, test_run_id: int, db: Session = Depends(get_db)):
    if format not in ["docx", "pdf", "csv"]: raise HTTPException(status_code=400, detail="Invalid report format")
    generator_func = { "docx": report_service.generate_docx_report, "pdf": report_service.generate_pdf_report, "csv": report_service.generate_csv_report }.get(format)
    file_path = generator_func(test_run_id, db)
    if not file_path: raise HTTPException(status_code=500, detail="Report generation failed")
    return {"message": f"{format.upper()} report generated", "file_path": file_path}
