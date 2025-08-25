from abc import ABC, abstractmethod
from typing import Any

class HardwareDevice(ABC):
    """
    Abstrakte Basisklasse, die die gemeinsame Schnittstelle für alle
    Hardware-Geräte im Prüfstand definiert (z.B. Aktoren, Sensoren).
    """

    @abstractmethod
    def initialize(self) -> None:
        """Initialisiert die Hardware-Komponente."""
        pass

    @abstractmethod
    def read(self) -> Any:
        """Liest einen Wert von der Hardware."""
        pass

    @abstractmethod
    def write(self, data: Any) -> None:
        """Schreibt einen Wert oder Befehl an die Hardware."""
        pass

    @abstractmethod
    def shutdown(self) -> None:
        """Fährt die Hardware-Komponente sicher herunter."""
        pass
