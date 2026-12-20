// Pulse Box debug: prints the raw readings 5 times a second.
// Open Serial Monitor at 115200.
//   LO+ / LO-  : 0 = electrode connected, 1 = electrode off
//   A0         : raw signal, 0-1023 (resting is usually ~300-600 and wiggles)
const int SIG = A0, LO_PLUS = 11, LO_MINUS = 10;

void setup() {
  Serial.begin(115200);
  pinMode(LO_PLUS, INPUT);
  pinMode(LO_MINUS, INPUT);
}

void loop() {
  Serial.print("LO+ (D11): "); Serial.print(digitalRead(LO_PLUS));
  Serial.print("   LO- (D10): "); Serial.print(digitalRead(LO_MINUS));
  Serial.print("   A0: "); Serial.println(analogRead(SIG));
  delay(200);
}
