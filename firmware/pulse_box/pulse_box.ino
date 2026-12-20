// ============================================================================
//  Morse Dynamics Pulse Box -- EMG "button"                      firmware v9
//
//  Clench -> "TRIGGER".  Relax -> "RELEASE".
//  Works with:  Pulse Arcade (browser, docs/index.html)
//               emg_to_space.py (PC script, Chrome Dino / Flappy clones)
//
//  v9: held clenches no longer drop out. A steady held clench is quieter than the
//      first burst, so "let go" now needs the signal to stay low for 130 ms.
//  v8 added, for Pulse Arcade:
//    * a live signal stream (100 lines a second) for the on-screen EMG window
//    * sensitivity set from the browser ("Calibrate"), remembered in EEPROM
//  Everything the PC script needs is unchanged; it ignores the extra lines.
//
//  Serial protocol, 115200 baud, one message per line
//    out  READY            sensor settled, ready to use
//    out  V,9              firmware version
//    out  T,<n>            current threshold
//    out  W,<peak>,<env>   every 10 ms: biggest filtered swing, activity envelope
//    out  TRIGGER/RELEASE  clench started / ended
//    out  LEADS_OFF        an electrode is off (once a second)
//    in   THR <n>          set threshold (5..500), saved to EEPROM
//    in   RST              threshold back to the default
//    in   PING             replies V,9 and T,<n>
//
//  Wiring (PULSE HAT v1): OUTPUT -> A0, LO+ -> D11, LO- -> D10, 3.3V, GND
// ============================================================================
#include <EEPROM.h>

const int SIG = A0, LO_PLUS = 11, LO_MINUS = 10;

// ---- the numbers you might tune ---------------------------------------------
const int  DEFAULT_THRESHOLD = 30;  // used until you calibrate in Pulse Arcade
const bool PLOT = false;            // true = graph for Tools > Serial Plotter only
const int  MAINS_HZ = 50;           // 50 = Australia/UK/EU, 60 = USA/Canada
// ----------------------------------------------------------------------------

const int FW_VERSION = 9;
const float RELEASE_FRACTION = 0.38;   // let go below 38% of the threshold...
const unsigned long RELEASE_MS = 130;  // ...held for this long (bridges dips in a held clench)
const unsigned long MIN_GAP_MS = 150;
const unsigned long PERIOD_US = 1000;     // 1000 readings a second
const int STREAM_EVERY = 10;              // one W line per 10 readings = 100 a second
const byte EE_MAGIC = 0x5B;               // EEPROM byte 0 = magic, bytes 1-2 = threshold

int threshold = DEFAULT_THRESHOLD;

// 50/60 Hz notch filter (Q = 5, sample rate 1000 Hz)
float b0, b1, a1, a2;
float px1 = 0, px2 = 0, py1 = 0, py2 = 0;

float baseline = 0, envelope = 0, restLevel = 4;
bool pressed = false;
unsigned long lowSince = 0, armAt = 0;
unsigned long lastPress = 0, nextTick = 0;
int tickCount = 0;
float peakVal = 0;                        // biggest swing in the current 10 ms

char cmd[16];
byte cmdLen = 0;

float notch(float x) {
  float y = b0 * x + b1 * px1 + b0 * px2 - a1 * py1 - a2 * py2;
  px2 = px1; px1 = x; py2 = py1; py1 = y;
  return y;
}

void sendThreshold() { if (!PLOT) { Serial.print("T,"); Serial.println(threshold); } }
void sendVersion()   { if (!PLOT) { Serial.print("V,"); Serial.println(FW_VERSION); } }

void loadThreshold() {
  if (EEPROM.read(0) == EE_MAGIC) {
    int t;
    EEPROM.get(1, t);
    if (t >= 5 && t <= 500) threshold = t;
  }
}

void saveThreshold() {
  EEPROM.update(0, EE_MAGIC);
  EEPROM.put(1, threshold);               // put() only writes bytes that changed
}

