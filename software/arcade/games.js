// ============================================================================
//  Pulse Arcade -- the games
// ============================================================================

// ---------------------------------------------------------------- shared scenery
function makeStars(n, h) { return Array.from({ length: n }, () => ({ x: rand(0, W), y: rand(0, h), r: rand(0.6, 1.8), tw: rand(0, 6) })); }
function drawStars(g, stars, scroll, t, alpha = 1) {
  for (const s of stars) {
    const x = ((s.x - scroll) % W + W) % W;
    g.globalAlpha = alpha * (0.45 + 0.35 * Math.sin(t * 2 + s.tw));
    g.fillStyle = "#cfd8ff"; g.fillRect(x, s.y, s.r, s.r);
  }
  g.globalAlpha = 1;
}
function makeSkyline(seed, n, minH, maxH) {
  const b = []; let x = 0;
  while (x < W * 2) { const w = rand(40, 110), h = rand(minH, maxH); b.push({ x, w, h, win: Math.random() < 0.7 }); x += w + rand(2, 14); }
  return { b, len: x };
}
function drawSkyline(g, sk, scroll, baseY, color, winColor) {
  const off = ((scroll % sk.len) + sk.len) % sk.len;
  g.fillStyle = color;
  for (let rep = 0; rep < 2; rep++) for (const b of sk.b) {
    const x = b.x - off + rep * sk.len; if (x > W || x + b.w < 0) continue;
    g.fillRect(x, baseY - b.h, b.w, b.h);
  }
  if (!winColor) return;
  g.fillStyle = winColor;
  for (let rep = 0; rep < 2; rep++) for (const b of sk.b) {
    const x = b.x - off + rep * sk.len; if (!b.win || x > W || x + b.w < 0) continue;
    for (let wy = baseY - b.h + 10; wy < baseY - 8; wy += 16) for (let wx = x + 8; wx < x + b.w - 8; wx += 14)
      if (((wx * 7 + wy * 13) | 0) % 5 === 0) g.fillRect(wx, wy, 4, 6);
  }
}

// three lives for the easier games
function drawHearts(g, n, max, x, y) {
  for (let i = 0; i < max; i++) {
    const cx = x + i * 30, on = i < n;
    g.save(); g.translate(cx, y); g.scale(0.9, 0.9);
    g.beginPath(); g.moveTo(0, 6); g.bezierCurveTo(-14, -4, -8, -14, 0, -7); g.bezierCurveTo(8, -14, 14, -4, 0, 6); g.closePath();
    g.fillStyle = on ? COL.red : "rgba(255,255,255,.12)"; g.fill();
    g.restore();
  }
}

