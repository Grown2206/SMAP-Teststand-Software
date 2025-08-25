import pandas as pd
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from backend.database import models

class AnomalyDetector:
    def detect(self, db: Session, df: pd.DataFrame, test_run_id: int, config: Dict[str, Any]) -> List[models.Anomaly]:
        """
        Analysiert einen DataFrame auf Anomalien basierend auf der Konfiguration.
        ERWEITERUNG: Speichert erkannte Anomalien direkt in der Datenbank.
        """
        new_anomalies = []
        if df.empty or 'measured_time_high_ms' not in df.columns:
            return new_anomalies

        # Lade Einstellungen aus der Konfiguration
        upper_threshold = config.get("ANOMALY_UPPER_THRESHOLD_MS", 150.0)
        min_cycles_for_stats = config.get("ANOMALY_MIN_CYCLES_FOR_STATS", 50)
        std_dev_factor = config.get("ANOMALY_STD_DEV_FACTOR", 3.0)

        # Iteriere über jeden Kanal separat
        for channel_idx, group in df.groupby('channel_index'):
            if len(group) < 2:
                continue

            latest_cycle = group.iloc[-1]
            cycle_data_id = int(latest_cycle['id'])
            latest_high_time = latest_cycle['measured_time_high_ms']

            # Funktion zum Erstellen und Sammeln von Anomalien
            def create_and_add_anomaly(rule, detail_text):
                # Prüfen, ob für diesen Zyklus bereits eine Anomalie existiert
                exists = db.query(models.Anomaly).filter(models.Anomaly.cycle_data_id == cycle_data_id).first()
                if not exists:
                    anomaly = models.Anomaly(
                        test_run_id=test_run_id,
                        cycle_data_id=cycle_data_id,
                        rule_violated=rule,
                        details=detail_text
                    )
                    db.add(anomaly)
                    new_anomalies.append(anomaly)

            # 1. Feste Grenzwertprüfung
            if latest_high_time > upper_threshold:
                details = f"Kanal {channel_idx+1}: Aktiv-Zeit {latest_high_time:.2f}ms > Grenzwert {upper_threshold:.2f}ms."
                create_and_add_anomaly("UPPER_THRESHOLD", details)

            # 2. Statistische Prüfung (nur wenn genug Daten für den Kanal vorhanden sind)
            if len(group) >= min_cycles_for_stats:
                data_series = group['measured_time_high_ms']
                rolling_mean = data_series.mean()
                rolling_std = data_series.std()
                
                if pd.notna(rolling_mean) and pd.notna(rolling_std) and rolling_std > 0:
                    statistical_threshold = rolling_mean + (rolling_std * std_dev_factor)
                    if latest_high_time > statistical_threshold:
                        details = f"Kanal {channel_idx+1}: Aktiv-Zeit {latest_high_time:.2f}ms > stat. Grenze {statistical_threshold:.2f}ms."
                        create_and_add_anomaly("STATISTICAL_DEVIATION", details)
        
        if new_anomalies:
            db.commit()
        return new_anomalies