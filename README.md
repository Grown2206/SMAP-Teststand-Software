# SMAP v4.0 - Schalt-Magnet-Analyse-Prüfstand

**SMAP v4.0** ist eine moderne Webanwendung zur Steuerung, Überwachung und Analyse von automatisierten Dauertests und Kraftmessungen für mechatronische Komponenten. Die Software bietet eine intuitive Benutzeroberfläche, flexible Hardware-Anbindung und eine leistungsstarke Backend-Infrastruktur.

![Logo](frontend/assets/logo.png)

---

## ✨ Hauptfunktionen

-   **Modulare Hardware-Anbindung:** Unterstützt den Betrieb mit Arduino für Dauertests, einem digitalen Kraftmessgerät für Präzisionsmessungen oder einem reinen Simulationsmodus für Tests ohne physische Hardware.
-   **Umfassende Teststeuerung:** Erstellen und verwalten Sie komplexe Testvorlagen oder starten Sie schnelle manuelle Testläufe.
-   **Live-Datenvisualisierung:**
    -   **Digitaler Zwilling:** Eine Echtzeit-3D-Visualisierung zeigt den Status der angeschlossenen Aktoren direkt im Dashboard an.
    -   **Live-Charts:** Verfolgen Sie Schaltzeiten und Kraftverläufe in Echtzeit während der Messung.
-   **Intelligente Anomalieerkennung:** Das System erkennt automatisch Abweichungen von Normwerten basierend auf festen Grenzwerten und statistischen Abweichungen (Standardabweichung).
-   **Automatisierte Berichterstellung:** Generieren Sie mit einem Klick professionelle Prüfberichte in den Formaten **PDF**, **DOCX** und **CSV**, inklusive aller Stammdaten, Statistiken und Diagramme.
-   **Datenmanagement:** Verwalten Sie Testkomponenten, Testvorlagen und ein durchsuchbares Archiv aller durchgeführten Testläufe.

---

## 🛠️ Technologiestack

-   **Backend:** Python 3 mit **FastAPI** für eine performante API.
-   **Datenbank:** **SQLAlchemy** ORM mit einer lokalen **SQLite**-Datenbank.
-   **Frontend:** Vanilla **JavaScript (ES6)**, **HTML5**, **CSS3**.
-   **Visualisierung:**
    -   **Chart.js** für 2D-Diagramme.
    -   **Three.js** für den digitalen Zwilling.
-   **Hardware-Kommunikation:** **Pyserial** für die Anbindung von Arduino und Kraftmessgeräten.
-   **Berichterstellung:** `python-docx-template` und `reportlab`.

---

## 🚀 Setup & Start

### Voraussetzungen

-   Python 3.8+
-   Ein Webbrowser (z. B. Chrome, Firefox)
-   (Optional) Angeschlossene Hardware (Arduino, Kraftmessgerät) an den in `config.json` definierten COM-Ports.

### Installationsanleitung

1.  **Repository klonen:**
    ```bash
    git clone [https://github.com/DEIN-BENUTZERNAME/DEIN-REPOSITORY.git](https://github.com/DEIN-BENUTZERNAME/DEIN-REPOSITORY.git)
    cd DEIN-REPOSITORY
    ```

2.  **Python-Abhängigkeiten installieren:**
    Es wird empfohlen, eine virtuelle Umgebung zu verwenden.
    ```bash
    python -m venv venv
    source venv/bin/activate  # Auf Windows: venv\Scripts\activate
    pip install -r requirements.txt
    ```

3.  **Hardware konfigurieren (optional):**
    Passen Sie die `config.json`-Datei an, um den Betriebsmodus (`arduino`, `force_gauge` oder `simulated`) und die korrekten COM-Ports für Ihre Hardware festzulegen.

4.  **Anwendung starten:**
    Führen Sie das Hauptskript aus. Der Server wird gestartet und ein Browserfenster öffnet sich automatisch.
    ```bash
    python main.py
    ```

5.  **Anwendung öffnen:**
    Die Benutzeroberfläche ist unter `http://127.0.0.1:8000` erreichbar.