// ============================================================================
//  1. PULSE RUN -- runner. Clench = jump, hold = higher jump.
// ============================================================================
const RUN = makeGame({
  title: "Pulse Run", howTo: "Clench to jump · hold the clench to jump higher", color: COL.red,
  blurb: ["Jump walls, dodge drones.", "Hold to jump higher."], rearm: 0.2,
  GROUND: 468, PX: 210, R: 17, droneTold: false, tallTold: false,
  stars: makeStars(90, 300), far: makeSkyline(1, 0, 60, 170), near: makeSkyline(2, 0, 30, 90),
  reset() {
    this.y = this.GROUND - this.R; this.vy = 0; this.onGround = true; this.holdT = 0;
    this.speed = 480; this.dist = 0; this.bonus = 0; this.score = 0; this.obs = []; this.sparks = [];
    this.gapLeft = 650; this.level = 1; this.trail = []; this.bufferedAt = -9; this.dead = false; this.deadT = 0;
    this.squash = 0; this.popups = [];
  },
  begin() { },
  jump() { this.vy = -900; this.onGround = false; this.holdT = 0; this.squash = -0.25; Sfx.jump(); FX.burst(this.PX, this.GROUND, 6, "#ff9aa5", { speed: 160, life: 0.35, size: 4, dir: Math.PI, spread: 1.2, gravity: 300 }); },
  press() { if (this.dead) return; if (this.onGround) this.jump(); else this.bufferedAt = now(); },
  spawn() {
    const L = this.level, r = Math.random(), G = this.GROUND;
    let kind = "block";
    if (L >= 2 && r < 0.22) kind = "tall";
    else if (L >= 3 && r < 0.40) kind = "drone";
    else if (r < 0.62) kind = "double";
    if (kind === "block") this.obs.push({ kind, x: W + 30, w: rand(28, 40), h: rand(48, 84) });
    if (kind === "double") { const h = rand(46, 70); this.obs.push({ kind: "block", x: W + 30, w: 30, h }, { kind: "block", x: W + 66, w: 30, h: h + rand(-10, 16) }); }
    if (kind === "tall") { this.obs.push({ kind, x: W + 30, w: 34, h: rand(138, 158) }); if (!this.tallTold) { this.tallTold = true; Toasts.show("Tall wall: HOLD the clench for a big jump", COL.gold); } }
    if (kind === "drone") { this.obs.push({ kind, x: W + 40, y: G - 96, r: 17, phase: rand(0, 6) }); if (!this.droneTold) { this.droneTold = true; Toasts.show("Drone! Stay DOWN, don't jump", COL.violet); } }
    // gold sparks up high, reachable with a held jump
    if (Math.random() < 0.35) this.sparks.push({ x: W + 30 + rand(160, 260), y: G - rand(150, 205), t: rand(0, 6) });
    const air = 0.6, slack = Math.max(0.12, 0.95 - 0.1 * L);
    this.gapLeft = this.speed * (air + 0.3 + rand(0, slack));
    if (kind === "tall") this.gapLeft += this.speed * 0.25;
  },
  step(dt) {
    if (this.dead) {
      this.deadT += dt; this.speed *= 1 - 3 * dt;
      if (this.deadT > 0.8) this.gameOver();
      return;
    }
    const G = this.GROUND, R = this.R;
    this.speed = Math.min(1180, this.speed + 11 * dt);
    const dx = this.speed * dt;
    this.dist += dx;
    this.score = this.dist / 10 + this.bonus;
    if (Math.floor(this.score / 400) + 1 > this.level) {
      this.level++; this.speed += 35; Sfx.levelUp(); FX.flash(COL.red, 0.3);
      this.popups.push({ text: "LEVEL " + this.level, x: W / 2, y: 200, t: 0, big: true });
    }
    // jump physics: holding keeps lifting for a moment
    if (!this.onGround) {
      const lifting = Input.held && this.vy < 0 && this.holdT < 0.2;
      if (lifting) this.holdT += dt;
      this.vy += (lifting ? 1250 : 3000) * dt;
      this.y += this.vy * dt;
      if (this.y >= G - R) {
        this.y = G - R; this.vy = 0; this.onGround = true; this.squash = 0.3;
        FX.burst(this.PX, G, 8, "#ffb3bb", { speed: 140, life: 0.35, size: 3, dir: -Math.PI / 2, spread: 2.6, gravity: 500 });
        if (Input.held && now() - this.bufferedAt < 0.18) this.jump();
      }
    }
    this.squash *= 1 - 10 * dt;
    this.trail.push([this.PX, this.y]); if (this.trail.length > 14) this.trail.shift();

    this.gapLeft -= dx; if (this.gapLeft <= 0) this.spawn();
    for (const o of this.obs) o.x -= dx;
    for (const s of this.sparks) s.x -= dx;
    this.obs = this.obs.filter(o => o.x > -80);
    this.sparks = this.sparks.filter(s => s.x > -40 && !s.got);

    // collisions
    for (const o of this.obs) {
      let hit = false;
      if (o.kind === "drone") hit = Math.hypot(this.PX - o.x, this.y - o.y) < R + o.r - 6;
      else {
        const cx = clamp(this.PX, o.x, o.x + o.w), cy = clamp(this.y, G - o.h, G);
        hit = (this.PX - cx) ** 2 + (this.y - cy) ** 2 < (R - 4) ** 2;
      }
      if (hit) { this.die(); return; }
    }
    for (const s of this.sparks) if (!s.got && Math.hypot(this.PX - s.x, this.y - s.y) < R + 14) {
      s.got = true; this.bonus += 50; Sfx.coin(); FX.burst(s.x, s.y, 16, COL.gold, { speed: 220, life: 0.5, size: 4, gravity: 200 });
      this.popups.push({ text: "+50", x: s.x, y: s.y - 20, t: 0 });
    }
    for (const p of this.popups) p.t += dt;
    this.popups = this.popups.filter(p => p.t < (p.big ? 1.4 : 0.8));
  },
  die() {
    this.dead = true; this.deadT = 0; Sfx.crash(); FX.shake(14, 0.45); FX.flash(COL.red, 0.25);
    FX.burst(this.PX, this.y, 40, COL.red, { speed: 420, life: 0.9, size: 6, gravity: 700 });
    FX.burst(this.PX, this.y, 20, "#fff", { speed: 300, life: 0.5, size: 3, gravity: 300 });
  },
  idle(dt) { this.popups.forEach(p => p.t += dt); },
  scoreText() { return String(Math.floor(this.score)).padStart(5, "0"); },
  overSub() { return `Level ${this.level}  ·  ${Math.floor(this.dist / 10)} m`; },
  render(g) {
    const G = this.GROUND, t = this.t, sc = this.dist;
    const sky = g.createLinearGradient(0, 0, 0, G);
    sky.addColorStop(0, "#070b1c"); sky.addColorStop(1, "#1c1030");
    g.fillStyle = sky; g.fillRect(0, 0, W, GH);
    drawStars(g, this.stars, sc * 0.03, t);
    glowCircle(g, 1010, 120, 120, "#ff6b8a", 0.12);
    g.fillStyle = "#f6d6e0"; g.globalAlpha = 0.85; g.beginPath(); g.arc(1010, 120, 34, 0, Math.PI * 2); g.fill(); g.globalAlpha = 1;
    drawSkyline(g, this.far, sc * 0.15, G - 40, "#121735", "rgba(255,200,120,.35)");
    drawSkyline(g, this.near, sc * 0.4, G, "#0d1128", null);
    // ground
    g.fillStyle = "#0a0d1e"; g.fillRect(0, G, W, GH - G);
    g.strokeStyle = "rgba(255,59,78,.12)"; g.lineWidth = 1; g.beginPath();
    for (let x = -((sc) % 60); x < W; x += 60) { g.moveTo(x, G); g.lineTo(x - 70, GH); }
    g.stroke();
    // heartbeat ground line
    g.lineWidth = 3; g.strokeStyle = COL.red; g.beginPath();
    for (let x = 0; x <= W; x += 4) { const y = G + 2 + ecg((x + sc) / 520) * 20; x ? g.lineTo(x, y) : g.moveTo(x, y); }
    g.stroke();
    g.lineWidth = 9; g.strokeStyle = "rgba(255,59,78,.15)"; g.stroke();

    // sparks
    for (const s of this.sparks) {
      const bob = Math.sin(t * 4 + s.t) * 5;
      glowCircle(g, s.x, s.y + bob, 26, COL.gold, 0.3);
      g.save(); g.translate(s.x, s.y + bob); g.rotate(t * 2 + s.t);
      g.fillStyle = COL.gold; g.beginPath(); g.moveTo(0, -11); g.lineTo(8, 0); g.lineTo(0, 11); g.lineTo(-8, 0); g.closePath(); g.fill();
      g.restore();
    }
    // obstacles
    for (const o of this.obs) {
      if (o.kind === "drone") {
        const y = o.y + Math.sin(t * 5 + o.phase) * 4;
        g.strokeStyle = hexA(COL.violet, 0.25); g.setLineDash([4, 6]); g.beginPath(); g.moveTo(o.x, y + o.r); g.lineTo(o.x, G); g.stroke(); g.setLineDash([]);
        glowCircle(g, o.x, y, 46, COL.violet, 0.25);
        g.fillStyle = "#2a2160"; g.beginPath(); g.ellipse(o.x, y, o.r + 6, o.r - 3, 0, 0, Math.PI * 2); g.fill();
        g.strokeStyle = COL.violet; g.lineWidth = 2; g.stroke();
        g.strokeStyle = "rgba(220,215,255,.8)"; g.lineWidth = 2.5; g.beginPath();
        const rw = 22 * Math.abs(Math.sin(t * 40));
        g.moveTo(o.x - 14 - rw, y - o.r); g.lineTo(o.x - 14 + rw, y - o.r); g.moveTo(o.x + 14 - rw, y - o.r); g.lineTo(o.x + 14 + rw, y - o.r); g.stroke();
        g.fillStyle = (t * 4) % 1 < 0.5 ? COL.red : "#5b1020"; g.beginPath(); g.arc(o.x, y + 2, 4, 0, Math.PI * 2); g.fill();
      } else {
        const tall = o.kind === "tall";
        const gr = g.createLinearGradient(0, G - o.h, 0, G);
        gr.addColorStop(0, tall ? "#3a1240" : "#2a0f1c"); gr.addColorStop(1, "#140812");
        rrect(g, o.x, G - o.h, o.w, o.h + 2, 5); g.fillStyle = gr; g.fill();
        g.strokeStyle = tall ? COL.gold : COL.red; g.lineWidth = 2; g.stroke();
        g.fillStyle = tall ? COL.gold : COL.red; g.fillRect(o.x + 4, G - o.h + 4, o.w - 8, 3);
        if (tall) for (let yy = G - o.h + 18; yy < G - 8; yy += 18) { g.fillStyle = hexA(COL.gold, 0.25); g.fillRect(o.x + 6, yy, o.w - 12, 2); }
      }
    }
    // player trail + orb
    for (let i = 0; i < this.trail.length; i++) {
      const [x, y] = this.trail[i], k = i / this.trail.length;
      g.globalAlpha = k * 0.35; g.fillStyle = COL.red;
      g.beginPath(); g.arc(x - (this.trail.length - i) * 7, y, this.R * k * 0.9, 0, Math.PI * 2); g.fill();
    }
    g.globalAlpha = 1;
    if (!this.dead) {
      const R = this.R, sx = 1 + this.squash * 0.6, sy = 1 - this.squash * 0.6;
      glowCircle(g, this.PX, this.y, Input.held ? 80 : 54, COL.red, Input.held ? 0.5 : 0.3);
      g.save(); g.translate(this.PX, this.y + (this.onGround ? R * (1 - sy) : 0)); g.scale(sx, sy);
      const og = g.createRadialGradient(-5, -6, 2, 0, 0, R);
      og.addColorStop(0, "#ffb0b8"); og.addColorStop(0.45, COL.red); og.addColorStop(1, "#a3142a");
      g.fillStyle = og; g.beginPath(); g.arc(0, 0, R, 0, Math.PI * 2); g.fill();
      g.fillStyle = "rgba(255,255,255,.55)"; g.beginPath(); g.ellipse(-5, -7, 5, 3.2, -0.5, 0, Math.PI * 2); g.fill();
      g.restore();
    }
    FX.draw(g);
    for (const p of this.popups) {
      const a = 1 - p.t / (p.big ? 1.4 : 0.8);
      if (p.big) { const s = 1 + easeOut(p.t / 0.3) * 0.2; g.save(); g.translate(p.x, p.y); g.scale(s, s); text(g, p.text, 0, 0, { size: 54, weight: 900, color: COL.red, alpha: a }); g.restore(); }
      else text(g, p.text, p.x, p.y - p.t * 50, { size: 22, weight: 850, color: COL.gold, alpha: a });
    }
  },
  icon(g, cx, cy, t, on) {
    g.strokeStyle = hexA(COL.red, 0.6); g.lineWidth = 2; g.beginPath();
    for (let x = -60; x <= 60; x += 3) { const y = cy + 34 + ecg((x + t * 60) / 90) * 12; x === -60 ? g.moveTo(cx + x, y) : g.lineTo(cx + x, y); }
    g.stroke();
    const j = Math.abs(Math.sin(t * (on ? 3 : 1.6))) * 30;
    g.fillStyle = "#3a1240"; g.fillRect(cx + 16, cy + 6, 16, 28); g.strokeStyle = COL.red; g.strokeRect(cx + 16, cy + 6, 16, 28);
    glowCircle(g, cx - 18, cy + 20 - j, 26, COL.red, 0.4);
    g.fillStyle = COL.red; g.beginPath(); g.arc(cx - 18, cy + 20 - j, 11, 0, Math.PI * 2); g.fill();
  },
});
Scenes.register("run", RUN);

