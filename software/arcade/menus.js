// ============================================================================
//  Pulse Arcade -- home menu (one-switch scanning) and calibration
// ============================================================================

const GAME_ORDER = ["run", "sky", "cave", "quick", "power", "morse"];

// ---------------------------------------------------------------- shared background
const Backdrop = {
  t: 0,
  draw(g, dt, tint = COL.red) {
    this.t += dt;
    const gr = g.createLinearGradient(0, 0, 0, GH);
    gr.addColorStop(0, "#0a0f1f"); gr.addColorStop(1, "#06080f");
    g.fillStyle = gr; g.fillRect(0, 0, W, GH);
    // moving grid
    g.strokeStyle = "rgba(53,224,255,0.045)"; g.lineWidth = 1; g.beginPath();
    const off = (this.t * 18) % 48;
    for (let x = -48 + off; x < W; x += 48) { g.moveTo(x, 0); g.lineTo(x, GH); }
    for (let y = 0; y < GH; y += 48) { g.moveTo(0, y + .5); g.lineTo(W, y + .5); }
    g.stroke();
    // a slow heartbeat line across the screen
    g.strokeStyle = hexA(tint, 0.18); g.lineWidth = 3; g.beginPath();
    for (let x = 0; x <= W; x += 4) {
      const y = GH * 0.5 + ecg(x / 520 - this.t * 0.35) * 120;
      x ? g.lineTo(x, y) : g.moveTo(x, y);
    }
    g.stroke();
  },
};

