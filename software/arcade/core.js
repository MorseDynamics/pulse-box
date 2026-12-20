"use strict";
// ============================================================================
//  Pulse Arcade -- core: screen, input, Pulse Box link, live EMG, sound, scenes
//  Morse Dynamics. MIT licence.
// ============================================================================

// ---------------------------------------------------------------- constants
const W = 1280, H = 720;              // logical canvas size
const GH = 560;                       // game area height (live EMG window below it)
const SCOPE_Y = 560, SCOPE_H = 160;
const COL = {
  bg0: "#070a12", bg1: "#0c1120", panel: "#111829", panel2: "#16203a", line: "#1e2840", grid: "#18223a",
  ink: "#eef2ff", muted: "#8a94ad", dim: "#5b6580",
  red: "#ff3b4e", redDeep: "#9e1b2a", cyan: "#35e0ff", gold: "#ffc845", green: "#3ddc84", violet: "#8b7bff", orange: "#ff8a3d",
};
const FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";

// ---------------------------------------------------------------- small helpers
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const rand = (a, b) => a + Math.random() * (b - a);
const randi = (a, b) => Math.floor(rand(a, b + 1));
const pick = arr => arr[Math.floor(Math.random() * arr.length)];
const easeOut = t => 1 - Math.pow(1 - clamp(t, 0, 1), 3);
const easeInOut = t => { t = clamp(t, 0, 1); return t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
const easeBack = t => { t = clamp(t, 0, 1); const c = 1.7; return 1 + (c + 1) * Math.pow(t - 1, 3) + c * Math.pow(t - 1, 2); };
const now = () => performance.now() / 1000;
const $ = id => document.getElementById(id);

// ---------------------------------------------------------------- saved data (best scores, settings)
const Store = {
  key: "pulseArcade.v1", data: {},
  load() { try { this.data = JSON.parse(localStorage.getItem(this.key)) || {}; } catch (e) { this.data = {}; } },
  save() { try { localStorage.setItem(this.key, JSON.stringify(this.data)); } catch (e) {} },
  get(k, d) { return k in this.data ? this.data[k] : d; },
  set(k, v) { this.data[k] = v; this.save(); },
  best(id) { return this.get("best." + id, null); },
  // lowerIsBetter for times. Returns true if it is a new best.
  submit(id, score, lowerIsBetter = false) {
    const b = this.best(id);
    if (b === null || (lowerIsBetter ? score < b : score > b)) { this.set("best." + id, score); return true; }
    return false;
  },
};
Store.load();

// ---------------------------------------------------------------- sound (synthesised, no files)
const Sfx = {
  ctx: null, master: null, on: Store.get("sound", true),
  unlock() {
    if (this.ctx) { if (this.ctx.state === "suspended") this.ctx.resume(); return; }
    try {
      this.ctx = new (window.AudioContext || window.webkitAudioContext)();
      this.master = this.ctx.createGain(); this.master.gain.value = this.on ? 0.5 : 0; this.master.connect(this.ctx.destination);
    } catch (e) { this.ctx = null; }
  },
  setOn(v) { this.on = v; Store.set("sound", v); if (this.master) this.master.gain.value = v ? 0.5 : 0; },
  tone(freq, dur, { type = "sine", vol = 0.25, slide = 0, delay = 0, attack = 0.005 } = {}) {
    if (!this.ctx || !this.on) return;
    const t0 = this.ctx.currentTime + delay, o = this.ctx.createOscillator(), g = this.ctx.createGain();
    o.type = type; o.frequency.setValueAtTime(freq, t0);
    if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(30, freq + slide), t0 + dur);
    g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(vol, t0 + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    o.connect(g); g.connect(this.master); o.start(t0); o.stop(t0 + dur + 0.02);
  },
  noise(dur, { vol = 0.3, freq = 900, delay = 0 } = {}) {
    if (!this.ctx || !this.on) return;
    const t0 = this.ctx.currentTime + delay, n = Math.floor(this.ctx.sampleRate * dur);
    const buf = this.ctx.createBuffer(1, n, this.ctx.sampleRate), d = buf.getChannelData(0);
    for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / n);
    const s = this.ctx.createBufferSource(), f = this.ctx.createBiquadFilter(), g = this.ctx.createGain();
    s.buffer = buf; f.type = "lowpass"; f.frequency.value = freq; g.gain.value = vol;
    s.connect(f); f.connect(g); g.connect(this.master); s.start(t0);
  },
  jump() { this.tone(420, 0.12, { type: "square", vol: 0.08, slide: 380 }); },
  flap() { this.tone(520, 0.08, { type: "triangle", vol: 0.16, slide: 260 }); },
  point() { this.tone(880, 0.07, { type: "square", vol: 0.07 }); this.tone(1320, 0.09, { type: "square", vol: 0.06, delay: 0.06 }); },
  coin() { this.tone(1046, 0.06, { type: "triangle", vol: 0.15 }); this.tone(1568, 0.12, { type: "triangle", vol: 0.13, delay: 0.05 }); },
  crash() { this.noise(0.45, { vol: 0.5, freq: 700 }); this.tone(160, 0.4, { type: "sawtooth", vol: 0.12, slide: -110 }); },
  select() { this.tone(660, 0.06, { type: "triangle", vol: 0.14 }); this.tone(990, 0.1, { type: "triangle", vol: 0.12, delay: 0.05 }); },
  tick() { this.tone(1200, 0.03, { type: "square", vol: 0.04 }); },
  count() { this.tone(600, 0.12, { type: "square", vol: 0.09 }); },
  go() { this.tone(900, 0.25, { type: "square", vol: 0.1 }); },
  good() { [523, 659, 784, 1046].forEach((f, i) => this.tone(f, 0.16, { type: "triangle", vol: 0.13, delay: i * 0.07 })); },
  bad() { this.tone(220, 0.18, { type: "sawtooth", vol: 0.1, slide: -60 }); },
  levelUp() { [660, 880, 1320].forEach((f, i) => this.tone(f, 0.12, { type: "square", vol: 0.07, delay: i * 0.08 })); },
  bell() { [1318, 1975, 2637].forEach((f, i) => this.tone(f, 1.6 - i * 0.3, { type: "sine", vol: 0.2 / (i + 1), attack: 0.002 })); },
};
// continuous Morse tone while the muscle is held
const MorseTone = {
  o: null, g: null,
  start() {
    if (!Sfx.ctx || !Sfx.on || this.o) return;
    this.o = Sfx.ctx.createOscillator(); this.g = Sfx.ctx.createGain();
    this.o.type = "sine"; this.o.frequency.value = 650; this.g.gain.value = 0.0001;
    this.o.connect(this.g); this.g.connect(Sfx.master); this.o.start();
    this.g.gain.exponentialRampToValueAtTime(0.18, Sfx.ctx.currentTime + 0.01);
  },
  stop() {
    if (!this.o) return;
    const o = this.o, g = this.g, t = Sfx.ctx.currentTime;
    g.gain.cancelScheduledValues(t); g.gain.setValueAtTime(g.gain.value, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.02);
    o.stop(t + 0.04); this.o = this.g = null;
  },
};

