// SMAP v2.8 - Arduino Controller Sketch
// Beinhaltet jetzt einen STATUS-Befehl zur Live-Abfrage von Pin-Zuständen.

const int MAX_COMMAND_LENGTH = 128; // Erhöht für potenziell längere STATUS-Befehle
char command[MAX_COMMAND_LENGTH];

void setup() {
  Serial.begin(115200); // Stellen Sie sicher, dass dies mit Ihrer config.json übereinstimmt
  Serial.println("Arduino SMAP Controller Ready.");
}

void loop() {
  if (Serial.available() > 0) {
    int bytesRead = Serial.readBytesUntil('\n', command, MAX_COMMAND_LENGTH - 1);
    command[bytesRead] = '\0';
    processCommand(command);
  }
}

void processCommand(char* cmd) {
  char* commandType = strtok(cmd, ":");

  if (strcmp(commandType, "SET") == 0) {
    int pin = atoi(strtok(NULL, ":"));
    int state = atoi(strtok(NULL, ":"));
    pinMode(pin, OUTPUT);
    digitalWrite(pin, state);
    Serial.println("OK");
  } 
  else if (strcmp(commandType, "CYCLE") == 0) {
    long high_ms = atol(strtok(NULL, ":"));
    long low_ms = atol(strtok(NULL, ":"));
    int actuator_pin = atoi(strtok(NULL, ":"));
    int sensor_pin = atoi(strtok(NULL, ":"));

    pinMode(actuator_pin, OUTPUT);
    pinMode(sensor_pin, INPUT_PULLUP);

    digitalWrite(actuator_pin, HIGH);
    unsigned long measuredHigh_us = pulseIn(sensor_pin, HIGH, high_ms * 2000);
    delay(high_ms);

    digitalWrite(actuator_pin, LOW);
    unsigned long measuredLow_us = pulseIn(sensor_pin, LOW, low_ms * 2000);
    delay(low_ms);

    Serial.print("DATA:HIGH=");
    Serial.print(measuredHigh_us);
    Serial.print(",LOW=");
    Serial.println(measuredLow_us);
  }
  else if (strcmp(commandType, "STATUS") == 0) {
    // NEU: Befehl zum Abfragen des Pin-Status
    // Erwartet: STATUS:<pin1>:<pin2>:...
    Serial.print("IO:");
    char* pinStr = strtok(NULL, ":");
    bool first = true;
    while (pinStr != NULL) {
      if (!first) {
        Serial.print(",");
      }
      int pin = atoi(pinStr);
      // Liest den aktuellen Zustand des Pins (funktioniert für INPUT und OUTPUT)
      int state = digitalRead(pin);
      Serial.print(pin);
      Serial.print("=");
      Serial.print(state);
      pinStr = strtok(NULL, ":");
      first = false;
    }
    Serial.println("");
  }
  else {
    Serial.println("ERROR:Unknown command");
  }
}