// ---------------------------------------------------------------- home
const Home = {
  sel: 0, scanT: 0, scanning: true, hoverPause: 0, enterT: 0, t: 0, rects: [],
  SCAN: 1.7,
  enter(prev) {
    this.t = 0; this.enterT = now(); this.scanT = 0; this.hoverPause = 0;
    const i = GAME_ORDER.indexOf(prev);
    this.sel = i >= 0 ? i : 0;
    if (i >= 0) this.scanT = -0.8;                    // linger on the game you just played
    this.layout();
  },
  layout() {
    this.rects = [];
    const x0 = 60, gap = 22, cw = (W - x0 * 2 - gap * 2) / 3, ch = 148, y0 = 204;
    for (let i = 0; i < 6; i++) {
      const c = i % 3, r = Math.floor(i / 3);
      this.rects.push({ x: x0 + c * (cw + gap), y: y0 + r * (ch + 18), w: cw, h: ch });
    }
  },
  update(dt) {
    this.t += dt;
    this.hoverPause = Math.max(0, this.hoverPause - dt);
    if (!this.hoverPause && !Input.raw) {
      this.scanT += dt;
      if (this.scanT >= this.SCAN) { this.scanT = 0; this.sel = (this.sel + 1) % 6; Sfx.tick(); }
    }
  },
  choose(i) {
    if (now() - this.enterT < 0.6) return;
    this.sel = i; Sfx.select(); Scenes.go(GAME_ORDER[i]);
  },
  onPress() { this.choose(this.sel); },
  onKey(code) {
    if (code === "ArrowRight" || code === "ArrowDown") { this.sel = (this.sel + (code === "ArrowDown" ? 3 : 1)) % 6; this.scanT = 0; this.hoverPause = 4; Sfx.tick(); }
    else if (code === "ArrowLeft" || code === "ArrowUp") { this.sel = (this.sel + 6 - (code === "ArrowUp" ? 3 : 1)) % 6; this.scanT = 0; this.hoverPause = 4; Sfx.tick(); }
    else if (code === "Enter") this.choose(this.sel);
    else if (/^Digit[1-6]$/.test(code)) this.choose(+code.slice(5) - 1);
  },
  hit(x, y) { return this.rects.findIndex(r => x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.h); },
  onHover([x, y]) { const i = this.hit(x, y); if (i >= 0) { if (i !== this.sel) Sfx.tick(); this.sel = i; this.scanT = 0; this.hoverPause = 3; } },
  onPointer(x, y) { const i = this.hit(x, y); if (i >= 0) { this.choose(i); return true; } return y < GH; },
  draw(g) {
    Backdrop.draw(g, 1 / 60);
    // title
    const a = easeOut(this.t / 0.6);
    g.save(); g.globalAlpha = a; g.translate(0, (1 - a) * -20);
    text(g, "MORSE DYNAMICS", W / 2, 46, { size: 15, weight: 800, color: COL.muted, spacing: 6 });
    text(g, "PULSE ARCADE", W / 2, 100, { size: 64, weight: 900, spacing: 2 });
    // the little live pulse under the title
    g.strokeStyle = COL.red; g.lineWidth = 3; g.beginPath();
    for (let x = 0; x <= 360; x += 3) {
      const y = 146 + ecg(x / 360 * 1.0 + 0.32 - this.t * 0.6) * 22 * (Input.held ? 1.8 : 1);
      x ? g.lineTo(W / 2 - 180 + x, y) : g.moveTo(W / 2 - 180 + x, y);
    }
    g.stroke();
    g.restore();
    text(g, Input.held ? "Muscle detected!" : "Clench when your game lights up, or click it", W / 2, 178, { size: 16, color: Input.held ? COL.red : COL.muted, alpha: a });

    // cards
    for (let i = 0; i < 6; i++) {
      const r = this.rects[i], gm = Scenes.list[GAME_ORDER[i]], on = i === this.sel;
      const appear = easeBack((this.t - 0.08 * i) / 0.5);
      if (appear <= 0) continue;
      g.save();
      const cx = r.x + r.w / 2, cy = r.y + r.h / 2, s = (on ? 1.035 : 1) * (0.9 + 0.1 * appear);
      g.globalAlpha = clamp(appear, 0, 1);
      g.translate(cx, cy); g.scale(s, s); g.translate(-cx, -cy);
      if (on) glowCircle(g, cx, cy, r.w * 0.62, gm.color, 0.16);
      rrect(g, r.x, r.y, r.w, r.h, 18);
      g.fillStyle = on ? "#141d33" : "#0f1627"; g.fill();
      g.strokeStyle = on ? gm.color : COL.line; g.lineWidth = on ? 2.5 : 1.5; g.stroke();
      // icon
      g.save(); rrect(g, r.x + 12, r.y + 12, 112, r.h - 24, 14); g.fillStyle = hexA(gm.color, 0.1); g.fill(); g.clip();
      gm.icon(g, r.x + 68, r.y + r.h / 2, this.t, on);
      g.restore();
      const tx = r.x + 140;
      text(g, gm.title, tx, r.y + 38, { size: 23, weight: 850, align: "left" });
      text(g, gm.blurb[0], tx, r.y + 68, { size: 15, color: COL.muted, align: "left" });
      text(g, gm.blurb[1], tx, r.y + 89, { size: 15, color: COL.muted, align: "left" });
      const b = Store.best(gm.id);
      text(g, b === null ? "Not played yet" : "Best  " + gm.fmtBest(b), tx, r.y + 122, { size: 14, weight: 750, color: b === null ? COL.dim : gm.color, align: "left", spacing: 1 });
      text(g, String(i + 1), r.x + r.w - 20, r.y + 26, { size: 13, weight: 800, color: COL.dim, align: "right" });
      if (on) {   // scan progress
        const p = this.hoverPause ? 1 : clamp(this.scanT / this.SCAN, 0, 1);
        rrect(g, tx, r.y + r.h - 13, (r.w - 160) * p, 4, 2); g.fillStyle = gm.color; g.fill();
      }
      g.restore();
    }
    if (!Box.connected && this.t > 1.2) {
      const p = 0.6 + 0.4 * Math.sin(this.t * 3);
      text(g, Box.supported ? "▲  Click “Connect Pulse Box” at the top to use your muscles" : "Open in Chrome or Edge to connect the box", W / 2, GH - 8, { size: 14, weight: 700, color: COL.cyan, alpha: p, base: "bottom" });
    }
  },
};
Scenes.register("home", Home);