// ---------------------------------------------------------------- the one button
// Raw down/up come from the box (TRIGGER/RELEASE), the space bar or a screen press.
// A press that starts within `rearm` seconds of a release only counts if it is still
// held when that time is up: this drops the little blips as a muscle relaxes.
const Input = {
  raw: false, held: false, releasedAt: -9, pendingSince: null, pressAt: 0, rawDownAt: 0, source: "none", lastSource: "none",
  rearm: 0.22,
  down(src) {
    Sfx.unlock();
    if (this.raw) return;
    this.raw = true; this.source = src; this.lastSource = src; this.rawDownAt = now();
    if (now() - this.releasedAt > this.rearm) this._press(this.rawDownAt); else this.pendingSince = this.rawDownAt;
  },
  // t = when the muscle actually let go (the detector back-dates it)
  up(t) {
    if (!this.raw) return;
    const tr = Math.min(t === undefined ? now() : t, now());
    this.raw = false; this.pendingSince = null;
    if (this.held) {
      this.held = false; this.releasedAt = tr;
      Scenes.dispatch("onRelease", Math.max(0, tr - this.pressAt));
    }
  },
  tick() {
    if (this.pendingSince !== null && now() - this.releasedAt > this.rearm) this._press(this.pendingSince);
  },
  _press(t) {
    this.pendingSince = null; this.held = true; this.pressAt = Math.max(t, now() - 0.05);
    Scenes.dispatch("onPress", { t, source: this.source });
  },
  reset() { this.raw = false; this.held = false; this.pendingSince = null; },
};

// ---------------------------------------------------------------- live EMG data (100 samples a second)
const Wave = {
  N: 700, peak: new Float32Array(700), env: new Float32Array(700), held: new Uint8Array(700), sim: new Uint8Array(700),
  head: 0, count: 0, lastSample: -9, simEnv: 0, simAmp: 0, simLevel: 1, simAccum: 0,
  push(p, e, isSim) {
    this.peak[this.head] = p; this.env[this.head] = e; this.held[this.head] = Input.held ? 1 : 0; this.sim[this.head] = isSim ? 1 : 0;
    this.head = (this.head + 1) % this.N; this.count = Math.min(this.N, this.count + 1);
    this.lastSample = now();
  },
  at(i) { const k = (this.head - 1 - i + this.N * 2) % this.N; return k; },   // i = 0 is the newest
  latestEnv() { return this.count ? this.env[this.at(0)] : 0; },
  live() { return now() - this.lastSample < 0.5; },
  // Without a v8 box, holding Space draws a simulated muscle signal so the window still explains itself.
  simulate(dt) {
    if (Box.port) { this.simAccum = 0; return; }
    this.simAccum += dt;
    const thr = Box.threshold;
    while (this.simAccum >= 0.01) {
      this.simAccum -= 0.01;
      const target = Input.raw ? thr * this.simLevel : thr * 0.12;
      this.simEnv += (target - this.simEnv) * (Input.raw ? 0.18 : 0.12);
      const amp = this.simEnv * 1.9;
      const p = (Math.random() * 2 - 1) * amp * (0.55 + Math.random() * 0.45);
      this.push(p, this.simEnv * (0.92 + Math.random() * 0.16), true);
    }
  },
};

