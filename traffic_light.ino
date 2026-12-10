const int PIN_CAR_RED = 2;
const int PIN_CAR_YELLOW = 3;
const int PIN_CAR_GREEN = 4;
const int PIN_PED_RED = 5;
const int PIN_PED_GREEN = 6;
const int PIN_PED_BTN = 7;
const int PIN_PROX_SENSOR = 8;

bool isManualMode = false;
int currentPhase = 1; // 1: Авто Зеленый, 2: Авто Желтый, 3: Пешеход Зеленый
bool pedRequest = false;
unsigned long phaseStartTime = 0;
unsigned long pedPressTime = 0;

void setup() {
  Serial.begin(9600);
  pinMode(PIN_CAR_RED, OUTPUT);
  pinMode(PIN_CAR_YELLOW, OUTPUT);
  pinMode(PIN_CAR_GREEN, OUTPUT);
  pinMode(PIN_PED_RED, OUTPUT);
  pinMode(PIN_PED_GREEN, OUTPUT);

  pinMode(PIN_PED_BTN, INPUT_PULLUP);
  pinMode(PIN_PROX_SENSOR, INPUT);

  applyPhase(1);
  phaseStartTime = millis();
}

void applyPhase(int phase) {
  currentPhase = phase;
  digitalWrite(PIN_CAR_RED, LOW);
  digitalWrite(PIN_CAR_YELLOW, LOW);
  digitalWrite(PIN_CAR_GREEN, LOW);
  digitalWrite(PIN_PED_RED, LOW);
  digitalWrite(PIN_PED_GREEN, LOW);

  if (phase == 1) {
    digitalWrite(PIN_CAR_GREEN, HIGH);
    digitalWrite(PIN_PED_RED, HIGH);
  } else if (phase == 2) {
    digitalWrite(PIN_CAR_YELLOW, HIGH);
    digitalWrite(PIN_PED_RED, HIGH);
  } else if (phase == 3) {
    digitalWrite(PIN_CAR_RED, HIGH);
    digitalWrite(PIN_PED_GREEN, HIGH);
  }
}

void loop() {
  if (Serial.available() > 0) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    if (cmd == "MODE:AUTO") {
      isManualMode = false;
      phaseStartTime = millis();
    } else if (cmd == "MODE:MANUAL") {
      isManualMode = true;
    } else if (cmd == "PHASE:1" && isManualMode) {
      applyPhase(1);
    } else if (cmd == "PHASE:2" && isManualMode) {
      applyPhase(2);
    } else if (cmd == "PHASE:3" && isManualMode) {
      applyPhase(3);
    }
  }

  bool carDetected = (digitalRead(PIN_PROX_SENSOR) == HIGH);
  if (digitalRead(PIN_PED_BTN) == LOW && !pedRequest && currentPhase == 1) {
    pedRequest = true;
    pedPressTime = millis();
  }

  if (!isManualMode) {
    unsigned long elapsed = millis() - phaseStartTime;

    if (currentPhase == 1) {
      if (pedRequest) {
        if (millis() - pedPressTime >= 3000) {
          applyPhase(2);
          phaseStartTime = millis();
        }
      } else if (elapsed >= 15000) {
        applyPhase(2);
        phaseStartTime = millis();
      }
    } else if (currentPhase == 2) {
      if (elapsed >= 2000) {
        applyPhase(3);
        pedRequest = false;
        phaseStartTime = millis();
      }
    } else if (currentPhase == 3) {
      if (elapsed >= 5000) {
        applyPhase(1);
        phaseStartTime = millis();
      }
    }
  }

  Serial.print("DATA:");
  Serial.print(carDetected ? 1 : 0);
  Serial.print(",");
  Serial.print(pedRequest ? 1 : 0);
  Serial.print(",");
  Serial.println(currentPhase);

  delay(500);
}
