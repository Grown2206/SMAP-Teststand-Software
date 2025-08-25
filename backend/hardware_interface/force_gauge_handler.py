import serial
import time
import threading
from collections import deque
import re

class ForceGaugeHandler:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super(ForceGaugeHandler, cls).__new__(cls)
        return cls._instance

    def __init__(self, config=None):
        if not hasattr(self, 'is_initialized'):
            self.config = config
            self.connection = None
            self.log = deque(maxlen=100)
            self.is_initialized = True
            if self.config and self.config.get('mode') == 'force_gauge':
                self.connect()

    def connect(self):
        if self.connection and self.connection.is_open:
            return True
        try:
            fg_config = self.config.get('force_gauge_config', {})
            port = fg_config.get('port', 'COM13')
            # Gemäß Dokumentation: 19200 Baud, 8 Datenbits, 1 Stoppbit, keine Parität
            self.connection = serial.Serial(
                port=port,
                baudrate=fg_config.get('baudrate', 19200),
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=1
            )
            time.sleep(1) # Kurze Pause, damit die serielle Verbindung stabil ist
            self.send_command("T") # In Echtzeit-Modus wechseln
            msg = f"Successfully connected to Force Gauge on {port}"
            print(msg)
            self.log.append(f"SYS: {msg}")
            return True
        except serial.SerialException as e:
            msg = f"!!! ERROR: Could not connect to Force Gauge. {e}"
            print(msg)
            self.log.append(f"SYS: {msg}")
            self.connection = None
            return False

    def disconnect(self):
        if self.connection and self.connection.is_open:
            self.connection.close()
            msg = "Disconnected from Force Gauge."
            print(msg)
            self.log.append(f"SYS: {msg}")
        self.connection = None

    def send_command(self, command: str) -> str:
        if not self.connection or not self.connection.is_open:
            return "ERROR: Not connected"
        try:
            # Befehl muss mit Carriage Return enden
            full_command = f"{command.upper()}\r"
            self.connection.write(full_command.encode('ascii'))
            response = self.connection.readline().decode('ascii').strip()
            return response
        except serial.SerialException as e:
            msg = f"!!! ERROR: Failed to communicate with Force Gauge. {e}"
            print(msg)
            self.disconnect()
            return f"ERROR: {e}"

    def read_force_value(self) -> dict:
        """
        Fragt einen einzelnen Kraftwert ab und parst die Antwort.
        """
        raw_response = self.send_command("D") # 'D' ist der Befehl zum Senden von Daten
        
        # Beispiel-Antwort: "+1.234NTO "
        # Format: [Richtung][Wert][Einheit][Modus][Go/NoGo]
        pattern = re.compile(r"([+\-])\s*([\d.]+)\s*([KNO])\s*([TPHM])\s*([HOL])")
        match = pattern.match(raw_response)

        if match:
            direction, value, unit, mode, go_nogo = match.groups()
            
            force_value = float(value)
            if direction == '-':
                force_value *= -1 # Zugkraft als negativ darstellen

            unit_map = {'K': 'kgf', 'N': 'N', 'O': 'lbf'}

            return {
                "success": True,
                "value": force_value,
                "unit": unit_map.get(unit, 'unknown'),
                "raw": raw_response
            }
        else:
            return {
                "success": False,
                "value": 0.0,
                "unit": "error",
                "raw": raw_response
            }

    def update_config(self, new_config):
        self.config = new_config
        self.disconnect()
        if self.config.get('mode') == 'force_gauge':
            self.connect()

# Globale Instanz für den einfachen Zugriff
force_gauge_handler = None

def initialize_force_gauge_handler(config):
    global force_gauge_handler
    if force_gauge_handler is None:
        force_gauge_handler = ForceGaugeHandler(config)
    else:
        force_gauge_handler.update_config(config)
    return force_gauge_handler
```

#### `SMAPV3.0/backend/hardware_interface/hardware_manager.py`
Der Hardware-Manager wurde erweitert, um das neue Kraftmessgerät als eigenen Gerätetyp zu erkennen und zu laden.

```python
import global_settings
from .arduino_handler import initialize_handler
from .force_gauge_handler import initialize_force_gauge_handler

