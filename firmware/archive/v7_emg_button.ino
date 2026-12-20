// ============================================================================
//  Morse Dynamics Pulse Box -- EMG "button"   v7 (mains-hum filter)
//  Clench -> "TRIGGER".  Relax -> "RELEASE".  emg_to_space.py turns those into
//  spacebar presses for the Dino game / Flappy Bird.
//
//  v7: reads exactly 1000 times a second and removes the 50 Hz buzz from the
//  mains power (Australia/UK/NZ/EU).  In the USA/Canada set MAINS_HZ to 60.
//
//  Wiring (PULSE HAT v1): OUTPUT -> A0, LO+ -> D11, LO- -> D10, 3.3V, GND
// ============================================================================

const int SIG = A0, LO_PLUS = 11, LO_MINUS = 10;

// ---- the numbers you might tune ---------------------------------------------
int   THRESHOLD = 30;        // how big the clench must be (see Serial Plotter)
const bool PLOT = true;      // true = graph for Tools > Serial Plotter
                             // false = TRIGGER/RELEASE for the Dino game script
const int  MAINS_HZ = 50;    // 50 = Australia/UK/EU, 60 = USA/Canada
// ----------------------------------------------------------------------------

const float REARM_FRACTION = 0.6;
const unsigned long MIN_GAP_MS = 150;
const unsigned long PERIOD_US = 1000;     // 1000 readings a second

// notch filter coefficients (Q = 5, sample rate 1000 Hz)
float b0, b1, a1, a2;
float px1 = 0, px2 = 0, py1 = 0, py2 = 0;

float baseline = 0, envelope = 0;
bool pressed = false;
unsigned long lastPress = 0, nextTick = 0;
int plotCount = 0;

float notch(float x) {
  float y = b0 * x + b1 * px1 + b0 * px2 - a1 * py1 - a2 * py2;
  px2 = px1; px1 = x; py2 = py1; py1 = y;
  return y;
}

void setup() {
  Serial.begin(115200);
  pinMode(LO_PLUS, INPUT);
  pinMode(LO_MINUS, INPUT);

  float w0 = 2.0 * PI * MAINS_HZ / 1000.0;
  float alpha = sin(w0) / (2.0 * 5.0);
  float a0 = 1.0 + alpha;
  b0 = 1.0 / a0;
  b1 = -2.0 * cos(w0) / a0;
  a1 = b1;
  a2 = (1.0 - alpha) / a0;

  // settle the filter and learn the resting level (stay relaxed ~1.5 s)
  float v0 = analogRead(SIG);
  px1 = px2 = py1 = py2 = baseline = v0;
  for (int i = 0; i < 1500; i++) {
    float f = notch(analogRead(SIG));
    baseline += 0.02 * (f - baseline);
    delayMicroseconds(900);
  }
  if (!PLOT) Serial.println("READY");
  nextTick = micros();
}

void loop() {
  while ((long)(micros() - nextTick) < 0) {}      // wait for the next 1 ms tick
  nextTick += PERIOD_US;

  if (digitalRead(LO_PLUS) == HIGH || digitalRead(LO_MINUS) == HIGH) {
    if (pressed) { if (!PLOT) Serial.println("RELEASE"); pressed = false; }
    envelope = 0;
    static unsigned long lastMsg = 0;
    if (!PLOT && millis() - lastMsg > 1000) { Serial.println("LEADS_OFF"); lastMsg = millis(); }
    return;
  }

  float f = notch(analogRead(SIG));               // hum removed
  baseline += 0.05 * (f - baseline);              // ignore slow drift
  float deviation = fabs(f - baseline);
  envelope += 0.03 * (deviation - envelope);      // smooth over ~30 ms

  bool relaxed = envelope < THRESHOLD * REARM_FRACTION;
  if (!pressed && envelope > THRESHOLD && millis() - lastPress > MIN_GAP_MS) {
    if (!PLOT) Serial.println("TRIGGER");
    pressed = true; lastPress = millis();
  } else if (pressed && relaxed) {
    if (!PLOT) Serial.println("RELEASE");
    pressed = false;
  }

  if (PLOT && ++plotCount >= 20) {                // 50 graph points a second
    plotCount = 0;
    Serial.print("signal:");     Serial.print(envelope);
    Serial.print(" threshold:"); Serial.print(THRESHOLD);
    Serial.print(" clench:");    Serial.println(pressed ? THRESHOLD * 2 : 0);
  }
}
