from sqlalchemy.orm import Session
from backend.database import models
from backend.api import schemas
import time
from datetime import datetime
import json

from backend.hardware_interface.hardware_manager import HW_MANAGER
from backend.analysis.anomaly_detector import AnomalyDetector
from backend.analysis import data_processor
from backend.database.database_manager import SessionLocal
import global_settings

anomaly_detector_instance = AnomalyDetector()

def create_test_run(db: Session, test_run: schemas.TestRunCreate) -> models.TestRun:
    # ... (unverändert)
    component = db.query(models.Component).filter(models.Component.id == test_run.component_id).first()
    if not component: return None
    test_run_data = test_run.dict()
    if 'channel_config' in test_run_data and test_run_data['channel_config'] is not None:
        test_run_data['channel_config'] = json.dumps([ch.dict() for ch in test_run.channel_config])
    db_test_run = models.TestRun(**test_run_data, component=component, start_time=datetime.utcnow(), status="CREATED")
    db.add(db_test_run); db.commit(); db.refresh(db_test_run)
    if isinstance(db_test_run.channel_config, str):
         db_test_run.channel_config = json.loads(db_test_run.channel_config)
    return db_test_run

def stop_test(db: Session, test_run_id: int) -> models.TestRun:
    # ... (unverändert)
    test_run = db.query(models.TestRun).filter(models.TestRun.id == test_run_id).first()
    if test_run and test_run.status == "RUNNING":
        test_run.status = "STOPPED"; db.commit(); db.refresh(test_run)
    return test_run

def run_test_cycle(test_run_id: int):
    db = SessionLocal()
    try:
        test_run = db.query(models.TestRun).filter(models.TestRun.id == test_run_id).first()
        if not test_run or test_run.status != "CREATED": return

        test_run.status = "RUNNING"; db.commit()
        
        channel_config_list = json.loads(test_run.channel_config) if isinstance(test_run.channel_config, str) else test_run.channel_config
        oscilloscopes = HW_MANAGER.get_device("oscilloscopes")
        is_simulated = HW_MANAGER.config.get("HARDWARE_SETTINGS", {}).get("mode", "simulated") == "simulated"

        if not oscilloscopes or not channel_config_list:
            raise Exception("Keine Kanäle für den Testlauf konfiguriert.")
        if not is_simulated and len(oscilloscopes) < len(channel_config_list):
            raise Exception(f"Fehler: {len(channel_config_list)} Kanäle konfiguriert, aber nur {len(oscilloscopes)} Hardware-Oszilloskope verfügbar.")

        print(f"Testlauf {test_run_id}: Führe Vorbereitungszyklus aus...")
        _perform_single_cycle(oscilloscopes[0], time_high_ms=channel_config_list[0]['time_high_ms'], time_low_ms=channel_config_list[0]['time_low_ms'])
        print("Vorbereitungszyklus abgeschlossen.")

        for i in range(1, test_run.total_cycles + 1):
            db.refresh(test_run)
            if test_run.status != "RUNNING": break

            for channel_index, channel_conf in enumerate(channel_config_list):
                oscilloscope = oscilloscopes[0] if is_simulated else oscilloscopes[channel_index]
                
                measured_times = _perform_single_cycle(oscilloscope, time_high_ms=channel_conf['time_high_ms'], time_low_ms=channel_conf['time_low_ms'])
                cycle_data = models.TestCycleData(
                    test_run_id=test_run_id, cycle_number=i, channel_index=channel_index,
                    measured_time_high_ms=measured_times["high"], measured_time_low_ms=measured_times["low"]
                )
                db.add(cycle_data)
                db.commit() # Speichere Zyklusdaten, um eine ID für die Anomalieerkennung zu haben
                
                # ERWEITERUNG: Anomalieerkennung nach jedem Zyklus
                df_for_anomaly_check = data_processor.get_cycle_data_as_dataframe(db, test_run_id)
                config = global_settings.load_config()
                anomaly_detector_instance.detect(db, df_for_anomaly_check, test_run_id, config)

                if channel_conf['wait_ms'] > 0:
                    time.sleep(channel_conf['wait_ms'] / 1000.0)

            test_run.current_cycle = i
            db.commit()

        print(f"Testlauf {test_run_id}: Führe Abschlusszyklus aus...")
        _perform_single_cycle(oscilloscopes[0], time_high_ms=channel_config_list[0]['time_high_ms'], time_low_ms=channel_config_list[0]['time_low_ms'])
        print("Abschlusszyklus abgeschlossen.")

        if test_run.status == "RUNNING":
            test_run.status = "COMPLETED"
            component_to_update = db.query(models.Component).filter(models.Component.id == test_run.component_id).first()
            if component_to_update:
                if component_to_update.lifetime_cycles is None: component_to_update.lifetime_cycles = 0
                component_to_update.lifetime_cycles += test_run.total_cycles
                print(f"Komponente {component_to_update.id}: Lebensdauer auf {component_to_update.lifetime_cycles} Zyklen erhöht.")

    except Exception as e:
        print(f"Fehler während des Testlaufs {test_run_id}: {e}")
        if 'test_run' in locals() and test_run: test_run.status = "ERROR"
    finally:
        if 'test_run' in locals() and test_run:
            test_run.end_time = datetime.utcnow(); db.commit()
        db.close()

def _perform_single_cycle(oscilloscope, time_high_ms: int, time_low_ms: int) -> dict:
    measured_times = oscilloscope.read(target_high_ms=time_high_ms, target_low_ms=time_low_ms)
    return measured_times