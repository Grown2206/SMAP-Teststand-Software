import json
from pathlib import Path

# Basisverzeichnis des Projekts
BASE_DIR = Path(__file__).resolve().parent

# --- Datenbank-Einstellungen ---
DATABASE_URL = f"sqlite:///{BASE_DIR / 'smap.db'}"

# --- Konfigurationsdatei für Einstellungen ---
CONFIG_FILE = BASE_DIR / "config.json"

def load_config() -> dict:
    """Lädt die Konfiguration aus der JSON-Datei."""
    if not CONFIG_FILE.exists():
        # Erstellt eine Standard-Konfigurationsdatei, falls nicht vorhanden
        default_config = {
            "ANOMALY_UPPER_THRESHOLD_MS": 150.0,
            "ANOMALY_MIN_CYCLES_FOR_STATS": 50,
            "ANOMALY_STD_DEV_FACTOR": 3.0,
            "HARDWARE_SETTINGS": {
                "mode": "simulated",
                "arduino_config": {
                    "port": "COM12",
                    "baudrate": 115200,
                    "io_pairs": [
                        {"actuator_pin": 8, "sensor_pin": 2}
                    ]
                },
                # KORREKTUR: Standard-Konfiguration für das Kraftmessgerät hinzugefügt
                "force_gauge_config": {
                    "port": "COM13",
                    "baudrate": 19200
                }
            }
        }
        save_config(default_config)
        return default_config
    
    with open(CONFIG_FILE, 'r') as f:
        config = json.load(f)
        # Stelle sicher, dass die neuen Keys vorhanden sind, um alte Konfigs zu migrieren
        if "force_gauge_config" not in config.get("HARDWARE_SETTINGS", {}):
            config["HARDWARE_SETTINGS"]["force_gauge_config"] = {
                "port": "COM13",
                "baudrate": 19200
            }
        return config


def save_config(config_data: dict):
    """Speichert die gesamte Konfiguration in der JSON-Datei."""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config_data, f, indent=2)

# Lade die Konfiguration beim Start
config = load_config()