// ============================================================================
//  2. SKY GATE -- fly through the gates. Clench = flap.
// ============================================================================
const SKY = makeGame({
  title: "Sky Gate", howTo: "Clench to flap · fly through the gates", color: COL.cyan,
  blurb: ["Clench to flap.", "3 lives. Fly the gates!"], rearm: 0.15,
  PX: 330, R: 16, FLOOR: 512,
  stars: makeStars(120, 420), far: makeSkyline(3, 0, 50, 200),
  reset() {
    this.y = 250; this.vy = 0; this.started = false; this.gates = []; this.score = 0; this.speed = 200; this.lives = 3; this.invT = 0;
    this.nextX = W - 220; this.lastGapY = 260; this.dead = false; this.deadT = 0; this.wing = 0; this.scroll = 0; this.rot = 0;
  },
  gapSize() { return Math.max(215, 300 - this.score * 2.5); },
  addGate() {
    const gap = this.gapSize(), lo = 70 + gap / 2, hi = this.FLOOR - 40 - gap / 2;
    const y = clamp(this.lastGapY + rand(-150, 150), lo, hi);
    this.gates.push({ x: this.nextX, gy: y, gap, w: 84, passed: false });
    this.lastGapY = y; this.nextX += rand(440, 510);
  },
  press() {
    if (this.dead) return;
    this.started = true; this.vy = -470; this.wing = 1; Sfx.flap();
    FX.burst(this.PX - 14, this.y + 6, 5, "#bff5ff", { speed: 120, life: 0.3, size: 3, dir: Math.PI * 0.75, spread: 1, gravity: 200 });
  },
  step(dt) {
    this.wing = Math.max(0, this.wing - dt * 4);
    if (this.dead) {
      this.deadT += dt; this.vy += 1900 * dt; this.y = Math.min(this.FLOOR - this.R, this.y + this.vy * dt); this.rot = Math.min(1.5, this.rot + dt * 4);
      if (this.deadT > 0.9) this.gameOver();
      return;
    }
    if (!this.started) { this.y = 250 + Math.sin(this.playT * 3) * 10; this.scroll += 60 * dt; return; }
    this.speed = Math.min(290, this.speed + 1.5 * dt);
    this.invT = Math.max(0, this.invT - dt);
    const dx = this.speed * dt; this.scroll += dx;
    this.vy = Math.min(540, this.vy + 1200 * dt); this.y += this.vy * dt;
    this.rot = lerp(this.rot, clamp(this.vy / 750, -0.45, 1.1), 0.18);
    if (this.y < this.R) { this.y = this.R; this.vy = 0; }
    while (this.gates.length < 5) this.addGate();
    for (const gt of this.gates) gt.x -= dx;
    this.nextX -= dx;
    this.gates = this.gates.filter(gt => gt.x > -120);
    for (const gt of this.gates) {
      if (!gt.passed && gt.x + gt.w < this.PX) {
        gt.passed = true; this.score++; Sfx.point();
        if (this.score % 10 === 0) { Sfx.levelUp(); FX.flash(COL.cyan, 0.3); Toasts.show(`${this.score} gates!`, COL.cyan, 1.6); }
      }
      if (!this.invT && this.PX + this.R - 6 > gt.x && this.PX - this.R + 6 < gt.x + gt.w &&
          (this.y - this.R + 6 < gt.gy - gt.gap / 2 || this.y + this.R - 6 > gt.gy + gt.gap / 2)) { if (this.hit()) return; }
    }
    if (this.y + this.R > this.FLOOR) { this.y = this.FLOOR - this.R; this.vy = -430; if (!this.invT && this.hit()) return; }
  },
  hit() {   // returns true if that was the last life
    this.lives--;
    if (this.lives <= 0) { this.die(); return true; }
    this.invT = 1.6; Sfx.bad(); FX.shake(8, 0.3); FX.flash(COL.red, 0.2);
    FX.burst(this.PX, this.y, 16, COL.cyan, { speed: 260, life: 0.5, size: 4, gravity: 400 });
    Toasts.show(this.lives === 1 ? "Last life!" : `${this.lives} lives left`, COL.red, 1.4);
    return false;
  },
  die() {
    this.dead = true; this.deadT = 0; this.vy = -200; Sfx.crash(); FX.shake(12, 0.4); FX.flash("#fff", 0.2);
    FX.burst(this.PX, this.y, 34, COL.cyan, { speed: 360, life: 0.8, size: 5, gravity: 600 });
  },
  overSub() { return this.score === 1 ? "1 gate" : `${this.score} gates`; },
  render(g) {
    const t = this.t;
    const sky = g.createLinearGradient(0, 0, 0, this.FLOOR);
    sky.addColorStop(0, "#050a1a"); sky.addColorStop(1, "#0d2236");
    g.fillStyle = sky; g.fillRect(0, 0, W, GH);
    drawStars(g, this.stars, this.scroll * 0.05, t);
    glowCircle(g, 240, 110, 90, "#9fe8ff", 0.12);
    g.fillStyle = "#d9f6ff"; g.beginPath(); g.arc(240, 110, 26, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#050a1a"; g.beginPath(); g.arc(252, 102, 23, 0, Math.PI * 2); g.fill();
    drawSkyline(g, this.far, this.scroll * 0.25, this.FLOOR, "#10233a", "rgba(53,224,255,.30)");
    // gates
    for (const gt of this.gates) {
      const top = gt.gy - gt.gap / 2, bot = gt.gy + gt.gap / 2;
      for (const [y0, h, capY] of [[0, top, top - 18], [bot, this.FLOOR - bot, bot]]) {
        const gr = g.createLinearGradient(gt.x, 0, gt.x + gt.w, 0);
        gr.addColorStop(0, "#0b2a3a"); gr.addColorStop(0.5, "#114a63"); gr.addColorStop(1, "#0b2a3a");
        g.fillStyle = gr; g.fillRect(gt.x + 6, y0, gt.w - 12, h);
        rrect(g, gt.x, capY, gt.w, 18, 5); g.fillStyle = "#16627f"; g.fill(); g.strokeStyle = COL.cyan; g.lineWidth = 2; g.stroke();
      }
      g.fillStyle = hexA(COL.cyan, 0.07); g.fillRect(gt.x, top, gt.w, gt.gap);
    }
    // ground
    g.fillStyle = "#081420"; g.fillRect(0, this.FLOOR, W, GH - this.FLOOR);
    g.fillStyle = COL.cyan; g.fillRect(0, this.FLOOR, W, 2);
    g.fillStyle = "rgba(53,224,255,.15)";
    for (let x = -(this.scroll % 40); x < W; x += 40) g.fillRect(x, this.FLOOR + 14, 20, 3);
    // the craft (blinks while it's recovering from a hit)
    if ((!this.dead || this.deadT < 0.9) && !(this.invT && Math.floor(this.invT * 10) % 2)) {
      g.save(); g.translate(this.PX, this.y); g.rotate(this.rot);
      glowCircle(g, 0, 0, 54, COL.cyan, Input.held ? 0.42 : 0.22);
      // tail fin
      g.fillStyle = COL.red; g.beginPath(); g.moveTo(-20, -4); g.lineTo(-30, -20); g.lineTo(-12, -9); g.closePath(); g.fill();
      // body
      const bg2 = g.createLinearGradient(0, -13, 0, 13); bg2.addColorStop(0, "#ffffff"); bg2.addColorStop(1, "#b9d9e6");
      rrect(g, -24, -13, 48, 26, 13); g.fillStyle = bg2; g.fill();
      g.fillStyle = COL.red; g.fillRect(-14, -13, 5, 26);
      // visor
      rrect(g, 4, -9, 16, 12, 6); g.fillStyle = "#0b2a3a"; g.fill();
      g.fillStyle = COL.cyan; g.fillRect(8, -6, 8, 3);
      // flapping wing
      const wa = -1.0 * this.wing + 0.2 * Math.sin(t * 8);
      g.save(); g.translate(-2, 3); g.rotate(wa);
      g.fillStyle = COL.cyan; g.beginPath(); g.moveTo(4, 0); g.lineTo(-22, 12); g.lineTo(-4, 9); g.closePath(); g.fill();
      g.restore();
      g.restore();
    }
    FX.draw(g);
    if (this.phase !== "count" && this.phase !== "intro") drawHearts(g, this.lives, 3, 44, 78);
    if (this.phase === "play" && !this.started) text(g, "Clench to flap!", W / 2, 360, { size: 30, weight: 850, color: COL.cyan, alpha: 0.6 + 0.4 * Math.sin(t * 5) });
  },
  icon(g, cx, cy, t, on) {
    g.fillStyle = "#114a63"; g.fillRect(cx + 18, cy - 60, 24, 38); g.fillRect(cx + 18, cy + 18, 24, 50);
    g.fillStyle = COL.cyan; g.fillRect(cx + 14, cy - 26, 32, 6); g.fillRect(cx + 14, cy + 16, 32, 6);
    const y = cy + Math.sin(t * (on ? 4 : 2)) * 12;
    glowCircle(g, cx - 18, y, 28, COL.cyan, 0.4);
    g.fillStyle = "#e9fbff"; rrect(g, -10 + cx - 18 - 4, y - 8, 28, 16, 8); g.fill();
    g.fillStyle = COL.red; g.fillRect(cx - 32, y - 8, 6, 16);
  },
});
Scenes.register("sky", SKY);

// ============================================================================
//  3. CAVE GLIDE -- hold the clench to climb, relax to sink.
// ============================================================================
const CAVE = makeGame({
  title: "Cave Glide", howTo: "HOLD the clench to climb · relax to sink", color: COL.green,
  blurb: ["Hold to climb.", "Relax to sink. 3 lives."], rearm: 0.08,
  PX: 270, STEP: 16,
  reset() {
    this.y = GH / 2; this.vy = 0; this.dist = 0; this.score = 0; this.speed = 220; this.started = false; this.lives = 3; this.invT = 0;
    this.cols = []; this.c = GH / 2; this.cv = 0; this.spikes = []; this.dead = false; this.deadT = 0; this.nextSpike = 1800; this.thrust = 0;
    for (let x = 0; x < W + this.STEP * 2; x += this.STEP) this.addCol(x, true);
  },
  gap() { return Math.max(250, 390 - this.dist * 0.006); },
  addCol(x, flat) {
    const gp = this.gap();
    if (!flat) {
      this.cv += rand(-1, 1) * 1.4; this.cv *= 0.96; this.cv = clamp(this.cv, -4.5, 4.5);
      this.c += this.cv;
      const lo = 40 + gp / 2, hi = GH - 40 - gp / 2;
      if (this.c < lo) { this.c = lo; this.cv = Math.abs(this.cv); }
      if (this.c > hi) { this.c = hi; this.cv = -Math.abs(this.cv); }
    }
    this.cols.push({ x, top: this.c - gp / 2, bot: this.c + gp / 2, jt: rand(-5, 5), jb: rand(-5, 5) });
  },
  at(x) {
    const c = this.cols, i = clamp(Math.floor((x - c[0].x) / this.STEP), 0, c.length - 2);
    const a = c[i], b = c[i + 1], k = clamp((x - a.x) / this.STEP, 0, 1);
    return [lerp(a.top, b.top, k), lerp(a.bot, b.bot, k)];
  },
  begin() { this.startT = 0; },
  press() { this.started = true; },
  step(dt) {
    if (this.dead) { this.deadT += dt; if (this.deadT > 0.9) this.gameOver(); return; }
    this.startT += dt;
    if (!this.started && this.startT > 2.5) this.started = true;
    if (!this.started) { this.y = lerp(this.y, (this.at(this.PX)[0] + this.at(this.PX)[1]) / 2, 0.08); return; }
    this.speed = Math.min(400, this.speed + 3.5 * dt);
    this.invT = Math.max(0, this.invT - dt);
    const dx = this.speed * dt;
    this.dist += dx; this.score = this.dist / 10;
    for (const c of this.cols) c.x -= dx;
    while (this.cols.length && this.cols[1].x < -this.STEP) this.cols.shift();
    while (this.cols[this.cols.length - 1].x < W + this.STEP) this.addCol(this.cols[this.cols.length - 1].x + this.STEP, false);
    // stalactites / stalagmites
    this.nextSpike -= dx;
    if (this.nextSpike <= 0) {
      const fromTop = Math.random() < 0.5, [tp, bt] = this.at(W + 40), gp = bt - tp;
      this.spikes.push({ x: W + 40, w: 44, fromTop, len: gp * rand(0.22, 0.34) });
      this.nextSpike = rand(900, 1400) - Math.min(300, this.dist * 0.01);
    }
    for (const s of this.spikes) s.x -= dx;
    this.spikes = this.spikes.filter(s => s.x > -60);
    // flight: gentle, floaty physics so the muscle's small delay doesn't matter much
    this.thrust = lerp(this.thrust, Input.held ? 1 : 0, 0.25);
    this.vy += (Input.held ? -1250 : 900) * dt;
    this.vy = clamp(this.vy, -270, 290);
    this.y += this.vy * dt;
    if (Input.held && Math.random() < 0.7) FX.burst(this.PX - 22, this.y + 4, 1, Math.random() < 0.5 ? COL.gold : COL.orange, { speed: 220, life: 0.35, size: 4, dir: Math.PI + 0.35, spread: 0.5, gravity: 300 });
    // collisions
    if (this.invT) return;
    for (const ox of [-10, 0, 12]) {
      const [tp, bt] = this.at(this.PX + ox);
      if (this.y - 7 < tp || this.y + 7 > bt) { this.hit(); return; }
    }
    for (const s of this.spikes) {
      if (this.PX + 12 < s.x - s.w / 2 || this.PX - 12 > s.x + s.w / 2) continue;
      const [tp, bt] = this.at(s.x), k = 1 - Math.abs(this.PX - s.x) / (s.w / 2 + 12);
      const tip = s.fromTop ? tp + s.len * k : bt - s.len * k;
      if (s.fromTop ? this.y - 7 < tip : this.y + 7 > tip) { this.hit(); return; }
    }
  },
  hit() {
    this.lives--;
    if (this.lives <= 0) { this.die(); return; }
    const [tp, bt] = this.at(this.PX);
    this.y = lerp(this.y, (tp + bt) / 2, 0.6); this.vy = 0; this.invT = 1.8;
    Sfx.bad(); FX.shake(8, 0.3); FX.flash(COL.red, 0.2);
    FX.burst(this.PX, this.y, 18, COL.green, { speed: 260, life: 0.5, size: 4, gravity: 300 });
    Toasts.show(this.lives === 1 ? "Last life!" : `${this.lives} lives left`, COL.red, 1.4);
  },
  die() {
    this.dead = true; this.deadT = 0; Sfx.crash(); FX.shake(14, 0.45); FX.flash(COL.green, 0.2);
    FX.burst(this.PX, this.y, 40, COL.green, { speed: 380, life: 0.9, size: 5, gravity: 500 });
  },
  scoreText() { return Math.floor(this.score) + " m"; },
  fmtBest(b) { return b + " m"; },
  overSub() { return "Distance flown"; },
  render(g) {
    const t = this.t;
    const bg = g.createLinearGradient(0, 0, 0, GH);
    bg.addColorStop(0, "#0a2420"); bg.addColorStop(0.5, "#123b34"); bg.addColorStop(1, "#0a2420");
    g.fillStyle = bg; g.fillRect(0, 0, W, GH);
    // distant cave layers (parallax)
    for (const [k, col, amp, base] of [[0.15, "#0c2c27", 70, 60], [0.35, "#0a241f", 50, 30]]) {
      for (const top of [true, false]) {
        g.beginPath(); g.moveTo(0, top ? 0 : GH);
        for (let x = 0; x <= W; x += 40) {
          const u = (x + this.dist * k) / 40, h = base + amp * (0.5 + 0.5 * Math.sin(u * 1.7) * Math.cos(u * 0.63));
          g.lineTo(x, top ? h : GH - h);
        }
        g.lineTo(W, top ? 0 : GH); g.closePath(); g.fillStyle = col; g.fill();
      }
    }
    // floating spores
    for (let i = 0; i < 26; i++) {
      const x = ((i * 97 - this.dist * 0.5) % W + W) % W, y = (i * 131) % GH + Math.sin(t + i) * 8;
      g.fillStyle = hexA(COL.green, 0.18 + 0.12 * Math.sin(t * 2 + i)); g.fillRect(x, y, 3, 3);
    }
    // walls
    const c = this.cols;
    for (const top of [true, false]) {
      const edge = k => top ? k.top + k.jt : k.bot + k.jb;
      g.beginPath(); g.moveTo(c[0].x, top ? 0 : GH);
      for (const k of c) g.lineTo(k.x, edge(k));
      g.lineTo(c[c.length - 1].x, top ? 0 : GH); g.closePath();
      const wg = top ? g.createLinearGradient(0, 0, 0, GH / 2) : g.createLinearGradient(0, GH, 0, GH / 2);
      wg.addColorStop(0, "#010504"); wg.addColorStop(1, "#06140f");
      g.fillStyle = wg; g.fill();
      g.beginPath(); for (let i = 0; i < c.length; i++) { const yy = edge(c[i]); i ? g.lineTo(c[i].x, yy) : g.moveTo(c[i].x, yy); }
      g.strokeStyle = hexA(COL.green, 0.16); g.lineWidth = 12; g.stroke();
      g.strokeStyle = COL.green; g.lineWidth = 2.5; g.stroke();
    }
    // spikes
    for (const s of this.spikes) {
      const [tp, bt] = this.at(s.x);
      g.beginPath();
      if (s.fromTop) { g.moveTo(s.x - s.w / 2, tp - 6); g.lineTo(s.x + s.w / 2, tp - 6); g.lineTo(s.x, tp + s.len); }
      else { g.moveTo(s.x - s.w / 2, bt + 6); g.lineTo(s.x + s.w / 2, bt + 6); g.lineTo(s.x, bt - s.len); }
      g.closePath(); g.fillStyle = "#123a2c"; g.fill(); g.strokeStyle = COL.gold; g.lineWidth = 2; g.stroke();
    }
    FX.draw(g);
    // the glider (blinks while recovering from a hit)
    if (!this.dead && !(this.invT && Math.floor(this.invT * 10) % 2)) {
      g.save(); g.translate(this.PX, this.y); g.rotate(clamp(this.vy / 900, -0.4, 0.4));
      glowCircle(g, 0, 0, 56, COL.green, 0.2 + this.thrust * 0.25);
      g.fillStyle = "#e8fff2"; g.beginPath(); g.moveTo(24, 0); g.lineTo(-16, -14); g.lineTo(-10, 0); g.lineTo(-16, 14); g.closePath(); g.fill();
      g.fillStyle = COL.green; g.beginPath(); g.moveTo(10, 0); g.lineTo(-4, -6); g.lineTo(-4, 6); g.closePath(); g.fill();
      if (this.thrust > 0.1) { g.fillStyle = hexA(COL.gold, this.thrust); g.beginPath(); g.moveTo(-12, -6); g.lineTo(-12 - 22 * this.thrust * (0.8 + Math.random() * 0.4), 0); g.lineTo(-12, 6); g.closePath(); g.fill(); }
      g.restore();
    }
    if (this.phase !== "count" && this.phase !== "intro") drawHearts(g, this.lives, 3, 44, 78);
    if (this.phase === "play" && !this.started) text(g, "Hold the clench to climb", W / 2, 120, { size: 28, weight: 850, color: COL.green, alpha: 0.6 + 0.4 * Math.sin(t * 5) });
    // altitude bar showing your muscle "throttle"
    if (this.phase === "play") {
      rrect(g, 30, 140, 14, 280, 7); g.fillStyle = "#0b1a1c"; g.fill();
      const h = 280 * this.thrust; rrect(g, 30, 420 - h, 14, h, 7); g.fillStyle = COL.gold; g.fill();
      text(g, "THRUST", 37, 440, { size: 11, weight: 800, color: COL.muted, spacing: 1 });
    }
  },
  icon(g, cx, cy, t, on) {
    g.fillStyle = "#123a2c";
    g.beginPath(); g.moveTo(cx - 60, cy - 70); for (let x = -60; x <= 60; x += 10) g.lineTo(cx + x, cy - 40 + Math.sin(x * 0.08 + t) * 10); g.lineTo(cx + 60, cy - 70); g.fill();
    g.beginPath(); g.moveTo(cx - 60, cy + 70); for (let x = -60; x <= 60; x += 10) g.lineTo(cx + x, cy + 40 + Math.sin(x * 0.08 + t + 2) * 10); g.lineTo(cx + 60, cy + 70); g.fill();
    const y = cy + Math.sin(t * (on ? 3 : 1.5)) * 18;
    glowCircle(g, cx, y, 30, COL.green, 0.4);
    g.fillStyle = "#e8fff2"; g.beginPath(); g.moveTo(cx + 18, y); g.lineTo(cx - 12, y - 10); g.lineTo(cx - 7, y); g.lineTo(cx - 12, y + 10); g.closePath(); g.fill();
  },
});
Scenes.register("cave", CAVE);

// ============================================================================
//  4. QUICK DRAW -- reaction time. Wait for it... clench!
// ============================================================================
const QUICK = makeGame({
  title: "Quick Draw", howTo: "Wait for GREEN, then clench as fast as you can", color: COL.gold,
  blurb: ["Test your reactions.", "Don't jump the gun!"], rearm: 0.05, lowerIsBetter: true,
  ROUNDS: 5,
  reset() { this.round = 0; this.times = []; this.st = "relax"; this.stT = 0; this.goAt = 0; this.last = null; this.decoyAt = -1; this.score = 0; this.falseStarts = 0; this.rings = []; },
  begin() { this.next(); },
  next() {
    this.st = Input.held ? "relax" : "wait"; this.stT = 0;
    this.waitFor = rand(1.6, 3.8);
    this.decoyAt = this.round >= 1 && Math.random() < 0.35 ? rand(0.6, this.waitFor - 0.7) : -1;
  },
  press(e) {
    if (this.st === "wait" || this.st === "relax") {
      this.st = "early"; this.stT = 0; this.falseStarts++; Sfx.bad(); FX.shake(8, 0.3);
    } else if (this.st === "go") {
      const ms = Math.max(1, Math.round((e.t - this.goAt) * 1000));
      this.times.push(ms); this.last = ms; this.round++;
      this.st = "result"; this.stT = 0; Sfx.point();
      this.rings.push({ t: 0 });
      FX.burst(W / 2, 270, 30, COL.green, { speed: 380, life: 0.7, size: 5, gravity: 0 });
    }
  },
  step(dt) {
    this.stT += dt;
    for (const r of this.rings) r.t += dt;
    this.rings = this.rings.filter(r => r.t < 1);
    if (this.st === "relax" && !Input.held) { this.st = "wait"; this.stT = 0; }
    else if (this.st === "wait") {
      if (this.decoyAt > 0 && this.stT >= this.decoyAt && this.stT < this.decoyAt + 0.5) this.decoy = true; else this.decoy = false;
      if (this.stT >= this.waitFor) { this.st = "go"; this.stT = 0; this.goAt = now(); Sfx.go(); FX.flash(COL.green, 0.15); }
    } else if (this.st === "go" && this.stT > 2.5) {
      this.times.push(2500); this.last = 2500; this.round++; this.st = "result"; this.stT = 0; Sfx.bad();
    } else if (this.st === "result" && this.stT > 1.4) {
      if (this.round >= this.ROUNDS) { this.score = Math.round(this.times.reduce((a, b) => a + b, 0) / this.times.length); this.gameOver(); }
      else this.next();
    } else if (this.st === "early" && this.stT > 1.5) this.next();
  },
  finalScore() { return this.score; },
  scoreText() { return `Round ${Math.min(this.round + 1, this.ROUNDS)}/${this.ROUNDS}`; },
  fmtBest(b) { return b + " ms"; },
  overTitle() { return "YOUR AVERAGE"; },
  overScore() { return this.score + " ms"; },
  overSub() {
    const best = Math.min(...this.times);
    const r = this.score < 260 ? "Lightning reflexes!" : this.score < 340 ? "Sharp!" : this.score < 450 ? "Solid" : "Warming up";
    return `${r}  ·  fastest ${best} ms` + (this.falseStarts ? `  ·  ${this.falseStarts} false start${this.falseStarts > 1 ? "s" : ""}` : "");
  },
  render(g) {
    const t = this.t, cx = W / 2, cy = 270;
    let col = "#1a2238", label = "WAIT…", sub = "Relax… wait for green";
    if (this.phase === "play") {
      if (this.st === "relax") { label = "RELAX"; sub = "Let go of the clench first"; }
      if (this.st === "wait" && this.decoy) { col = "#3b2a08"; label = "NOT YET"; sub = "That's a trick. Hold still!"; }
      if (this.st === "go") { col = "#0f5a34"; label = "CLENCH!"; sub = ""; }
      if (this.st === "result") { col = "#10223c"; label = this.last >= 2500 ? "Too slow" : this.last + " ms"; sub = this.last < 250 ? "Lightning!" : this.last < 350 ? "Fast!" : "Nice"; }
      if (this.st === "early") { col = "#4a0f18"; label = "TOO SOON!"; sub = "Wait for green"; }
    }
    const bg = g.createRadialGradient(cx, cy, 50, cx, cy, 700);
    bg.addColorStop(0, col); bg.addColorStop(1, "#070a12");
    g.fillStyle = bg; g.fillRect(0, 0, W, GH);
    // target circle
    const pulse = this.st === "wait" ? 1 + Math.sin(t * 3) * 0.02 : this.st === "go" ? 1 + Math.sin(t * 20) * 0.03 : 1;
    const ringCol = this.st === "go" ? COL.green : this.st === "early" ? COL.red : this.decoy ? COL.gold : "#3a4766";
    g.save(); g.translate(cx, cy); g.scale(pulse, pulse);
    if (this.st === "go") glowCircle(g, 0, 0, 260, COL.green, 0.45);
    g.lineWidth = 10; g.strokeStyle = ringCol; g.beginPath(); g.arc(0, 0, 150, 0, Math.PI * 2); g.stroke();
    g.fillStyle = "rgba(0,0,0,.25)"; g.beginPath(); g.arc(0, 0, 145, 0, Math.PI * 2); g.fill();
    g.restore();
    for (const r of this.rings) { g.strokeStyle = hexA(COL.green, 1 - r.t); g.lineWidth = 4; g.beginPath(); g.arc(cx, cy, 150 + r.t * 220, 0, Math.PI * 2); g.stroke(); }
    text(g, label, cx, cy - 6, { size: label.length > 5 ? 50 : 64, weight: 900, color: this.st === "go" ? "#fff" : COL.ink });
    if (sub) text(g, sub, cx, cy + 50, { size: 20, color: COL.muted });
    FX.draw(g);
    // round dots + times
    for (let i = 0; i < this.ROUNDS; i++) {
      const x = cx - (this.ROUNDS - 1) * 70 + i * 140, y = 486, done = i < this.times.length;
      rrect(g, x - 58, y - 24, 116, 48, 14); g.fillStyle = done ? "#13233b" : "#0d1424"; g.fill();
      g.strokeStyle = i === this.times.length && this.phase === "play" ? COL.gold : COL.line; g.lineWidth = 2; g.stroke();
      text(g, done ? (this.times[i] >= 2500 ? "—" : this.times[i] + " ms") : `#${i + 1}`, x, y + 1, { size: 18, weight: 800, color: done ? COL.ink : COL.dim });
    }
  },
  icon(g, cx, cy, t, on) {
    const goNow = (t % 2.4) > 1.6;
    if (goNow) glowCircle(g, cx, cy, 70, COL.green, 0.5);
    g.lineWidth = 6; g.strokeStyle = goNow ? COL.green : "#3a4766"; g.beginPath(); g.arc(cx, cy, 40, 0, Math.PI * 2); g.stroke();
    text(g, goNow ? "GO" : "…", cx, cy + 1, { size: 26, weight: 900, color: goNow ? "#fff" : COL.muted });
  },
});
Scenes.register("quick", QUICK);

// ============================================================================
//  5. POWER METER -- how hard can you squeeze? (needs the live signal)
// ============================================================================
const POWER = makeGame({
  title: "Power Meter", howTo: "Squeeze as HARD as you can when it says GO", color: COL.orange,
  blurb: ["One big squeeze.", "Can you ring the bell?"], rearm: 0.1, autoMenu: 9,
  BELL: 500,
  reset() { this.st = "ready"; this.stT = 0; this.peak = 0; this.cur = 0; this.power = 0; this.puck = 0; this.rung = false; this.score = 0; this.sm = []; },
  available() { return Box.mode !== "button"; },
  begin() {
    this.st = "squeeze"; this.stT = 0; this.peak = 0;
    if (Box.mode === "sim") Wave.simLevel = rand(1.6, 7.2);
  },
  press() {},
  step(dt) {
    if (!this.available()) return;
    this.stT += dt;
    // smoothed activity right now
    const e = Wave.latestEnv();
    this.sm.push(e); if (this.sm.length > 6) this.sm.shift();
    const avg = this.sm.reduce((a, b) => a + b, 0) / this.sm.length;
    this.cur = lerp(this.cur, avg, 0.35);
    if (this.st === "squeeze") {
      this.peak = Math.max(this.peak, avg);
      if (this.stT > 3) {
        this.power = Math.round(this.peak / Math.max(5, Box.threshold) * 100);
        this.st = "reveal"; this.stT = 0; Sfx.tone(200, 1.1, { type: "sawtooth", vol: 0.08, slide: 600 });
      }
    } else if (this.st === "reveal") {
      this.puck = easeOut(this.stT / 1.1) * this.power;
      if (!this.rung && this.stT > 1.1 && this.power >= this.BELL) { this.rung = true; Sfx.bell(); FX.flash(COL.gold, 0.4); FX.burst(W / 2 + 180, 96, 60, COL.gold, { speed: 420, life: 1.1, size: 5, gravity: 300 }); }
      if (this.stT > 1.6) {
        this.score = this.power;
        const top = Store.get("power.top", []); top.push(this.power); top.sort((a, b) => b - a); Store.set("power.top", top.slice(0, 5));
        this.gameOver();
      }
    }
  },
  rank(p) { return p >= this.BELL ? "BELL RINGER!" : p >= 360 ? "Mighty" : p >= 250 ? "Strong" : p >= 150 ? "Firm" : "Feather"; },
  scoreText() { return this.st === "squeeze" ? Math.max(0, 3 - this.stT).toFixed(1) + " s" : this.st === "ready" ? "" : String(Math.round(this.puck)); },
  overTitle() { return "POWER"; },
  overSub() { const top = Store.get("power.top", []); return `${this.rank(this.power)}  ·  Top 5: ${top.join(", ")}`; },
  render(g) {
    const t = this.t;
    const bg = g.createLinearGradient(0, 0, 0, GH);
    bg.addColorStop(0, "#160b05"); bg.addColorStop(1, "#070a12");
    g.fillStyle = bg; g.fillRect(0, 0, W, GH);
    if (!this.available()) {
      text(g, "Power Meter needs the live muscle signal", W / 2, 220, { size: 32, weight: 850 });
      text(g, "Upload the new box code (v9) with the Arduino app, then reconnect.", W / 2, 266, { size: 18, color: COL.muted });
      text(g, "Press Esc for the menu", W / 2, 340, { size: 18, color: COL.dim });
      return;
    }
    // the tower
    const tx = W / 2 + 180, top = 96, bot = 500, max = this.BELL * 1.1;
    const yOf = v => bot - clamp(v / max, 0, 1) * (bot - top);
    rrect(g, tx - 34, top - 10, 68, bot - top + 20, 18); g.fillStyle = "#120c08"; g.fill(); g.strokeStyle = "#3a2614"; g.lineWidth = 2; g.stroke();
    const seg = [[0, "#35e0ff"], [150, "#3ddc84"], [250, "#ffc845"], [360, "#ff8a3d"], [this.BELL, "#ff3b4e"]];
    for (let i = 0; i < seg.length; i++) {
      const a = seg[i][0], b = i + 1 < seg.length ? seg[i + 1][0] : max;
      g.fillStyle = hexA(seg[i][1], 0.18); g.fillRect(tx - 24, yOf(b), 48, yOf(a) - yOf(b));
      g.fillStyle = seg[i][1]; g.fillRect(tx - 24, yOf(a) - 2, 48, 2);
      if (i) text(g, ["", "Firm", "Strong", "Mighty", "BELL"][i], tx + 46, yOf(a), { size: 14, weight: 750, color: seg[i][1], align: "left" });
    }
    // bell
    const bellShake = this.rung ? Math.sin(t * 30) * Math.max(0, 1 - (this.stT - 1.1)) * 0.3 : 0;
    g.save(); g.translate(tx, top - 34); g.rotate(bellShake);
    if (this.rung) glowCircle(g, 0, 10, 90, COL.gold, 0.5);
    g.fillStyle = this.rung ? COL.gold : "#7a5a1a";
    g.beginPath(); g.moveTo(-26, 22); g.quadraticCurveTo(-24, -18, 0, -20); g.quadraticCurveTo(24, -18, 26, 22); g.closePath(); g.fill();
    g.fillRect(-30, 20, 60, 6); g.beginPath(); g.arc(0, 30, 6, 0, Math.PI * 2); g.fill();
    g.restore();
    // live level or puck
    const v = this.st !== "reveal" ? this.cur / Math.max(5, Box.threshold) * 100 : this.puck;
    const pk = this.st !== "reveal" ? this.peak / Math.max(5, Box.threshold) * 100 : this.power;
    g.fillStyle = hexA(COL.orange, 0.5); g.fillRect(tx - 24, yOf(v), 48, bot - yOf(v));
    g.strokeStyle = "#fff"; g.lineWidth = 2; g.beginPath(); g.moveTo(tx - 30, yOf(pk)); g.lineTo(tx + 30, yOf(pk)); g.stroke();
    glowCircle(g, tx, yOf(v), 40, COL.orange, 0.5);
    rrect(g, tx - 30, yOf(v) - 9, 60, 18, 9); g.fillStyle = "#fff"; g.fill();
    // left side: instructions / numbers
    const lx = 400;
    if (this.st === "ready") {
      text(g, "Get ready…", lx, 220, { size: 56, weight: 900, color: COL.orange });
      text(g, "Relax now. Squeeze when it says GO", lx, 276, { size: 19, color: COL.muted });
    } else if (this.st === "squeeze") {
      const s = 1 + Math.sin(t * 16) * 0.04;
      g.save(); g.translate(lx, 190); g.scale(s, s); text(g, "SQUEEZE!", 0, 0, { size: 68, weight: 900, color: COL.orange }); g.restore();
      text(g, Box.mode === "sim" ? "(hold Space: simulated strength)" : "Make the tightest fist you can", lx, 246, { size: 19, color: COL.muted });
      const p = clamp(this.stT / 3, 0, 1);
      g.lineWidth = 12; g.strokeStyle = COL.line; g.beginPath(); g.arc(lx, 370, 64, 0, Math.PI * 2); g.stroke();
      g.strokeStyle = COL.orange; g.beginPath(); g.arc(lx, 370, 64, -Math.PI / 2, -Math.PI / 2 + (1 - p) * Math.PI * 2); g.stroke();
      text(g, Math.round(pk) + "", lx, 370, { size: 34, weight: 900 });
      text(g, "best this squeeze", lx, 452, { size: 14, color: COL.dim });
    } else {
      text(g, String(Math.round(this.puck)), lx, 230, { size: 110, weight: 900, color: this.rung ? COL.gold : COL.ink });
      if (this.stT > 1.1 || this.phase === "over") text(g, this.rank(this.power), lx, 320, { size: 34, weight: 850, color: this.rung ? COL.gold : COL.orange });
    }
    FX.draw(g);
  },
  icon(g, cx, cy, t, on) {
    g.fillStyle = "#2a1a0c"; g.fillRect(cx - 9, cy - 46, 18, 100);
    const h = (Math.sin(t * (on ? 2.4 : 1.2)) * 0.5 + 0.5) * 92;
    g.fillStyle = COL.orange; g.fillRect(cx - 9, cy + 54 - h, 18, h);
    g.fillStyle = h > 80 ? COL.gold : "#7a5a1a"; g.beginPath(); g.arc(cx, cy - 54, 12, Math.PI, 0); g.fill(); g.fillRect(cx - 14, cy - 55, 28, 4);
  },
});
Scenes.register("power", POWER);

// ============================================================================
//  6. MORSE CODE -- short clench = dot, long clench = dash
// ============================================================================
const MORSE_TABLE = {
  A: ".-", B: "-...", C: "-.-.", D: "-..", E: ".", F: "..-.", G: "--.", H: "....", I: "..", J: ".---", K: "-.-", L: ".-..", M: "--",
  N: "-.", O: "---", P: ".--.", Q: "--.-", R: ".-.", S: "...", T: "-", U: "..-", V: "...-", W: ".--", X: "-..-", Y: "-.--", Z: "--..",
};
const MORSE_DECODE = Object.fromEntries(Object.entries(MORSE_TABLE).map(([k, v]) => [v, k]));
const MORSE = makeGame({
  title: "Morse Code", howTo: "Short clench = dot  ·  long clench = dash", color: COL.violet,
  blurb: ["Spell words in Morse.", "Short dot, long dash."], rearm: 0.08, lowerIsBetter: true, autoMenu: 10,
  DOT_MAX: 0.42, LETTER_GAP: 0.85, CLEAR_HOLD: 2.2,
  reset() {
    const long = pick(["ARM", "CODE", "MORSE", "PULSE", "HELLO", "ROBOT", "SPARK"]);
    this.words = ["E", "T", "SOS", "HI", long];
    this.wi = 0; this.li = 0; this.syms = ""; this.idleT = 0; this.score = 0; this.elapsed = 0;
    this.fb = null; this.holdStart = 0; this.shakeT = 0; this.done = false; this.wordFlash = 0;
  },
  press() { this.holdStart = now(); this.idleT = 0; MorseTone.start(); },
  release(d) {
    MorseTone.stop();
    if (this.done) return;
    if (d >= this.CLEAR_HOLD) { this.syms = ""; this.fb = { text: "Cleared", col: COL.muted, t: 0 }; return; }
    this.syms += d < this.DOT_MAX ? "." : "-";
    if (this.syms.length > 6) this.syms = this.syms.slice(-6);
    this.idleT = 0;
  },
  step(dt) {
    if (this.done) return;
    this.elapsed += dt; this.score = this.elapsed;
    this.shakeT = Math.max(0, this.shakeT - dt);
    this.wordFlash = Math.max(0, this.wordFlash - dt);
    if (this.fb) { this.fb.t += dt; if (this.fb.t > 1.3) this.fb = null; }
    if (!Input.held && this.syms) {
      this.idleT += dt;
      if (this.idleT >= this.LETTER_GAP) this.commit();
    }
  },
  commit() {
    const letter = MORSE_DECODE[this.syms] || "?", want = this.words[this.wi][this.li];
    if (letter === want) {
      this.li++; Sfx.point(); this.fb = { text: letter + "  ✓", col: COL.green, t: 0 };
      if (this.li >= this.words[this.wi].length) {
        this.wi++; this.li = 0; Sfx.good(); this.wordFlash = 0.8; FX.burst(W / 2 - 170, 140, 40, COL.violet, { speed: 380, life: 0.8, size: 5, gravity: 200 });
        if (this.wi >= this.words.length) { this.done = true; this.score = Math.round(this.elapsed * 10) / 10; setTimeout(() => this.gameOver(), 700); }
      }
    } else {
      Sfx.bad(); this.shakeT = 0.35;
      this.fb = { text: letter === "?" ? `${this.pretty(this.syms)} isn't a letter` : `That was ${letter}, try again`, col: COL.red, t: 0 };
    }
    this.syms = ""; this.idleT = 0;
  },
  pretty(s) { return s.split("").map(c => c === "." ? "•" : "—").join(" "); },
  finalScore() { return this.score; },
  scoreText() { return this.elapsed.toFixed(1) + " s"; },
  fmtBest(b) { return b + " s"; },
  overTitle() { return "ALL WORDS IN"; },
  overScore() { return this.score + " s"; },
  overSub() { return this.words.join(" · "); },
  render(g) {
    const t = this.t, cxL = W / 2 - 170;
    const bg = g.createLinearGradient(0, 0, 0, GH);
    bg.addColorStop(0, "#0d0a22"); bg.addColorStop(1, "#070a12");
    g.fillStyle = bg; g.fillRect(0, 0, W, GH);
    // progress
    text(g, `Word ${Math.min(this.wi + 1, this.words.length)} of ${this.words.length}`, cxL, 66, { size: 15, weight: 800, color: COL.muted, spacing: 2 });
    // target word
    const word = this.words[Math.min(this.wi, this.words.length - 1)], n = word.length, sp = 92;
    const sx = this.shakeT ? Math.sin(this.shakeT * 60) * 8 : 0;
    for (let i = 0; i < n; i++) {
      const x = cxL - (n - 1) * sp / 2 + i * sp + (i === this.li ? sx : 0), y = 150;
      const isDone = i < this.li || this.done, cur = i === this.li && !this.done;
      rrect(g, x - 38, y - 48, 76, 96, 14);
      g.fillStyle = isDone ? hexA(COL.green, 0.15) : cur ? hexA(COL.violet, 0.18) : "#10162a"; g.fill();
      g.strokeStyle = isDone ? COL.green : cur ? COL.violet : COL.line; g.lineWidth = cur ? 3 : 1.5; g.stroke();
      text(g, word[i], x, y + 2, { size: 58, weight: 900, color: isDone ? COL.green : COL.ink });
      if (cur) text(g, this.pretty(MORSE_TABLE[word[i]]), x, y + 76, { size: 22, weight: 800, color: COL.violet });
    }
    if (this.wordFlash) text(g, "WORD!", cxL, 262, { size: 40, weight: 900, color: COL.green, alpha: this.wordFlash / 0.8 });
    // what you're typing
    const shown = this.syms + (Input.held && this.phase === "play" ? (now() - this.holdStart >= this.DOT_MAX ? "-" : ".") : "");
    const sym = shown.split("");
    const w = 46;
    for (let i = 0; i < sym.length; i++) {
      const x = cxL - (sym.length - 1) * w / 2 + i * w, y = 330, live = Input.held && i === sym.length - 1;
      g.fillStyle = live ? COL.red : COL.ink;
      if (sym[i] === ".") { g.beginPath(); g.arc(x, y, 11, 0, Math.PI * 2); g.fill(); }
      else { rrect(g, x - 20, y - 8, 40, 16, 8); g.fill(); }
    }
    if (!sym.length) text(g, "…", cxL, 330, { size: 30, color: COL.dim });
    // hold bar
    const bw = 420, bx = cxL - bw / 2, by = 380, held = Input.held && this.phase === "play" ? now() - this.holdStart : 0;
    rrect(g, bx, by, bw, 18, 9); g.fillStyle = "#121a2e"; g.fill();
    const scale = 1.0, f = clamp(held / scale, 0, 1);
    rrect(g, bx, by, bw * f, 18, 9); g.fillStyle = held >= this.DOT_MAX ? COL.red : COL.cyan; g.fill();
    const mx = bx + bw * this.DOT_MAX / scale;
    g.fillStyle = COL.gold; g.fillRect(mx - 1, by - 6, 2, 30);
    text(g, "dot", bx + (mx - bx) / 2, by + 40, { size: 14, weight: 700, color: COL.cyan });
    text(g, "dash", mx + (bx + bw - mx) / 2, by + 40, { size: 14, weight: 700, color: COL.red });
    // letter gap timer
    if (this.syms && !Input.held) {
      const p = clamp(this.idleT / this.LETTER_GAP, 0, 1);
      text(g, "letter in…", cxL - 30, 450, { size: 14, color: COL.dim, align: "right" });
      rrect(g, cxL - 20, 444, 120 * (1 - p), 8, 4); g.fillStyle = COL.violet; g.fill();
    }
    if (this.fb) text(g, this.fb.text, cxL, 492, { size: 24, weight: 850, color: this.fb.col, alpha: 1 - clamp((this.fb.t - 0.9) / 0.4, 0, 1) });
    text(g, `Hold ${this.CLEAR_HOLD} s to clear`, cxL, 530, { size: 13, color: COL.dim });
    // chart
    const px = 900, py = 96;
    rrect(g, px, py - 30, 350, 450, 16); g.fillStyle = "#0d1326"; g.fill(); g.strokeStyle = COL.line; g.lineWidth = 1.5; g.stroke();
    text(g, "MORSE CHART", px + 175, py - 6, { size: 13, weight: 800, color: COL.muted, spacing: 3 });
    const keys = Object.keys(MORSE_TABLE);
    keys.forEach((k, i) => {
      const col = Math.floor(i / 13), row = i % 13, x = px + 30 + col * 170, y = py + 24 + row * 30;
      const hot = k === word[this.li] && !this.done;
      if (hot) { rrect(g, x - 14, y - 13, 150, 26, 8); g.fillStyle = hexA(COL.violet, 0.25); g.fill(); }
      text(g, k, x, y, { size: 17, weight: 850, color: hot ? COL.ink : COL.muted, align: "left" });
      text(g, this.pretty(MORSE_TABLE[k]), x + 30, y, { size: 15, weight: 700, color: hot ? COL.violet : COL.dim, align: "left" });
    });
    FX.draw(g);
  },
  icon(g, cx, cy, t, on) {
    const p = (t * (on ? 1.3 : 0.7)) % 9;
    let x = cx - 50;
    for (let i = 0; i < 6; i++) {
      const c = ".-.--."[i]; const lit = Math.floor(p) === i;
      g.fillStyle = lit ? COL.violet : hexA(COL.violet, 0.4);
      if (c === ".") { g.beginPath(); g.arc(x + 6, cy, 6, 0, Math.PI * 2); g.fill(); x += 20; }
      else { rrect(g, x, cy - 5, 22, 10, 5); g.fill(); x += 30; }
    }
    text(g, "SOS", cx, cy + 36, { size: 18, weight: 900, color: COL.violet });
  },
});
Scenes.register("morse", MORSE);

boot();