void handleCommand() {
  cmd[cmdLen] = 0;
  if (strncmp(cmd, "THR ", 4) == 0) {
    int t = atoi(cmd + 4);
    if (t >= 5 && t <= 500) { threshold = t; saveThreshold(); }
    sendThreshold();
  } else if (strcmp(cmd, "RST") == 0) {
    threshold = DEFAULT_THRESHOLD; saveThreshold(); sendThreshold();
  } else if (strcmp(cmd, "PING") == 0) {
    sendVersion(); sendThreshold();
  }
  cmdLen = 0;
}

void readCommands() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { if (cmdLen > 0) handleCommand(); }
    else if (cmdLen < sizeof(cmd) - 1) cmd[cmdLen++] = c;
    else cmdLen = 0;                      // too long: throw it away
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LO_PLUS, INPUT);
  pinMode(LO_MINUS, INPUT);
  loadThreshold();

  float w0 = 2.0 * PI * MAINS_HZ / 1000.0;
  float alpha = sin(w0) / (2.0 * 5.0);
  float a0 = 1.0 + alpha;
  b0 = 1.0 / a0;
  b1 = -2.0 * cos(w0) / a0;
  a1 = b1;
  a2 = (1.0 - alpha) / a0;

  // settle the filter (stay relaxed ~1.5 s)
  float v0 = analogRead(SIG);
  px1 = px2 = py1 = py2 = baseline = v0;
  for (int i = 0; i < 1500; i++) {
    float f = notch(analogRead(SIG));
    baseline += 0.02 * (f - baseline);
    delayMicroseconds(900);
  }
  if (!PLOT) { Serial.println("READY"); sendVersion(); sendThreshold(); }
  nextTick = micros();
  armAt = millis() + 600;                         // let the filters settle before detecting
}

void loop() {
  while ((long)(micros() - nextTick) < 0) {}      // wait for the next 1 ms tick
  nextTick += PERIOD_US;
  readCommands();

  if (digitalRead(LO_PLUS) == HIGH || digitalRead(LO_MINUS) == HIGH) {
    if (pressed) { if (!PLOT) Serial.println("RELEASE"); pressed = false; }
    envelope = 0; peakVal = 0; tickCount = 0;
    static unsigned long lastMsg = 0;
    if (!PLOT && millis() - lastMsg > 1000) { Serial.println("LEADS_OFF"); lastMsg = millis(); }
    return;
  }

  float f = notch(analogRead(SIG));               // mains buzz removed
  baseline += 0.05 * (f - baseline);              // ignore slow drift
  float dev = f - baseline;
  float deviation = fabs(dev);
  envelope += 0.03 * (deviation - envelope);      // smooth
  if (deviation > fabs(peakVal)) peakVal = dev;

  if (millis() < armAt) {
    // warming up: no clench detection yet
  } else if (!pressed) {
    if (envelope < threshold * 0.5) restLevel += 0.001 * (envelope - restLevel);   // learn the resting level
    if (envelope > threshold && millis() - lastPress > MIN_GAP_MS) {
      if (!PLOT) Serial.println("TRIGGER");
      pressed = true; lastPress = millis(); lowSince = 0;
    }
  } else {
    float releaseLevel = max(threshold * RELEASE_FRACTION, restLevel * 1.7f);
    if (envelope < releaseLevel) {
      if (lowSince == 0) lowSince = millis();
      else if (millis() - lowSince >= RELEASE_MS) {
        if (!PLOT) Serial.println("RELEASE");
        pressed = false; lowSince = 0;
      }
    } else lowSince = 0;
  }

  if (++tickCount >= (PLOT ? 20 : STREAM_EVERY)) {
    tickCount = 0;
    if (PLOT) {
      Serial.print("signal:");     Serial.print(envelope);
      Serial.print(" threshold:"); Serial.print(threshold);
      Serial.print(" clench:");    Serial.println(pressed ? threshold * 2 : 0);
    } else {
      Serial.print("W,");
      Serial.print((int)peakVal);
      Serial.print(',');
      Serial.println((int)(envelope + 0.5));
    }
    peakVal = 0;
  }
}