class HardwareManager:
    def __init__(self):
        self._devices = {}
        self.config = global_settings.load_config()
        
        # Initialisiere beide potenziellen Handler
        initialize_handler(self.config.get("HARDWARE_SETTINGS"))
        initialize_force_gauge_handler(self.config.get("HARDWARE_SETTINGS"))
        
        self.load_devices()

    def load_devices(self):
        self._devices = {}
        hw_settings = self.config.get("HARDWARE_SETTINGS", {})
        mode = hw_settings.get("mode", "simulated")
        
        print(f"\n--- Loading hardware in '{mode}' mode ---")

        if mode == 'arduino':
            from hardware_plugins import arduino_devices
            arduino_conf = hw_settings.get("arduino_config", {})
            io_pairs = arduino_conf.get("io_pairs", [])
            
            if io_pairs:
                self._devices['actuator'] = arduino_devices.ArduinoActuator(pin=io_pairs[0]['actuator_pin'])
                self._devices['oscilloscopes'] = []
                for i, pair in enumerate(io_pairs):
                    osc = arduino_devices.ArduinoOscilloscope(actuator_pin=pair['actuator_pin'], sensor_pin=pair['sensor_pin'])
                    self._devices['oscilloscopes'].append(osc)
                    print(f"  - Arduino Channel {i} configured (Actuator: {pair['actuator_pin']}, Sensor: {pair['sensor_pin']})")
        
        # NEU: Lade das Kraftmessgerät, wenn es konfiguriert ist
        elif mode == 'force_gauge':
            from .force_gauge_handler import force_gauge_handler
            self._devices['force_gauge'] = force_gauge_handler
            print("  - Force Gauge configured and loaded.")

        else: # Default to simulated
            from hardware_plugins import simulated_devices
            self._devices['actuator'] = simulated_devices.SimulatedActuator()
            self._devices['oscilloscopes'] = [simulated_devices.SimulatedOscilloscope()]
            self._devices['sensor'] = simulated_devices.SimulatedSensor()
            # Füge auch ein simuliertes Kraftmessgerät hinzu
            self._devices['force_gauge'] = simulated_devices.SimulatedForceGauge()
            print("  - Simulated Force Gauge loaded.")
        
        print("--- Hardware loading complete ---\n")

    def get_device(self, name: str):
        device = self._devices.get(name.lower())
        if not device: raise ValueError(f"Gerät '{name}' nicht gefunden.")
        return device
        
    def get_all_devices(self) -> dict: return self._devices

    def shutdown_all(self):
        for device_name, device_obj in self._devices.items():
            if isinstance(device_obj, list):
                for device in device_obj:
                    if hasattr(device, 'shutdown'):
                        device.shutdown()
            else:
                if hasattr(device_obj, 'shutdown'):
                    device_obj.shutdown()
            
    def reload_hardware(self):
        print("Reloading hardware configuration...")
        self.shutdown_all()
        self.config = global_settings.load_config()
        initialize_handler(self.config.get("HARDWARE_SETTINGS"))
        initialize_force_gauge_handler(self.config.get("HARDWARE_SETTINGS"))
        self.load_devices()

HW_MANAGER = HardwareManager()
```

#### `SMAPV3.0/hardware_plugins/simulated_devices.py`
Ein simuliertes Kraftmessgerät wurde hinzugefügt, damit die neue Funktion auch ohne echte Hardware getestet werden kann.

```python
import time
import random
from backend.hardware_interface.abstract_devices import HardwareDevice

class SimulatedActuator(HardwareDevice):
    def initialize(self) -> None: print("Simulierter Aktor initialisiert.")
    def write(self, data: any) -> None: time.sleep(0.01)
    def read(self, **kwargs) -> str: return "OK"
    def shutdown(self) -> None: print("Simulierter Aktor heruntergefahren.")

class SimulatedSensor(HardwareDevice):
    def initialize(self) -> None: print("Simulierter Sensor initialisiert.")
    def read(self, **kwargs) -> bool: return True
    def write(self, data: any) -> None: pass
    def shutdown(self) -> None: print("Simulierter Sensor heruntergefahren.")

class SimulatedOscilloscope(HardwareDevice):
    def initialize(self) -> None: print("Simuliertes Oszilloskop initialisiert.")
    
    def read(self, target_high_ms: int, target_low_ms: int, **kwargs) -> dict:
        high_fluctuation = random.uniform(-4.0, 4.0)
        low_fluctuation = random.uniform(-3.0, 3.0)
        
        if random.random() < 0.05:
            if random.choice([True, False]):
                high_fluctuation += random.uniform(20, 50)
            else:
                high_fluctuation -= random.uniform(10, 20)

        measured_high = max(0, target_high_ms + high_fluctuation)
        measured_low = max(0, target_low_ms + low_fluctuation)

        return {"high": measured_high, "low": measured_low}

    def write(self, data: any) -> None: pass
    def shutdown(self) -> None: print("Simuliertes Oszilloskop heruntergefahren.")

# NEU: Simuliertes Kraftmessgerät
class SimulatedForceGauge(HardwareDevice):
    def __init__(self):
        self.base_value = 0.0
        self.noise_level = 0.1
        self.trend = 0.05

    def initialize(self) -> None:
        print("Simuliertes Kraftmessgerät initialisiert.")

    def read_force_value(self) -> dict:
        """ Simuliert einen leicht schwankenden Kraftwert. """
        self.base_value += self.trend
        if self.base_value > 10 or self.base_value < -5:
            self.trend *= -1 # Richtung umkehren

        noise = random.uniform(-self.noise_level, self.noise_level)
        current_value = self.base_value + noise
        
        return {
            "success": True,
            "value": current_value,
            "unit": "N",
            "raw": f"{'+' if current_value >= 0 else '-'} {abs(current_value):.3f} N T O"
        }

    def read(self, **kwargs):
        return self.read_force_value()

    def write(self, data: any) -> None:
        pass

    def shutdown(self) -> None:
        print("Simuliertes Kraftmessgerät heruntergefahren.")
