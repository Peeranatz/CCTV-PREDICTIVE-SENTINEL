/*
  sentinel_esp32.ino
  Basic ESP32 placeholder sketch for future hardware alert integration.
*/

const int LED_PIN = 2;

void setup() {
  pinMode(LED_PIN, OUTPUT);
  Serial.begin(115200);
}

void loop() {
  digitalWrite(LED_PIN, HIGH);
  delay(500);
  digitalWrite(LED_PIN, LOW);
  delay(500);
  Serial.println("sentinel-heartbeat");
}
