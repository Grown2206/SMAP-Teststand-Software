import uvicorn
import webbrowser
import threading
import time
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

# Importiere die korrekten Funktionen und Router
from backend.api.endpoints import api_router
from backend.database.database_manager import init_db
# Der Import von HW_MANAGER stellt sicher, dass die Instanz
# erstellt und die `load_plugins()`-Methode im Konstruktor aufgerufen wird.
from backend.hardware_interface.hardware_manager import HW_MANAGER

# Die Hardware-Plugins werden beim obigen Import automatisch geladen.

# Initialisiere die Datenbank und erstelle Tabellen
print("Initialisiere Datenbank...")
init_db()
print("Datenbank initialisiert.")

app = FastAPI(
    title="SMAP API",
    description="API für den Schalt-Magnet-Analyse-Prüfstand",
    version="1.0.0"
)

# Binde den API-Router ein
app.include_router(api_router, prefix="/api")

# Mount das Frontend als statische Dateien
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

def run_server():
    """Startet den Uvicorn-Server."""
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")

def open_browser():
    """Öffnet die Web-UI in einem neuen Browser-Tab."""
    print("Browser wird geöffnet unter http://127.0.0.1:8000")
    webbrowser.open("http://127.0.0.1:8000")

if __name__ == "__main__":
    # Starte den Server in einem eigenen Thread
    server_thread = threading.Thread(target=run_server)
    server_thread.daemon = True
    server_thread.start()

    print("Starte Frontend-Fenster...")
    # KORREKTUR: Längere, explizite Wartezeit, um dem Server Zeit zum Starten zu geben.
    print("Warte 3 Sekunden, bis der Server gestartet ist...")
    time.sleep(3)
    open_browser()

    print("\nServer läuft. Drücke STRG+C im Terminal, um ihn zu beenden.")
    print("Falls die Webseite 'Verbindung abgelehnt' anzeigt, versuche die Seite nach ein paar Sekunden manuell neu zu laden.")
    print("Stelle außerdem sicher, dass keine Firewall die Verbindung zu Port 8000 blockiert.")

    # Hält den Hauptthread am Leben, um auf STRG+C zu warten.
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nAnwendung wird heruntergefahren...")
