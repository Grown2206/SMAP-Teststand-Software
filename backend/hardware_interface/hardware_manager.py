import global_settings
from .arduino_handler import initialize_handler

class HardwareManager:
    def __init__(self):
        self._devices = {}
        self.config = global_settings.load_config()
        initialize_handler(self.config.get("HARDWARE_SETTINGS"))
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
            
            # Es gibt weiterhin nur einen Aktor, aber mehrere Messkanäle (Oszilloskope)
            if io_pairs:
                # Der Aktor wird mit dem Pin des ersten Paares initialisiert
                self._devices['actuator'] = arduino_devices.ArduinoActuator(pin=io_pairs[0]['actuator_pin'])
                
                # Erstelle für jedes I/O-Paar ein "Oszilloskop"-Gerät
                self._devices['oscilloscopes'] = []
                for i, pair in enumerate(io_pairs):
                    osc = arduino_devices.ArduinoOscilloscope(actuator_pin=pair['actuator_pin'], sensor_pin=pair['sensor_pin'])
                    self._devices['oscilloscopes'].append(osc)
                    print(f"  - Arduino Channel {i} configured (Actuator: {pair['actuator_pin']}, Sensor: {pair['sensor_pin']})")
        
        else: # Default to simulated
            from hardware_plugins import simulated_devices
            self._devices['actuator'] = simulated_devices.SimulatedActuator()
            # Im Simulationsmodus gibt es nur ein Oszilloskop
            self._devices['oscilloscopes'] = [simulated_devices.SimulatedOscilloscope()]
            self._devices['sensor'] = simulated_devices.SimulatedSensor()
        
        print("--- Hardware loading complete ---\n")

    def get_device(self, name: str):
        device = self._devices.get(name.lower())
        if not device: raise ValueError(f"Gerät '{name}' nicht gefunden.")
        return device
        
    def get_all_devices(self) -> dict: return self._devices
    def shutdown_all(self):
        for device_list in self._devices.values():
            if isinstance(device_list, list):
                for device in device_list: device.shutdown()
            else: device_list.shutdown()
            
    def reload_hardware(self):
        print("Reloading hardware configuration...")
        self.shutdown_all()
        self.config = global_settings.load_config()
        initialize_handler(self.config.get("HARDWARE_SETTINGS"))
        self.load_devices()

HW_MANAGER = HardwareManager()