```

### 2. Frontend-Erweiterungen

#### `SMAPV3.0/frontend/index.html`
Die `index.html` wurde um den neuen Menüpunkt "Kraftmessung" und die dazugehörige Ansicht erweitert.


```html
<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SMAP v3.1 - Kraftmessung</title>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <link rel="stylesheet" href="css/style.css">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chartjs-plugin-zoom/dist/chartjs-plugin-zoom.min.js"></script>
</head>
<body>
    <div class="app-layout">
        <nav class="sidebar">
            <div class="sidebar-header"><img src="assets/logo.png" alt="Logo" class="sidebar-logo"><h3>SMAP v3.1</h3></div>
            <ul class="sidebar-menu">
                <li><a href="#dashboard" class="nav-link active"><i class="fas fa-tachometer-alt"></i> <span>Dashboard</span></a></li>
                <!-- NEU: Menüpunkt für Kraftmessung -->
                <li><a href="#force-measurement" class="nav-link"><i class="fas fa-balance-scale-right"></i> <span>Kraftmessung</span></a></li>
                <li><a href="#components" class="nav-link"><i class="fas fa-cogs"></i> <span>Komponenten</span></a></li>
                <li><a href="#templates" class="nav-link"><i class="fas fa-file-alt"></i> <span>Vorlagen</span></a></li>
                <li><a href="#archive" class="nav-link"><i class="fas fa-archive"></i> <span>Test-Archiv</span></a></li>
                <li><a href="#settings" class="nav-link"><i class="fas fa-sliders-h"></i> <span>Einstellungen</span></a></li>
                <li><a href="#hardware" class="nav-link"><i class="fas fa-microchip"></i> <span>Hardware</span></a></li>
            </ul>
        </nav>
        <main class="main-content">
            <section id="dashboard-view" class="view active">
                 <!-- Inhalt unverändert -->
            </section>

            <!-- NEU: Ansicht für die Kraftmessung -->
            <section id="force-measurement-view" class="view">
                <h1>Live-Kraftmessung</h1>
                <div class="card">
                    <h2>Steuerung & Anzeige</h2>
                    <div class="form-group">
                        <label for="force-test-run-select">Testlauf für die Zuordnung auswählen:</label>
                        <select id="force-test-run-select"></select>
                    </div>
                    <div class="force-display-container">
                        <div id="force-live-value" class="force-value">0.000</div>
                        <div id="force-live-unit" class="force-unit">N</div>
                    </div>
                    <div class="button-group">
                        <button id="start-force-measurement-btn" class="btn btn-primary"><i class="fas fa-play"></i> Messung starten</button>
                        <button id="stop-force-measurement-btn" class="btn btn-danger" disabled><i class="fas fa-stop"></i> Messung stoppen</button>
                    </div>
                </div>
                <div class="card">
                    <h2>Kraftverlauf</h2>
                    <div class="chart-container" style="height: 400px;">
                        <canvas id="force-chart"></canvas>
                    </div>
                </div>
            </section>

            <section id="components-view" class="view">
                <!-- Inhalt unverändert -->
            </section>
            <section id="templates-view" class="view">
                <!-- Inhalt unverändert -->
            </section>
            <section id="archive-view" class="view">
                <!-- Inhalt unverändert -->
            </section>
            <section id="settings-view" class="view">
                <!-- Inhalt unverändert -->
            </section>
            <section id="hardware-view" class="view">
                <!-- Inhalt unverändert -->
            </section>
        </main>
    </div>
    
    <!-- Modals (unverändert) -->
    <div id="details-modal" class="modal"><!-- ... --></div>
    <div id="component-details-modal" class="modal"><!-- ... --></div>
    <div id="template-modal" class="modal"><!-- ... --></div>

    <script src="js/api_client.js"></script>
    <script src="js/digital_twin.js"></script>
    <script src="js/app.js"></script>
    <script>
        function openTab(evt, tabName) {
            let i, tabcontent, tablinks;
            tabcontent = document.getElementsByClassName("tab-content");
            for (i = 0; i < tabcontent.length; i++) { tabcontent[i].style.display = "none"; }
            tablinks = document.getElementsByClassName("tab-button");
            for (i = 0; i < tablinks.length; i++) { tablinks[i].className = tablinks[i].className.replace(" active", ""); }
            document.getElementById(tabName).style.display = "block";
            evt.currentTarget.className += " active";
        }
    </script>
</body>
</html>
