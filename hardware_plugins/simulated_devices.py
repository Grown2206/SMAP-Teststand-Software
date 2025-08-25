import time
import random
from backend.hardware_interface.abstract_devices import HardwareDevice

class SimulatedActuator(HardwareDevice):
    def initialize(self) -> None: print("Simulierter Aktor initialisiert.")
    def write(self, data: any) -> None: time.sleep(0.01)
    def read(self) -> str: return "OK"
    def shutdown(self) -> None: print("Simulierter Aktor heruntergefahren.")

class SimulatedSensor(HardwareDevice):
    def initialize(self) -> None: print("Simulierter Sensor initialisiert.")
    def read(self) -> bool: return True
    def write(self, data: any) -> None: pass
    def shutdown(self) -> None: print("Simulierter Sensor heruntergefahren.")

class SimulatedOscilloscope(HardwareDevice):
    def initialize(self) -> None: print("Simuliertes Oszilloskop initialisiert.")
    
    def read(self, target_high_ms: int, target_low_ms: int) -> dict:
        """
        Simuliert die Messung von High- und Low-Zeiten mit erhöhter Varianz und Fehlern.
        Gibt ein Dictionary mit den beiden Messwerten zurück.
        """
        # Erhöhte normale Fluktuation
        high_fluctuation = random.uniform(-4.0, 4.0)
        low_fluctuation = random.uniform(-3.0, 3.0)
        
        # 5% Wahrscheinlichkeit für einen signifikanten Ausreißer (Fehler)
        if random.random() < 0.05:
            # Zufällige Wahl, ob der Fehler positiv (zu lang) oder negativ (zu kurz) ist
            if random.choice([True, False]):
                print("-> SIMULIERTER FEHLER: Positiver Ausreißer")
                high_fluctuation += random.uniform(20, 50) # Deutlich längere Zeit
            else:
                print("-> SIMULIERTER FEHLER: Negativer Ausreißer")
                high_fluctuation -= random.uniform(10, 20) # Deutlich kürzere Zeit

        # Stellt sicher, dass die Zeit nicht negativ wird
        measured_high = max(0, target_high_ms + high_fluctuation)
        measured_low = max(0, target_low_ms + low_fluctuation)

        return {
            "high": measured_high,
            "low": measured_low
        }

    def write(self, data: any) -> None: pass
    def shutdown(self) -> None: print("Simuliertes Oszilloskop heruntergefahren.")

# KORREKTUR: Die `read`-Methode in der abstrakten Klasse anpassen
from backend.hardware_interface.abstract_devices import HardwareDevice as AbstractHW
from typing import Any
AbstractHW.read = lambda self, **kwargs: Any
