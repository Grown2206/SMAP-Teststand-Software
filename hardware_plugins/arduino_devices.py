from backend.hardware_interface.abstract_devices import HardwareDevice
from backend.hardware_interface.arduino_handler import arduino_handler

class ArduinoActuator(HardwareDevice):
    def __init__(self, pin: int):
        self.pin = pin
        self.initialize()

    def initialize(self):
        print(f"Arduino Actuator configured on pin {self.pin}")

    def write(self, command: str):
        cmd_str = f"SET:{self.pin}:{'1' if command == 'ON' else '0'}"
        arduino_handler.send_command(cmd_str)

    def read(self, **kwargs):
        return "N/A"

    def shutdown(self):
        self.write("OFF")

class ArduinoOscilloscope(HardwareDevice):
    def __init__(self, actuator_pin: int, sensor_pin: int):
        self.actuator_pin = actuator_pin
        self.sensor_pin = sensor_pin
        self.initialize()

    def initialize(self):
        print(f"Arduino Oscilloscope configured with actuator pin {self.actuator_pin} and sensor pin {self.sensor_pin}")

    def read(self, **kwargs) -> dict:
        """
        Triggers a measurement cycle on the Arduino and parses the result.
        """
        high_ms = kwargs.get('target_high_ms', 50)
        low_ms = kwargs.get('target_low_ms', 50)
        
        cmd_str = f"CYCLE:{high_ms}:{low_ms}:{self.actuator_pin}:{self.sensor_pin}"
        response = arduino_handler.send_command(cmd_str) # Expected: "DATA:HIGH=12345,LOW=67890"

        if response.startswith("DATA:"):
            try:
                parts = response.replace("DATA:", "").split(',')
                high_us = int(parts[0].split('=')[1])
                low_us = int(parts[1].split('=')[1])
                return {"high": high_us / 1000.0, "low": low_us / 1000.0} # Convert microseconds to milliseconds
            except (ValueError, IndexError) as e:
                print(f"!!! ERROR: Could not parse Arduino response: '{response}'. Error: {e}")
        
        # Fallback in case of error
        return {"high": high_ms, "low": low_ms}

    def write(self, data: any):
        pass

    def shutdown(self):
        pass
