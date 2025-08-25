import serial
import time
import threading
from collections import deque

class ArduinoHandler:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super(ArduinoHandler, cls).__new__(cls)
        return cls._instance

    def __init__(self, config=None):
        if not hasattr(self, 'is_initialized'):
            self.config = config
            self.connection = None
            self.log = deque(maxlen=100)
            self.is_initialized = True
            if self.config and self.config.get('mode') == 'arduino':
                self.connect()

    def connect(self):
        if self.connection and self.connection.is_open: return True
        try:
            arduino_conf = self.config.get('arduino_config', {})
            port = arduino_conf.get('port', 'COM12')
            self.connection = serial.Serial(port=port, baudrate=arduino_conf.get('baudrate', 115200), timeout=2)
            time.sleep(2)
            msg = f"Successfully connected to Arduino on {port}"
            print(msg)
            self.log.append(f"SYS: {msg}")
            return True
        except serial.SerialException as e:
            msg = f"!!! ERROR: Could not connect to Arduino. {e}"
            print(msg)
            self.log.append(f"SYS: {msg}")
            self.connection = None
            return False

    def disconnect(self):
        if self.connection and self.connection.is_open:
            self.connection.close()
            msg = "Disconnected from Arduino."
            print(msg)
            self.log.append(f"SYS: {msg}")
        self.connection = None

    def send_command(self, command: str) -> str:
        self.log.append(f"CMD: {command}")
        if not self.connection or not self.connection.is_open:
            response = "ERROR: Not connected"
            self.log.append(f"RSP: {response}")
            return response
        try:
            self.connection.write(f"{command}\n".encode('utf-8'))
            response = self.connection.readline().decode('utf-8').strip()
            self.log.append(f"RSP: {response}")
            return response
        except serial.SerialException as e:
            response = f"ERROR: {e}"
            print(f"!!! ERROR: Failed to communicate with Arduino. {e}")
            self.log.append(f"RSP: {response}")
            self.disconnect()
            return response

    def get_log(self) -> list:
        """Gibt die aktuellen Log-Einträge zurück."""
        return list(self.log)

    def update_config(self, new_config):
        self.config = new_config
        self.disconnect()
        if self.config.get('mode') == 'arduino':
            self.connect()

    # KORREKTUR: Fehlende Funktion zur Abfrage des I/O-Status implementiert.
    def get_io_status(self) -> list:
        """
        Fragt den Live-Status aller konfigurierten I/O-Pins vom Arduino ab.
        """
        if not self.config or self.config.get('mode') != 'arduino':
            return []

        arduino_conf = self.config.get('arduino_config', {})
        io_pairs = arduino_conf.get('io_pairs', [])
        if not io_pairs:
            return []

        # Erstelle eine Liste aller einzigartigen Pins
        all_pins = set()
        for pair in io_pairs:
            all_pins.add(pair['actuator_pin'])
            all_pins.add(pair['sensor_pin'])
        
        if not all_pins:
            return []

        # Baue den STATUS-Befehl
        pins_str = ":".join(map(str, sorted(list(all_pins))))
        command = f"STATUS:{pins_str}"
        response = self.send_command(command) # Erwartet: "IO:<pin>=<state>,<pin>=<state>..."

        if not response.startswith("IO:"):
            return []

        # Parse die Antwort
        try:
            status_map = {}
            parts = response.replace("IO:", "").split(',')
            for part in parts:
                if '=' in part:
                    pin_str, state_str = part.split('=')
                    status_map[int(pin_str)] = int(state_str)
            
            # Formatiere die Ausgabe für die API
            status_list = []
            for pair in io_pairs:
                actuator_pin = pair['actuator_pin']
                sensor_pin = pair['sensor_pin']
                status_list.append({
                    "pin": actuator_pin,
                    "type": "OUT",
                    "state": status_map.get(actuator_pin, 0)
                })
                status_list.append({
                    "pin": sensor_pin,
                    "type": "IN",
                    "state": status_map.get(sensor_pin, 0)
                })
            return status_list
        except (ValueError, IndexError) as e:
            print(f"!!! ERROR: Could not parse IO_STATUS response: '{response}'. Error: {e}")
            return []


arduino_handler = None
def initialize_handler(config):
    global arduino_handler
    if arduino_handler is None:
        arduino_handler = ArduinoHandler(config)
    else:
        arduino_handler.update_config(config)
    return arduino_handler