// ---------------------------------------------------------------- calibration
const Calib = {
  rearm: 0.2,
  enter() { this.t = 0; this.phase = "intro"; this.pt = 0; this.rest = []; this.sq = []; this.result = null; this.msg = ""; this.sent = 0; this.confirmed = false; },
  update(dt) {
    this.t += dt; this.pt += dt;
    if (Box.mode !== "live") return;
    const e = Wave.latestEnv();
    if (this.phase === "intro" && this.pt > 3.2) { this.phase = "relax"; this.pt = 0; Sfx.count(); }
    else if (this.phase === "relax") { if (this.pt > 0.5) this.rest.push(e); if (this.pt > 3.5) { this.phase = "squeeze"; this.pt = 0; Sfx.go(); } }
    else if (this.phase === "squeeze") { if (this.pt > 0.4) this.sq.push(e); if (this.pt > 3.4) { this.phase = "relax2"; this.pt = 0; Sfx.count(); } }
    else if (this.phase === "relax2" && this.pt > 1.2) this.finish();
    else if (this.phase === "wait" && this.confirmed) { this.phase = "done"; this.pt = 0; Sfx.good(); }
    else if (this.phase === "wait" && this.pt > 2.5) { this.phase = "done"; this.pt = 0; this.msg = "The box didn't confirm. Upload the new box code (v9) and reconnect."; Sfx.bad(); }
  },
  finish() {
    const q = (arr, p) => { const s = arr.slice().sort((a, b) => a - b); return s.length ? s[Math.min(s.length - 1, Math.floor(p * s.length))] : 0; };
    const restMed = q(this.rest, 0.5), restHi = q(this.rest, 0.9), clench = q(this.sq, 0.7);
    if (clench < restHi * 2.2 || clench - restMed < 10) {
      this.result = { restMed, restHi, clench, fail: true };
      this.phase = "done"; this.pt = 0; this.msg = "Couldn't see a strong clench. Press the pads down, squeeze harder, and try again."; Sfx.bad();
      return;
    }
    let thr = Math.max(restHi * 1.7, restMed + 0.32 * (clench - restMed));
    thr = Math.round(clamp(Math.min(thr, clench * 0.6), 5, 500));
    this.result = { restMed, restHi, clench, thr };
    this.phase = "wait"; this.pt = 0; this.confirmed = false; this.want = thr;
    Box.send("THR " + thr);
  },
  onThreshold(t) { if (this.phase === "wait" && t === this.want) this.confirmed = true; },
  onPress() {
    if (this.phase === "done" || Box.mode !== "live") { if (this.t > 0.8) Scenes.go("home"); }
  },
  onKey(code) {
    if (code === "Enter" && this.phase === "done") this.enter();
    if (code === "KeyR" && Box.mode !== "sim") { Box.send("RST"); Toasts.show("Sensitivity reset to the default (30)", COL.gold); }
  },
  draw(g) {
    Backdrop.draw(g, 1 / 60, COL.cyan);
    text(g, "CALIBRATE", W / 2, 60, { size: 15, weight: 800, color: COL.muted, spacing: 6 });
    if (Box.mode !== "live") {
      const lines = !Box.connected
        ? ["Connect your Pulse Box first", "Click “Connect Pulse Box” at the top, then come back here."]
        : ["Calibration needs the new box code (v9)", "Upload firmware/pulse_box/pulse_box.ino with the Arduino app, then reconnect."];
      text(g, lines[0], W / 2, 220, { size: 34, weight: 850 });
      text(g, lines[1], W / 2, 270, { size: 18, color: COL.muted });
      text(g, "Clench or press Esc to go back", W / 2, 380, { size: 18, weight: 700, color: COL.red, alpha: 0.6 + 0.4 * Math.sin(this.t * 4) });
      return;
    }
    const e = Wave.latestEnv();
    const big = { intro: "Let's tune the box to your arm", relax: "RELAX", squeeze: "SQUEEZE HARD!", relax2: "And relax…", wait: "Saving to your box…", done: this.result && !this.result.fail && this.confirmed ? "All set!" : "Hmm…" }[this.phase];
    const sub = {
      intro: `Rest your arm on the desk. Starting in ${Math.max(1, Math.ceil(3.2 - this.pt))}…`,
      relax: "Let your hand go completely loose", squeeze: "Make a tight fist and hold it", relax2: "Let go",
      wait: "", done: this.msg || "Your sensitivity is saved on the box. Clench to go to the games.",
    }[this.phase];
    const col = this.phase === "squeeze" ? COL.red : this.phase === "done" ? (this.confirmed ? COL.green : COL.gold) : COL.ink;
    const pulse = this.phase === "squeeze" ? 1 + 0.04 * Math.sin(this.t * 14) : 1;
    g.save(); g.translate(W / 2 - 150, 190); g.scale(pulse, pulse);
    text(g, big, 0, 0, { size: 50, weight: 900, color: col });
    g.restore();
    text(g, sub, W / 2 - 150, 244, { size: 19, color: COL.muted });
    text(g, "Press R to reset the sensitivity to default", W / 2 - 150, 530, { size: 13, color: COL.dim });

    // timer ring for timed steps
    const dur = { relax: 3.5, squeeze: 3.4, relax2: 1.2, intro: 3.2 }[this.phase];
    if (dur) {
      const p = clamp(this.pt / dur, 0, 1), cx = W / 2 - 150, cy = 380;
      g.lineWidth = 12; g.strokeStyle = COL.line; g.beginPath(); g.arc(cx, cy, 70, 0, Math.PI * 2); g.stroke();
      g.strokeStyle = col === COL.ink ? COL.cyan : col; g.beginPath(); g.arc(cx, cy, 70, -Math.PI / 2, -Math.PI / 2 + p * Math.PI * 2); g.stroke();
      text(g, Math.max(0, dur - this.pt).toFixed(1) + "s", cx, cy, { size: 30, weight: 800 });
    } else if (this.phase === "done" && this.result) {
      const r = this.result, cx = W / 2 - 150;
      const rows = [["Resting", Math.round(r.restMed), COL.muted], ["Clench", Math.round(r.clench), COL.red]];
      if (r.thr) rows.push(["New trigger", r.thr, COL.gold]);
      rows.forEach(([k, v, c], i) => {
        text(g, k, cx - 40, 330 + i * 44, { size: 20, color: COL.muted, align: "right" });
        text(g, String(v), cx + 0, 330 + i * 44, { size: 26, weight: 850, color: c, align: "left" });
      });
      text(g, this.confirmed ? "Clench to continue" : "Clench to go back  ·  Enter to try again", cx, 480, { size: 18, weight: 700, color: COL.red, alpha: 0.6 + 0.4 * Math.sin(this.t * 4) });
    }

    // big live meter on the right
    const mx = 930, my = 110, mw = 120, mh = 380;
    const top = Math.max(Box.threshold * 4, (this.result && this.result.clench * 1.3) || 0, 60);
    rrect(g, mx, my, mw, mh, 16); g.fillStyle = "#0b1222"; g.fill(); g.strokeStyle = COL.line; g.lineWidth = 1.5; g.stroke();
    this.shown = lerp(this.shown || 0, e, 0.3);
    const fh = clamp(this.shown / top, 0, 1) * (mh - 12);
    const grd = g.createLinearGradient(0, my + mh, 0, my);
    grd.addColorStop(0, COL.cyan); grd.addColorStop(0.5, COL.violet); grd.addColorStop(1, COL.red);
    rrect(g, mx + 6, my + mh - 6 - fh, mw - 12, fh, 10); g.fillStyle = grd; g.fill();
    const ty = my + mh - 6 - clamp((this.result && this.result.thr || Box.threshold) / top, 0, 1) * (mh - 12);
    g.setLineDash([6, 6]); g.strokeStyle = COL.gold; g.lineWidth = 2; g.beginPath(); g.moveTo(mx - 14, ty); g.lineTo(mx + mw + 14, ty); g.stroke(); g.setLineDash([]);
    text(g, "trigger", mx + mw + 20, ty, { size: 14, weight: 700, color: COL.gold, align: "left" });
    text(g, "MUSCLE", mx + mw / 2, my - 18, { size: 13, weight: 800, color: COL.muted, spacing: 3 });
    text(g, String(Math.round(e)), mx + mw / 2, my + mh + 26, { size: 20, weight: 800 });
  },
};
Scenes.register("calibrate", Calib);