// ---------------------------------------------------------------- clench detector (used when the box streams its signal)
// The box's own TRIGGER/RELEASE let go as soon as the signal dips, and a steady held
// clench is quieter than the first burst, so holds kept dropping out. With the live
// signal we decide here instead: press as soon as activity crosses the trigger, but only
// let go once it has stayed low for RELEASE_S. The release is back-dated to when it
// first went low, so dot/dash timing in Morse stays accurate.
const Detect = {
  on: false, s: 0, below: null, rest: 4, RELEASE_S: 0.13,
  releaseLevel() { return Math.max(Box.threshold * 0.38, this.rest * 1.7); },
  sample(e) {
    const thr = Box.threshold, t = now();
    this.s += (e - this.s) * 0.5;
    if (!this.on) {
      if (this.s < thr * 0.5) this.rest += (this.s - this.rest) * 0.01;
      if (this.s > thr) { this.on = true; this.below = null; Input.down("box"); }
    } else if (this.s < this.releaseLevel()) {
      if (this.below === null) this.below = t;
      else if (t - this.below >= this.RELEASE_S) { this.on = false; Input.up(this.below); this.below = null; }
    } else this.below = null;
  },
  tick() { if (this.on && now() - Wave.lastSample > 0.3) this.reset(); },
  reset() { if (this.on) Input.up(); this.on = false; this.below = null; },
};

// ---------------------------------------------------------------- the Pulse Box over Web Serial
const Box = {
  port: null, reader: null, writer: null, relTimer: null, state: "off", version: 0, threshold: 30, streaming: false,
  readyAt: 0, lastLeadsOff: -9, lastLine: 0, plotMode: false,
  supported: "serial" in navigator,
  async connect() {
    Sfx.unlock();
    UI.err("");
    try {
      this.port = await navigator.serial.requestPort();
      await this.port.open({ baudRate: 115200 });
    } catch (e) {
      this.port = null;
      if (e && e.name === "NotFoundError") return;                     // picker closed
      UI.err(e && (e.name === "InvalidStateError" || /open|access|busy|in use/i.test(e.message || ""))
        ? "The box is busy. Close the Arduino app's Serial Monitor/Plotter and the Play Dino window, then connect again."
        : "Couldn't connect: " + (e && e.message ? e.message : e));
      return;
    }
    this.state = "starting"; this.version = 0; this.streaming = false; this.plotMode = false; this.readyAt = 0;
    Wave.count = 0; Wave.head = 0;
    try { this.writer = this.port.writable.getWriter(); } catch (e) { this.writer = null; }
    UI.refresh(); Toasts.show("Box connected: keep your arm relaxed for 2 seconds", COL.cyan);
    this.readLoop();
    setTimeout(() => { if (this.port && this.state === "starting") this.send("PING"); }, 3500);
  },
  async disconnect() {
    try { if (this.reader) await this.reader.cancel(); } catch (e) {}
  },
  async send(text) {
    if (!this.writer) return;
    try { await this.writer.write(new TextEncoder().encode(text + "\n")); } catch (e) {}
  },
  async readLoop() {
    const port = this.port, dec = new TextDecoderStream();
    const piped = port.readable.pipeTo(dec.writable).catch(() => {});
    this.reader = dec.readable.getReader();
    let buf = "";
    try {
      for (;;) {
        const { value, done } = await this.reader.read();
        if (done) break;
        buf += value;
        if (buf.length > 4096) buf = buf.slice(-512);
        let i;
        while ((i = buf.indexOf("\n")) >= 0) { this.handleLine(buf.slice(0, i).trim()); buf = buf.slice(i + 1); }
      }
    } catch (e) { /* unplugged */ }
    try { this.reader.releaseLock(); } catch (e) {}
    try { if (this.writer) this.writer.releaseLock(); } catch (e) {}
    await piped;
    try { await port.close(); } catch (e) {}
    this.port = null; this.reader = null; this.writer = null; this.state = "off"; this.streaming = false;
    Input.up(); UI.refresh(); Toasts.show("Box disconnected", COL.gold);
  },
  handleLine(line) {
    if (!line) return;
    this.lastLine = now();
    const c = line.charCodeAt(0);
    if (c === 87 /* W */ && line[1] === ",") {
      const a = line.split(",");
      const p = +a[1], e = +a[2];
      if (isFinite(p) && isFinite(e)) {
        if (!this.streaming) { this.streaming = true; if (Input.source === "box") Input.up(); UI.refresh(); }
        if (this.state === "starting" || this.state === "leadsoff") { this.state = "ready"; UI.refresh(); }
        Wave.push(p, e, false);
        Detect.sample(e);
      }
      return;
    }
    if (line === "TRIGGER") {
      if (this.state !== "ready") { this.state = "ready"; UI.refresh(); }
      if (!this.streaming) { if (this.relTimer) { clearTimeout(this.relTimer); this.relTimer = null; } else Input.down("box"); }
    } else if (line === "RELEASE") {
      // older box code lets go on every little dip: wait a moment and ignore the
      // release if the clench comes straight back (keeps held clenches held)
      if (!this.streaming && !this.relTimer) {
        const t = now();
        this.relTimer = setTimeout(() => { this.relTimer = null; Input.up(t); }, 160);
      }
    }
    else if (line === "READY") { this.state = "ready"; this.readyAt = now(); UI.refresh(); Toasts.show("Box ready: clench to play", COL.green); }
    else if (line === "LEADS_OFF") { Detect.reset(); if (this.relTimer) { clearTimeout(this.relTimer); this.relTimer = null; Input.up(); } this.lastLeadsOff = now(); if (this.state !== "leadsoff") { this.state = "leadsoff"; UI.refresh(); } }
    else if (line.startsWith("V,")) { this.version = +line.slice(2) || 0; if (this.state === "starting") { this.state = "ready"; } UI.refresh(); }
    else if (line.startsWith("T,")) { const t = +line.slice(2); if (t > 0) { this.threshold = t; Scenes.dispatch("onThreshold", t); } }
    else if (line.startsWith("signal:")) { if (!this.plotMode) { this.plotMode = true; UI.err("Your box is in Serial Plotter mode. Set PLOT = false in the Arduino code and upload it again."); } }
  },
  tick() {
    if (this.state === "leadsoff" && now() - this.lastLeadsOff > 1.6) { this.state = "ready"; UI.refresh(); }
    if (this.streaming && now() - Wave.lastSample > 2 && this.port) { this.streaming = false; UI.refresh(); }
  },
  get connected() { return !!this.port; },
  // what the live window should show
  get mode() { return this.port ? (this.streaming ? "live" : "button") : "sim"; },
};

