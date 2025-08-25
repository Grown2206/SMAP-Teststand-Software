import os
from pathlib import Path

# Definieren Sie die gewünschte Ordner- und Dateistruktur.
# Jeder Eintrag in dieser Liste ist ein relativer Pfad zu einer Datei,
# die erstellt werden soll.
paths = [
    "smap_projekt/requirements.txt",
    "smap_projekt/global_settings.py",
    "smap_projekt/main.py",
    "smap_projekt/backend/__init__.py",
    "smap_projekt/backend/api/__init__.py",
    "smap_projekt/backend/api/endpoints.py",
    "smap_projekt/backend/api/schemas.py",
    "smap_projekt/backend/analysis/__init__.py",
    "smap_projekt/backend/analysis/anomaly_detector.py",
    "smap_projekt/backend/analysis/data_processor.py",
    "smap_projekt/backend/database/__init__.py",
    "smap_projekt/backend/database/database_manager.py",
    "smap_projekt/backend/database/models.py",
    "smap_projekt/backend/hardware_interface/__init__.py",
    "smap_projekt/backend/hardware_interface/abstract_devices.py",
    "smap_projekt/backend/hardware_interface/hardware_manager.py",
    "smap_projekt/backend/services/__init__.py",
    "smap_projekt/backend/services/report_service.py",
    "smap_projekt/backend/test_control/__init__.py",
    "smap_projekt/backend/test_control/test_runner.py",
    "smap_projekt/frontend/index.html",
    "smap_projekt/frontend/css/style.css",
    "smap_projekt/frontend/js/app.js",
    "smap_projekt/frontend/js/api_client.js",
    "smap_projekt/frontend/js/digital_twin.js",
    "smap_projekt/hardware_plugins/__init__.py",
    "smap_projekt/hardware_plugins/simulated_devices.py",
    "smap_projekt/report_templates/report_template.docx",
]

def create_project_structure():
    """
    Erstellt die in der 'paths'-Liste definierte Projektstruktur.
    Bestehende Ordner und Dateien werden nicht überschrieben.
    """
    print("Starte die Erstellung der Projektstruktur...")
    
    # Der Basis-Pfad, in dem die Struktur erstellt wird. 
    # Hier ist es das aktuelle Verzeichnis.
    base_dir = Path(".")

    for path_str in paths:
        # Erstellt ein Path-Objekt für den aktuellen Pfad.
        file_path = base_dir / path_str
        
        # Erstellt die übergeordneten Verzeichnisse, falls sie nicht existieren.
        # `parents=True` erstellt alle benötigten übergeordneten Ordner.
        # `exist_ok=True` verhindert einen Fehler, wenn der Ordner bereits existiert.
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Erstellt die leere Datei.
        # `touch()` erstellt die Datei, wenn sie nicht existiert.
        file_path.touch(exist_ok=True)
        
        print(f"Erstellt: {file_path}")

# Dieser Block wird nur ausgeführt, wenn das Skript direkt gestartet wird.
if __name__ == "__main__":
    create_project_structure()
    print("\nDie Projektstruktur wurde erfolgreich erstellt!")
