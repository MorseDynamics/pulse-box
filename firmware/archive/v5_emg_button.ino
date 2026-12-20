// ============================================================================
//  Morse Dynamics Pulse Box -- EMG "button"
//  Clench -> the Arduino sends "TRIGGER".  Relax -> it sends "RELEASE".
//  The PC script (emg_to_space.py) turns those into spacebar presses, so it
//  works with Chrome's Dino game, Flappy Bird clones, or anything else that
//  uses the spacebar.
//
//  Wiring (see the wiring diagram):
//    AD8232 GND -> GND   3.3v -> 3.3V   OUTPUT -> A0   LO+ -> D11   LO- -> D10
//    (PULSE HAT v1 routes LO+ to D11 and LO- to D10.  The code treats them the same, so an
//     older hand-wired build with them swapped still works.)
// ============================================================================

const int SIG = A0;
const int LO_PLUS = 11;
const int LO_MINUS = 10;

// ---- the two numbers you might tune ----------------------------------------
int THRESHOLD = 30;          // how far the signal must jump above resting to count
                             // (raise it if it jumps on its own, lower it if you
                             //  have to clench really hard)
const bool PLOT = false;     // true = stream numbers for Tools > Serial Plotter
                             // to see your signal vs. the threshold line
// ----------------------------------------------------------------------------

const float REARM_FRACTION = 0.6;        // must relax below 60% of THRESHOLD before the next press
const unsigned long MIN_GAP_MS = 150;    // fastest possible repeat (about 6 presses a second)

float baseline = 512;   // slow average of your relaxed signal
float envelope = 0;     // fast, smoothed "how active is the muscle right now"
bool pressed = false;
unsigned long lastPress = 0;

void setup() {
  Serial.begin(115200);
  pinMode(LO_PLUS, INPUT);
  pinMode(LO_MINUS, INPUT);

  // Learn your resting level for 1 second -- stay relaxed while it starts.
  long sum = 0;
  for (int i = 0; i < 500; i++) { sum += analogRead(SIG); delay(2); }
  baseline = sum / 500.0;
  Serial.println("READY");
}

void loop() {
  // Electrode off (or plug not fully in) -> never press, tell the PC once a second.
  if (digitalRead(LO_PLUS) == HIGH || digitalRead(LO_MINUS) == HIGH) {
    if (pressed) { Serial.println("RELEASE"); pressed = false; }
    envelope = 0;
    static unsigned long lastMsg = 0;
    if (millis() - lastMsg > 1000) { Serial.println("LEADS_OFF"); lastMsg = millis(); }
    delay(2);
    return;
  }

  int v = analogRead(SIG);
  float deviation = abs(v - baseline);
  envelope += 0.15 * (deviation - envelope);        // smooth over ~15 ms

  bool relaxed = envelope < THRESHOLD * REARM_FRACTION;
  if (relaxed) {
    baseline += 0.002 * (v - baseline);             // only track the baseline while relaxed
  }

  if (!pressed && envelope > THRESHOLD && millis() - lastPress > MIN_GAP_MS) {
    Serial.println("TRIGGER");                      // clench started
    pressed = true;
    lastPress = millis();
  } else if (pressed && relaxed) {
    Serial.println("RELEASE");                      // clench ended
    pressed = false;
  }

  if (PLOT) {
    Serial.print("signal:");    Serial.print(envelope);
    Serial.print(" threshold:"); Serial.println(THRESHOLD);
  }
  delay(2);                                         // ~500 readings a second
}