// ---------------------------------------------------------------- toasts (little messages at the top of the screen)
const Toasts = {
  list: [],
  show(text, color = COL.ink, dur = 2.6) { this.list.push({ text, color, t: now(), dur }); if (this.list.length > 3) this.list.shift(); },
  draw(g) {
    const t = now();
    this.list = this.list.filter(m => t - m.t < m.dur);
    let y = 18;
    for (const m of this.list) {
      const age = t - m.t, a = Math.min(1, age / 0.2, (m.dur - age) / 0.35);
      g.save(); g.globalAlpha = clamp(a, 0, 1);
      g.font = `600 17px ${FONT}`;
      const w = g.measureText(m.text).width + 40, x = W / 2 - w / 2, yy = y - (1 - easeOut(age / 0.25)) * 14;
      rrect(g, x, yy, w, 38, 19); g.fillStyle = "rgba(10,14,26,.92)"; g.fill();
      g.strokeStyle = m.color; g.lineWidth = 1.5; g.stroke();
      g.fillStyle = COL.ink; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(m.text, W / 2, yy + 19.5);
      g.restore(); y += 46;
    }
  },
};

// ---------------------------------------------------------------- drawing helpers
function rrect(g, x, y, w, h, r) {
  r = Math.min(r, w / 2, h / 2);
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
function text(g, s, x, y, { size = 20, weight = 600, color = COL.ink, align = "center", base = "middle", spacing = 0, alpha = 1 } = {}) {
  g.save(); g.globalAlpha *= alpha; g.font = `${weight} ${size}px ${FONT}`; g.fillStyle = color; g.textAlign = align; g.textBaseline = base;
  if (spacing && "letterSpacing" in g) g.letterSpacing = spacing + "px";
  g.fillText(s, x, y); g.restore();
}
function glowCircle(g, x, y, r, color, alpha = 0.35) {
  const gr = g.createRadialGradient(x, y, 0, x, y, r);
  gr.addColorStop(0, color); gr.addColorStop(1, "rgba(0,0,0,0)");
  g.save(); g.globalAlpha = alpha; g.fillStyle = gr; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill(); g.restore();
}
function hexA(hex, a) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16 & 255},${n >> 8 & 255},${n & 255},${a})`;
}
// heartbeat shape (0..1 phase) used by the ground line, the logo, etc.
function ecg(p) {
  p = ((p % 1) + 1) % 1;
  if (p < 0.70) return 0;
  const q = (p - 0.70) / 0.30 * 100;
  if (q < 10) return -0.12 * Math.sin(q / 10 * Math.PI);
  if (q < 16) return 0;
  if (q < 20) return 0.2 * ((q - 16) / 4);
  if (q < 26) return 0.2 - 1.2 * ((q - 20) / 6);
  if (q < 32) return -1.0 + 1.3 * ((q - 26) / 6);
  if (q < 36) return 0.3 - 0.3 * ((q - 32) / 4);
  if (q > 48 && q < 72) return -0.22 * Math.sin((q - 48) / 24 * Math.PI);
  return 0;
}

// ---------------------------------------------------------------- particles + screen shake
const FX = {
  parts: [], shakeT: 0, shakeMag: 0, flashT: 0, flashCol: "#fff",
  burst(x, y, n, color, { speed = 260, life = 0.7, size = 4, gravity = 600, spread = Math.PI * 2, dir = 0 } = {}) {
    for (let i = 0; i < n && this.parts.length < 400; i++) {
      const a = dir + (Math.random() - 0.5) * spread, s = speed * (0.35 + Math.random() * 0.75);
      this.parts.push({ x, y, vx: Math.cos(a) * s, vy: Math.sin(a) * s, life: life * (0.6 + Math.random() * 0.6), t: 0, size: size * (0.6 + Math.random() * 0.8), color, gravity });
    }
  },
  shake(mag, dur = 0.35) { this.shakeMag = Math.max(this.shakeMag, mag); this.shakeT = Math.max(this.shakeT, dur); },
  flash(color = "#fff", dur = 0.25) { this.flashCol = color; this.flashT = dur; this.flashDur = dur; },
  update(dt) {
    for (const p of this.parts) { p.t += dt; p.vy += p.gravity * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.vx *= 1 - 1.5 * dt; }
    this.parts = this.parts.filter(p => p.t < p.life);
    this.shakeT = Math.max(0, this.shakeT - dt); if (!this.shakeT) this.shakeMag = 0;
    this.flashT = Math.max(0, this.flashT - dt);
  },
  draw(g) {
    for (const p of this.parts) {
      g.globalAlpha = clamp(1 - p.t / p.life, 0, 1); g.fillStyle = p.color;
      g.fillRect(p.x - p.size / 2, p.y - p.size / 2, p.size, p.size);
    }
    g.globalAlpha = 1;
  },
  offset() { return this.shakeT ? [(Math.random() - .5) * 2 * this.shakeMag, (Math.random() - .5) * 2 * this.shakeMag] : [0, 0]; },
  clear() { this.parts = []; this.shakeT = 0; this.flashT = 0; },
};

// ---------------------------------------------------------------- the live EMG window (bottom strip)
const Scope = {
  maxS: 60,
  draw(g) {
    const y0 = SCOPE_Y, x0 = 0;
    g.fillStyle = "#080c17"; g.fillRect(x0, y0, W, SCOPE_H);
    g.fillStyle = COL.line; g.fillRect(0, y0, W, 1.5);

    // info block
    const mode = Box.mode, held = Input.held;
    text(g, "LIVE MUSCLE SIGNAL", 26, y0 + 30, { size: 13, weight: 800, color: COL.muted, align: "left", spacing: 2 });
    const sub = mode === "live" ? "EMG from your forearm" : mode === "button" ? "Clench on/off from the box" : "Simulated (Space bar)";
    text(g, sub, 26, y0 + 52, { size: 14, color: mode === "live" ? COL.cyan : COL.dim, align: "left" });
    // lamp
    const lx = 26, ly = y0 + 74, lw = 198, lh = 44;
    rrect(g, lx, ly, lw, lh, 12);
    g.fillStyle = held ? hexA(COL.red, 0.9) : "#121a2c"; g.fill();
    g.strokeStyle = held ? COL.red : COL.line; g.lineWidth = 1.5; g.stroke();
    if (held) glowCircle(g, lx + lw / 2, ly + lh / 2, 120, COL.red, 0.25);
    text(g, held ? "CLENCH" : "RELAXED", lx + lw / 2, ly + lh / 2 + 1, { size: 19, weight: 800, color: held ? "#fff" : COL.muted, spacing: 3 });
    if (mode !== "button") {
      const e = Wave.latestEnv();
      text(g, `activity ${Math.round(e)}  ·  trigger at ${Box.threshold}`, 26, y0 + 140, { size: 13, color: COL.dim, align: "left" });
    } else {
      text(g, "Upload the new box code (v9)", 26, y0 + 133, { size: 12.5, color: COL.gold, align: "left" });
      text(g, "to see live muscle waves", 26, y0 + 150, { size: 12.5, color: COL.gold, align: "left" });
    }

    // trace area
    const ax = 250, aw = W - ax - 18, ay = y0 + 14, ah = SCOPE_H - 28, mid = ay + ah / 2;
    rrect(g, ax, ay, aw, ah, 10); g.fillStyle = "#0a101f"; g.fill();
    g.save(); rrect(g, ax, ay, aw, ah, 10); g.clip();
    g.strokeStyle = COL.grid; g.lineWidth = 1; g.beginPath();
    for (let x = ax; x < ax + aw; x += 50) { g.moveTo(x + .5, ay); g.lineTo(x + .5, ay + ah); }
    for (let k = -2; k <= 2; k++) { const yy = Math.round(mid + k * ah / 5) + .5; g.moveTo(ax, yy); g.lineTo(ax + aw, yy); }
    g.stroke();

    const n = Math.min(Wave.count, 400), dx = aw / 400;
    if (mode === "button") {
      // no wave data: draw the on/off button trace
      this.btn = this.btn || [];
      this.btn.push(Input.held ? 1 : 0); if (this.btn.length > 400) this.btn.shift();
      g.strokeStyle = COL.red; g.lineWidth = 3; g.beginPath();
      for (let i = 0; i < this.btn.length; i++) {
        const x = ax + aw - (this.btn.length - 1 - i) * dx, yy = this.btn[i] ? ay + 22 : ay + ah - 22;
        i ? g.lineTo(x, yy) : g.moveTo(x, yy);
      }
      g.stroke();
    } else if (n > 1) {
      // auto-scale, with a square-root curve: resting noise stays visible as a
      // gentle wiggle, and a clench still towers over it
      let m = 0;
      for (let i = 0; i < n; i++) m = Math.max(m, Math.abs(Wave.peak[Wave.at(i)]));
      const want = Math.max(Box.threshold * 3, m * 1.05);
      this.maxS += (want - this.maxS) * (want > this.maxS ? 0.25 : 0.03);
      const half = ah / 2 - 6, sq = v => Math.sign(v) * Math.pow(Math.min(1, Math.abs(v) / this.maxS), 0.65) * half;
      // clench shading
      g.fillStyle = hexA(COL.red, 0.10);
      for (let i = 0; i < n; i++) if (Wave.held[Wave.at(i)]) g.fillRect(ax + aw - (i + 1) * dx, ay, dx + 0.6, ah);
      // envelope (mirrored)
      g.beginPath();
      for (let i = 0; i < n; i++) { const x = ax + aw - i * dx, yy = mid - sq(Wave.env[Wave.at(i)] * 1.5); i ? g.lineTo(x, yy) : g.moveTo(x, yy); }
      for (let i = n - 1; i >= 0; i--) { const x = ax + aw - i * dx, yy = mid + sq(Wave.env[Wave.at(i)] * 1.5); g.lineTo(x, yy); }
      g.closePath(); g.fillStyle = hexA(COL.red, 0.16); g.fill();
      // threshold
      g.setLineDash([7, 7]); g.strokeStyle = hexA(COL.gold, 0.75); g.lineWidth = 1.5; g.beginPath();
      const ty = sq(Box.threshold * 1.5);
      g.moveTo(ax, mid - ty); g.lineTo(ax + aw, mid - ty); g.moveTo(ax, mid + ty); g.lineTo(ax + aw, mid + ty); g.stroke(); g.setLineDash([]);
      // signal
      g.strokeStyle = COL.cyan; g.lineWidth = 1.6; g.beginPath();
      for (let i = 0; i < n; i++) {
        const x = ax + aw - i * dx, yy = clamp(mid - sq(Wave.peak[Wave.at(i)]), ay + 2, ay + ah - 2);
        i ? g.lineTo(x, yy) : g.moveTo(x, yy);
      }
      g.stroke();
      // bright head dot
      const hy = clamp(mid - sq(Wave.peak[Wave.at(0)]), ay + 2, ay + ah - 2);
      glowCircle(g, ax + aw - 2, hy, 16, COL.cyan, 0.5);
      text(g, "trigger", ax + aw - 10, mid - ty - 9, { size: 11, color: hexA(COL.gold, 0.85), align: "right" });
    } else {
      text(g, Box.connected ? "Waiting for signal…" : "Connect the box, or hold Space to see a simulated signal", ax + aw / 2, mid, { size: 15, color: COL.dim });
    }
    g.restore();
    if (mode === "sim" && n > 1) text(g, "SIMULATED", ax + aw - 14, ay + 16, { size: 11, weight: 800, color: COL.dim, align: "right", spacing: 2 });
    text(g, "4 s", ax + 10, ay + ah - 12, { size: 11, color: COL.dim, align: "left" });
  },
};

// ---------------------------------------------------------------- scenes, transitions
const Scenes = {
  cur: null, next: null, fade: 0, fadeDir: 0, list: {},
  register(id, scene) { scene.id = id; this.list[id] = scene; },
  go(id, arg) {
    if (this.fadeDir) return;
    this.next = { id, arg }; this.fadeDir = 1;
  },
  dispatch(name, arg) { if (this.cur && !this.fadeDir && this.cur[name]) this.cur[name](arg); },
  update(dt) {
    if (this.fadeDir === 1) {
      this.fade = Math.min(1, this.fade + dt / 0.28);
      if (this.fade >= 1) {
        if (this.cur && this.cur.exit) this.cur.exit();
        FX.clear(); MorseTone.stop();
        this.cur = this.list[this.next.id];
        Input.rearm = this.cur.rearm || 0.22;
        this.cur.enter(this.next.arg);
        this.fadeDir = -1;
      }
    } else if (this.fadeDir === -1) {
      this.fade = Math.max(0, this.fade - dt / 0.32);
      if (this.fade <= 0) this.fadeDir = 0;
    }
    if (this.cur) this.cur.update(dt);
  },
  draw(g) {
    if (this.cur) this.cur.draw(g);
    if (this.fade > 0) {
      g.fillStyle = `rgba(7,10,18,${easeInOut(this.fade)})`; g.fillRect(0, 0, W, GH);
    }
  },
};

// ---------------------------------------------------------------- common game flow: countdown -> play -> game over
// Games extend this with: reset(), step(dt), render(g), press(), release(dur), score, scoreText(), etc.
function makeGame(def) {
  const game = Object.assign({
    phase: "count", t: 0, countT: 0, overT: 0, newBest: false, rearm: 0.22,
    lowerIsBetter: false, autoMenu: 8,
    enter() { this.reset(); this.phase = "intro"; this.t = 0; this.countT = 0; },
    startCountdown() { this.phase = "count"; this.countT = 0; this.lastCount = 4; },
    update(dt) {
      this.t += dt;
      if (this.phase === "intro") { if (this.t > 0.15) this.startCountdown(); }
      else if (this.phase === "count") {
        this.countT += dt;
        const c = 3 - Math.floor(this.countT / 0.55);
        if (c !== this.lastCount && c >= 0) { this.lastCount = c; c > 0 ? Sfx.count() : Sfx.go(); }
        if (this.countT >= 0.55 * 3 + 0.35) { this.phase = "play"; this.playT = 0; if (this.begin) this.begin(); }
      } else if (this.phase === "play") { this.playT += dt; this.step(dt); }
      else if (this.phase === "over") {
        this.overT += dt;
        if (this.idle) this.idle(dt);
        if (this.overT > this.autoMenu && !Input.raw) Scenes.go("home", this.id);
      }
    },
    onPress(e) {
      if (this.phase === "play") this.press(e);
      else if (this.phase === "over" && this.overT > 0.9) { Sfx.select(); this.reset(); this.startCountdown(); }
    },
    onRelease(d) { if (this.phase === "play" && this.release) this.release(d); },
    gameOver() {
      if (this.phase !== "play") return;
      this.phase = "over"; this.overT = 0;
      const s = this.finalScore();
      this.newBest = s !== null && Store.submit(this.id, s, this.lowerIsBetter);
      if (this.newBest) setTimeout(() => Sfx.good(), 450);
    },
    finalScore() { return Math.floor(this.score); },
    draw(g) {
      g.save();
      const [sx, sy] = FX.offset(); g.translate(sx, sy);
      this.render(g);
      g.restore();
      if (this.phase !== "count" && this.phase !== "intro" && this.hud !== false) this.drawHud(g);
      if (this.phase === "count" || this.phase === "intro") this.drawCount(g);
      if (this.phase === "over") this.drawOver(g);
      if (FX.flashT > 0) { g.globalAlpha = FX.flashT / FX.flashDur * 0.5; g.fillStyle = FX.flashCol; g.fillRect(0, 0, W, GH); g.globalAlpha = 1; }
    },
    drawHud(g) {
      text(g, this.scoreText(), W - 34, 44, { size: 34, weight: 800, align: "right" });
      const b = Store.best(this.id);
      if (b !== null) text(g, "BEST " + this.fmtBest(b), W - 34, 76, { size: 14, weight: 700, color: COL.muted, align: "right", spacing: 1.5 });
      text(g, this.title.toUpperCase(), 32, 40, { size: 15, weight: 800, color: COL.muted, align: "left", spacing: 3 });
    },
    scoreText() { return String(Math.floor(this.score)); },
    fmtBest(b) { return String(b); },
    drawCount(g) {
      g.fillStyle = "rgba(7,10,18,.45)"; g.fillRect(0, 0, W, GH);
      text(g, this.title, W / 2, 150, { size: 46, weight: 850 });
      text(g, this.howTo, W / 2, 196, { size: 20, color: COL.muted });
      const k = Math.floor(this.countT / 0.55), f = (this.countT % 0.55) / 0.55;
      const label = k < 3 ? String(3 - k) : "GO!";
      const s = k < 3 ? 1 + (1 - easeOut(f)) * 0.6 : 1 + easeOut(this.countT - 1.65) * 0.3;
      g.save(); g.translate(W / 2, 330); g.scale(s, s);
      text(g, label, 0, 0, { size: 110, weight: 900, color: k < 3 ? COL.ink : COL.green, alpha: k < 3 ? 1 - f * 0.5 : 1 });
      g.restore();
    },
    drawOver(g) {
      const a = easeOut(this.overT / 0.35);
      g.fillStyle = `rgba(5,8,15,${0.62 * a})`; g.fillRect(0, 0, W, GH);
      const pw = 520, ph = 330, px = W / 2 - pw / 2, py = GH / 2 - ph / 2 + (1 - easeBack(this.overT / 0.45)) * 60;
      g.save(); g.globalAlpha = a;
      rrect(g, px, py, pw, ph, 22); g.fillStyle = "#0f1626"; g.fill(); g.strokeStyle = this.newBest ? COL.gold : COL.line; g.lineWidth = 2; g.stroke();
      text(g, this.overTitle ? this.overTitle() : "GAME OVER", W / 2, py + 52, { size: 22, weight: 850, color: COL.muted, spacing: 4 });
      text(g, this.overScore ? this.overScore() : this.scoreText(), W / 2, py + 125, { size: 76, weight: 900 });
      if (this.overSub) text(g, this.overSub(), W / 2, py + 178, { size: 18, color: COL.muted });
      if (this.newBest) {
        const p = 1 + Math.sin(this.overT * 6) * 0.05;
        g.save(); g.translate(W / 2, py + 215); g.scale(p, p);
        rrect(g, -88, -17, 176, 34, 17); g.fillStyle = COL.gold; g.fill();
        text(g, "NEW BEST!", 0, 1, { size: 17, weight: 900, color: "#1b1300", spacing: 2 });
        g.restore();
      } else {
        const b = Store.best(this.id);
        if (b !== null) text(g, "Best: " + this.fmtBest(b), W / 2, py + 215, { size: 18, weight: 700, color: COL.muted });
      }
      if (this.overT > 0.9) {
        const blink = 0.65 + 0.35 * Math.sin(this.overT * 5);
        text(g, "Clench to play again", W / 2, py + 268, { size: 22, weight: 800, color: COL.red, alpha: blink });
        const left = Math.max(0, this.autoMenu - this.overT);
        text(g, `Menu in ${Math.ceil(left)}…`, W / 2, py + 302, { size: 14, color: COL.dim });
      }
      g.restore();
    },
  }, def);
  return game;
}

// ---------------------------------------------------------------- screen + main loop
const cv = $("cv"), g = cv.getContext("2d");
let dpr = 1, cssScale = 1;
function fit() {
  const app = $("app"), stage = $("stage");
  const top = app.querySelector(".top").offsetHeight + (app.querySelector(".help").offsetHeight || 0) + 70;
  const cs = getComputedStyle(app);
  const maxW = app.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
  const maxH = Math.max(240, window.innerHeight - top);
  const w = Math.floor(Math.min(maxW, maxH * W / H));
  stage.style.width = w + "px";
  dpr = Math.min(2, window.devicePixelRatio || 1);
  cv.width = Math.round(w * dpr); cv.height = Math.round(w * H / W * dpr);
  cssScale = w / W;
}
addEventListener("resize", fit);
document.addEventListener("fullscreenchange", () => setTimeout(fit, 50));

const UI = {
  err(msg) { const e = $("err"); e.textContent = msg || ""; e.hidden = !msg; },
  refresh() {
    const st = $("status"), tx = $("statusText");
    st.classList.remove("ok", "warn");
    if (!Box.connected) tx.textContent = Box.supported ? "Box not connected" : "Needs Chrome or Edge to connect";
    else if (Box.state === "starting") { tx.textContent = "Starting… stay relaxed"; st.classList.add("warn"); }
    else if (Box.state === "leadsoff") { tx.textContent = "Electrode off"; st.classList.add("warn"); }
    else { tx.textContent = Box.streaming ? "Connected · live signal" : (Box.version ? "Connected" : "Connected"); st.classList.add("ok"); }
    $("connect").textContent = Box.connected ? "Disconnect" : "Connect Pulse Box";
    $("connect").classList.toggle("primary", !Box.connected);
    $("connect").disabled = !Box.supported;
    $("sound").textContent = "Sound: " + (Sfx.on ? "on" : "off");
  },
};

function toggleFullscreen() {
  const app = $("app");
  if (document.fullscreenElement) document.exitFullscreen();
  else if (app.requestFullscreen) app.requestFullscreen().catch(() => {});
}

function wireUI() {
  $("connect").addEventListener("click", () => Box.connected ? Box.disconnect() : Box.connect());
  $("calib").addEventListener("click", () => { Sfx.unlock(); Scenes.go("calibrate"); });
  $("menu").addEventListener("click", () => { Sfx.unlock(); Scenes.go("home", Scenes.cur && Scenes.cur.id); });
  $("sound").addEventListener("click", () => { Sfx.unlock(); Sfx.setOn(!Sfx.on); UI.refresh(); });
  $("fs").addEventListener("click", toggleFullscreen);
  document.querySelectorAll(".top button").forEach(b => b.addEventListener("click", () => b.blur()));
  if (Box.supported) navigator.serial.addEventListener("disconnect", () => Box.disconnect());
  else UI.err("This browser can't talk to the Pulse Box. Open this file in Chrome or Edge on a computer. (You can still play with the Space bar.)");

  addEventListener("keydown", e => {
    if (e.target && e.target.tagName === "BUTTON" && (e.code === "Space" || e.code === "Enter")) e.target.blur();
    if (e.code === "Space") { e.preventDefault(); if (!e.repeat) Input.down("key"); return; }
    if (e.repeat) return;
    if (e.code === "Escape") { if (Scenes.cur && Scenes.cur.id !== "home") Scenes.go("home", Scenes.cur.id); }
    else if (e.code === "KeyF") toggleFullscreen();
    else if (e.code === "KeyM") { Sfx.unlock(); Sfx.setOn(!Sfx.on); UI.refresh(); }
    else Scenes.dispatch("onKey", e.code);
  });
  addEventListener("keyup", e => { if (e.code === "Space") { e.preventDefault(); if (Input.source === "key") Input.up(); } });
  const toLogical = e => { const r = cv.getBoundingClientRect(); return [(e.clientX - r.left) / r.width * W, (e.clientY - r.top) / r.height * H]; };
  cv.addEventListener("pointerdown", e => {
    e.preventDefault(); Sfx.unlock();
    const [x, y] = toLogical(e);
    if (Scenes.cur && Scenes.cur.onPointer && Scenes.cur.onPointer(x, y)) return;
    if (y < GH) { Input.down("touch"); }
  });
  cv.addEventListener("pointermove", e => { const [x, y] = toLogical(e); Scenes.dispatch("onHover", [x, y]); });
  addEventListener("pointerup", () => { if (Input.source === "touch") Input.up(); });
  addEventListener("pointercancel", () => { if (Input.source === "touch") Input.up(); });
  addEventListener("blur", () => { if (Input.source !== "box") Input.up(); });
}

let lastT = performance.now(), hidden = false;
document.addEventListener("visibilitychange", () => { hidden = document.hidden; lastT = performance.now(); });
function frame(ts) {
  const dt = Math.min(0.033, Math.max(0, (ts - lastT) / 1000)); lastT = ts;
  if (!hidden) {
    Input.tick(); Box.tick(); Detect.tick(); Wave.simulate(dt); FX.update(dt); Scenes.update(dt);
    g.setTransform(cv.width / W, 0, 0, cv.height / H, 0, 0);
    g.clearRect(0, 0, W, H);
    g.save(); g.beginPath(); g.rect(0, 0, W, GH); g.clip();
    Scenes.draw(g);
    // box warnings on top of any scene
    if (Box.connected && Box.state === "leadsoff") banner(g, "Electrode off: press the pads down and push the plug all the way in", COL.gold);
    else if (Box.connected && Box.state === "starting") banner(g, "Box starting: keep your arm relaxed…", COL.cyan);
    Toasts.draw(g);
    g.restore();
    Scope.draw(g);
  }
  requestAnimationFrame(frame);
}
function banner(g, msg, color) {
  g.font = `700 17px ${FONT}`;
  const w = g.measureText(msg).width + 44;
  rrect(g, W / 2 - w / 2, GH - 62, w, 40, 20); g.fillStyle = "rgba(10,14,26,.94)"; g.fill();
  g.strokeStyle = color; g.lineWidth = 2; g.stroke();
  text(g, msg, W / 2, GH - 41.5, { size: 17, weight: 700, color });
}

function boot() {
  wireUI(); fit(); UI.refresh();
  Scenes.cur = Scenes.list.home; Scenes.cur.enter(); Scenes.fade = 1; Scenes.fadeDir = -1;
  requestAnimationFrame(frame);
}
