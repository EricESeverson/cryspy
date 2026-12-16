"use strict";
// One timeline from the typed message to the digest. The timeline is a list of
// segments; each has a base scene (what is at rest) and animations (rows of bits
// moving, shifting or merging). render(T) is a pure function of the time T, so
// the slider can scrub forwards and backwards.
(function () {
  const { K, FUNCS, shift, apply, ch, maj, add, trace, hex } = window.SHA;
  const REG = "abcdefgh";
  const MAX_BYTES = 119; // two blocks keep the message strip readable
  const UNIT = 0.55; // seconds per timeline unit at 1x
  const MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
  const SANS = '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';

  // Logical coordinates; the canvas is scaled to the page width.
  const LAYOUTS = {
    wide: {
      W: 1000, H: 720, lf: 11,
      text: { x: 40, y: 24, w: 920 },
      mini: { x: 40, y: 54, c: 3, gap: 16 },
      Hr: { x: 520, y: 54, c: 7, p: 9 },
      regs: { x: 520, y: 162, c: 13, p: 18 },
      ws: { x: 520, y: 340, c: 13, p: 20 },
      sched: { x: 40, y: 162, c: 6, p: 8 },
      K: { x: 310, y: 162, c: 3, p: 8 },
      digest: { x: 40, y: 704, size: 15 },
    },
    narrow: {
      W: 480, H: 1240, lf: 9,
      text: { x: 12, y: 24, w: 456 },
      mini: { x: 12, y: 64, c: 3, gap: 12 },
      Hr: { x: 64, y: 144, c: 7, p: 9 },
      regs: { x: 64, y: 248, c: 11, p: 15 },
      ws: { x: 64, y: 400, c: 11, p: 17 },
      sched: { x: 40, y: 594, c: 7, p: 9 },
      K: { x: 350, y: 594, c: 3, p: 9 },
      digest: { x: 12, y: 1214, size: 11 },
    },
  };

  const $ = (id) => document.getElementById(id);
  const canvas = $("stage");
  const ctx = canvas.getContext("2d");
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const ease = (p) => (p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2);

  let L = LAYOUTS.wide;
  let th = {};
  let tl = null; // { segs, total, chapters, tr, ... }
  let T = 0;

  // --- theme ---------------------------------------------------------------
  function readTheme() {
    const cs = getComputedStyle(document.documentElement);
    const g = (n) => cs.getPropertyValue(n).trim();
    th = {
      ink: g("--ink"), muted: g("--muted"), line: g("--line"), faint: g("--faint"), panel: g("--panel"),
      bg: g("--bg"), accent: g("--accent"), msg: g("--msg"), one: g("--one"), zero: g("--zero"),
      len: g("--len"), f: g("--f"), g: g("--g"), hueL: g("--hue-l"), shadow: g("--shadow"),
    };
  }

  // --- rows ----------------------------------------------------------------
  // A row is { v, n=32, x, y, c, alpha, label, hex, colors, hue, src }.
  // colors: theme key or array of keys per bit. hue: color bits by src[j], their
  // original position, so a rotation shows where every bit went.
  const ID = Array.from({ length: 32 }, (_, j) => j);
  const bitOf = (v, j, n = 32) => (v >>> (n - 1 - j)) & 1;
  const fontPx = (c) => Math.min(L.lf, Math.max(8, c * 0.85));

  function at(area, i) {
    const a = L[area];
    return { x: a.x, y: a.y + i * a.p, c: a.c };
  }
  function row(v, area, i, extra) {
    return Object.assign({ v }, at(area, i), extra);
  }
  const wsRow = (v, i, label, extra) => row(v, "ws", i, Object.assign({ label, hex: true }, extra));
  const regRow = (v, i) => row(v, "regs", i, { label: REG[i], hex: true });
  const hRow = (v, i, name) => row(v, "Hr", i, { label: name + i, hex: true });

  function drawCell(x, y, c, bit, fill, a, digits) {
    const g = c >= 6 ? 1 : c * 0.18;
    ctx.globalAlpha = a;
    ctx.fillStyle = fill;
    ctx.fillRect(x, y, c - g, c - g);
    if (digits) {
      ctx.fillStyle = bit ? th.panel : th.muted;
      ctx.fillText(bit ? "1" : "0", x + (c - g) / 2, y + (c - g) / 2 + 0.5);
    }
  }

  function bitFill(r, j, bit) {
    if (r.hue) {
      const o = r.src[j];
      if (o < 0) return th.faint;
      const h = Math.round(o * 11.25);
      return bit ? `hsl(${h} 72% ${th.hueL})` : `hsla(${h}, 60%, ${th.hueL}, 0.22)`;
    }
    if (!bit) return th.faint;
    const k = Array.isArray(r.colors) ? r.colors[j] : r.colors;
    return k ? th[k] || k : th.ink;
  }

  function drawRow(r, A = 1, bitA) {
    const n = r.n || 32;
    const a0 = A * (r.alpha == null ? 1 : r.alpha);
    if (a0 <= 0.002) return;
    const digits = r.c >= 11.5 && !r.empty;
    if (digits) {
      ctx.font = `600 ${Math.round(r.c * 0.62)}px ${MONO}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
    }
    for (let j = 0; j < n; j++) {
      const a = a0 * (bitA ? bitA(j) : 1);
      if (a <= 0.002) continue;
      const bit = bitOf(r.v, j, n);
      drawCell(r.x + j * r.c, r.y, r.c, bit, bitFill(r, j, bit), a, digits);
    }
    decor(r, a0);
  }

  function decor(r, a, hexAlpha = a) {
    const n = r.n || 32;
    const mid = r.y + r.c / 2;
    ctx.textBaseline = "middle";
    if (r.label) {
      ctx.globalAlpha = a;
      ctx.font = `${fontPx(r.c)}px ${SANS}`;
      ctx.textAlign = "right";
      ctx.fillStyle = r.labelColor ? th[r.labelColor] : th.muted;
      ctx.fillText(r.label, r.x - 6, mid);
    }
    if (r.hex && n === 32 && hexAlpha > 0.002) {
      ctx.globalAlpha = hexAlpha;
      ctx.font = `${fontPx(r.c)}px ${MONO}`;
      ctx.textAlign = "left";
      ctx.fillStyle = th.ink;
      ctx.fillText(hex(r.v), r.x + n * r.c + 8, mid);
    }
  }

  function lifted(r, a) {
    const n = r.n || 32;
    ctx.save();
    ctx.globalAlpha = a;
    ctx.shadowColor = th.shadow;
    ctx.shadowBlur = 12;
    ctx.shadowOffsetY = 3;
    ctx.fillStyle = th.panel;
    ctx.fillRect(r.x - 3, r.y - 3, n * r.c + 5, r.c + 5);
    ctx.restore();
  }

  function lerpRow(a, b, q, arc = true, keepStyle = false) {
    const r = Object.assign({}, keepStyle || q < 0.35 ? a : b);
    const dist = Math.hypot(b.x - a.x, b.y - a.y);
    r.x = lerp(a.x, b.x, q);
    r.y = lerp(a.y, b.y, q) - (arc ? Math.sin(Math.PI * q) * Math.min(36, dist * 0.18) : 0);
    r.c = lerp(a.c, b.c, q);
    r.alpha = lerp(a.alpha == null ? 1 : a.alpha, b.alpha == null ? 1 : b.alpha, q);
    r.label = q < 0.5 ? a.label : b.label;
    r.hex = b.hex && (a.hex || q > 0.6);
    return r;
  }

  // --- animations ----------------------------------------------------------
  const local = (an, p) => {
    const [d0, d1] = an.range || [0, 1];
    return clamp((p - d0) / (d1 - d0));
  };

  function drawMove(an, p) {
    const q = ease(local(an, p));
    const r = lerpRow(an.a, an.b, q, !an.flat);
    if (!an.flat && q > 0 && q < 1) lifted(r, Math.sin(Math.PI * q) * (r.alpha == null ? 1 : r.alpha));
    drawRow(r);
  }

  function drawShift(an, p) {
    const q = ease(local(an, p));
    const [op, n] = an.op;
    const r = an.a;
    const off = n * q;
    ctx.save();
    ctx.beginPath();
    ctx.rect(r.x - 0.5, r.y - 2, 32 * r.c, r.c + 4);
    ctx.clip();
    const digits = r.c >= 11.5;
    if (digits) {
      ctx.font = `600 ${Math.round(r.c * 0.62)}px ${MONO}`;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
    }
    for (let j = 0; j < 32; j++) {
      const bit = bitOf(r.v, j);
      const fill = bitFill(r, j, bit);
      const x = j + off;
      drawCell(r.x + x * r.c, r.y, r.c, bit, fill, 1, digits);
      if (op === "rotr") drawCell(r.x + (x - 32) * r.c, r.y, r.c, bit, fill, 1, digits);
    }
    if (op === "shr") for (let k = 0; k < n; k++) drawCell(r.x + (k - n + off) * r.c, r.y, r.c, 0, th.faint, 1, digits);
    ctx.restore();
    // hex follows the bits: old value fades into the shifted one
    decor(Object.assign({}, r, { hex: false }), 1);
    decor(Object.assign({}, r, { label: null }), 1, clamp(1 - 2 * q));
    decor(Object.assign({}, an.b, { label: null }), 1, clamp(2 * q - 1));
  }

  // Rows converge on one slot. Bits that survive (keep) land on the result;
  // the rest fade. Then the result takes over.
  function drawMerge(an, p) {
    const q = ease(clamp(p / 0.6));
    const tail = clamp((p - 0.6) / 0.4);
    const drop = clamp((p - 0.15) / 0.4);
    an.srcs.forEach((s, i) => {
      const r = lerpRow(s, an.b, q, false, true);
      r.label = i && an.glyph ? `${an.glyph} ${s.label}` : s.label;
      const moving = Math.hypot(an.b.x - s.x, an.b.y - s.y) > 1;
      const a = 1 - tail;
      if (moving && q < 1) lifted(r, a * Math.sin(Math.PI * q));
      const keep = an.keep ? (j) => (an.keep(i, j) ? 1 : 1 - drop) : null;
      const r2 = Object.assign({}, r, { label: null, hex: false });
      drawRow(r2, a, keep);
      decor(r, (1 - q) * a);
    });
    drawRow(an.b, tail);
  }

  function drawText(an, p) {
    const q = ease(local(an, p));
    ctx.globalAlpha = 1;
    ctx.font = `${lerp(an.a.size, an.b.size, q)}px ${MONO}`;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillStyle = q > 0.5 ? th.accent : th.ink;
    ctx.fillText(an.s, lerp(an.a.x, an.b.x, q), lerp(an.a.y, an.b.y, q) - Math.sin(Math.PI * q) * 20);
  }

  const DRAW = { move: drawMove, shift: drawShift, merge: drawMerge, text: drawText };

  // --- base scene -----------------------------------------------------------
  function header(text, x, y) {
    ctx.globalAlpha = 1;
    ctx.font = `600 ${L.lf}px ${SANS}`;
    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    ctx.fillStyle = th.muted;
    ctx.fillText(text, x, y);
  }

  function textLayout() {
    const n = Math.max(1, tl.chars.length);
    const cw = Math.min(10, L.text.w / n);
    return { cw, size: Math.min(15, cw * 1.6) };
  }

  function miniPos(byte, bitOff = 0) {
    const m = L.mini;
    const blk = byte >> 6;
    const w = (byte & 63) >> 2;
    return { x: m.x + blk * (32 * m.c + m.gap) + ((byte & 3) * 8 + bitOff) * m.c, y: m.y + w * m.c, c: m.c };
  }

  function drawBase(B) {
    const { tr, chars } = tl;
    ctx.globalAlpha = 1;

    // message text
    const { cw, size } = textLayout();
    ctx.font = `${size}px ${MONO}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "alphabetic";
    ctx.fillStyle = th.ink;
    chars.forEach((ch, k) => ctx.fillText(ch, L.text.x + k * cw + cw / 2, L.text.y));
    if (!chars.length) {
      ctx.textAlign = "left";
      ctx.fillStyle = th.muted;
      ctx.fillText("(empty message)", L.text.x, L.text.y);
    }

    // padded message, one mini grid per block
    header("Padded message", L.mini.x, L.mini.y - 8);
    const m = L.mini;
    tr.blocks.forEach((blk, b) => {
      for (let w = 0; w < 16; w++) {
        const shown = (j) => {
          const reg = regionOf(blk.regions, w, j);
          return B.msg === "padded" || (B.msg === "bytes" && reg === "msg");
        };
        const r = { v: blk.W[w], x: m.x + b * (32 * m.c + m.gap), y: m.y + w * m.c, c: m.c, colors: blk.colors[w] };
        drawRow(r, 1, (j) => (shown(j) ? 1 : 0));
        drawRow(Object.assign({}, r, { v: 0 }), 0.6, (j) => (shown(j) ? 0 : 1));
      }
      if (B.block === b) outline(m.x + b * (32 * m.c + m.gap), m.y, 32 * m.c, 16 * m.c);
    });

    // chaining value
    header(B.Hname === "IV" ? "Initial value (IV)" : "Chaining value H", L.Hr.x - 20, L.Hr.y - 8);
    for (let i = 0; i < 8; i++) if (!B.Hhide) drawRow(hRow(B.H[i], i, B.Hname));

    // registers
    header("Registers", L.regs.x - 20, L.regs.y - 8);
    for (let i = 0; i < 8; i++) {
      if (B.regs && !B.regsHide) drawRow(regRow(B.regs[i], i));
      else drawRow(Object.assign(regRow(0, i), { hex: false, empty: true }), 0.45);
    }

    // workspace panel
    const ws = L.ws;
    header("Workspace", ws.x - 20, ws.y - 8);
    ctx.globalAlpha = 1;
    ctx.strokeStyle = th.line;
    ctx.setLineDash([4, 4]);
    ctx.strokeRect(ws.x - 4, ws.y - 4, 32 * ws.c + 8, 9 * ws.p + 4);
    ctx.setLineDash([]);

    // schedule and constants
    const blk = tr.blocks[B.sb];
    header(`Message schedule W (block ${B.sb + 1})`, L.sched.x - 30, L.sched.y - 8);
    for (let i = 0; i < 64; i++) {
      const r = row(blk.W[i], "sched", i, { label: "W" + i, hex: true, colors: i < 16 ? blk.colors[i] : null });
      if (i < B.n && !(B.schedHide && B.schedHide.includes(i))) drawRow(r);
      else drawRow(Object.assign(r, { hex: false, v: 0, empty: true }), 0.35);
    }
    header("K", L.K.x, L.K.y - 8);
    for (let i = 0; i < 64; i++) drawRow(row(K[i], "K", i, { colors: "muted" }), 0.8);

    for (const [area, i] of B.hl || []) {
      const p = at(area, i);
      outline(p.x, p.y, 32 * p.c, p.c);
    }

    // digest
    const d = L.digest;
    header("Digest", d.x, d.y - d.size);
    if (B.digest) {
      ctx.font = `${d.size}px ${MONO}`;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillStyle = th.accent;
      ctx.globalAlpha = 1;
      for (let i = 0; i < 8; i++) ctx.fillText(tr.digest.slice(8 * i, 8 * i + 8), digestX(i), d.y);
    }
  }

  const digestX = (i) => L.digest.x + i * 8 * L.digest.size * 0.62;

  function outline(x, y, w, h) {
    ctx.globalAlpha = 1;
    ctx.strokeStyle = th.accent;
    ctx.lineWidth = 2;
    ctx.strokeRect(x - 2.5, y - 2.5, w + 4, h + 4);
    ctx.lineWidth = 1;
  }

  function regionOf(regions, word, j) {
    const r = regions[word * 4 + (j >> 3)];
    return r === "one" ? (j % 8 === 0 ? "one" : "zero") : r;
  }

  // --- timeline -------------------------------------------------------------
  function build(bytes, text) {
    const tr = trace(bytes);
    tr.blocks.forEach((blk) => {
      blk.colors = [];
      for (let w = 0; w < 16; w++) blk.colors.push(ID.map((j) => regionOf(blk.regions, w, j)));
    });

    // which character each byte came from
    const chars = Array.from(text);
    const byteChar = [];
    chars.forEach((c, k) => {
      for (let i = 0; i < new TextEncoder().encode(c).length; i++) byteChar.push(k);
    });

    tl = { tr, chars, segs: [], chapters: [], total: 0 };
    const segs = tl.segs;
    const held = new Map();
    let base = { msg: "text", sb: 0, n: 0, H: tr.blocks[0].Hin, Hname: "IV", regs: null, digest: false };
    let where = "";

    function chapter(name) {
      tl.chapters.push({ name, t0: tl.total });
    }
    function seg(dur, caption, anims, o = {}) {
      const consumed = new Set();
      anims.forEach((a) => (a.consume || []).forEach((id) => consumed.add(id)));
      const statics = [...held].filter(([id]) => !consumed.has(id)).map(([, r]) => r);
      segs.push({ t0: tl.total, dur, where, caption, anims, statics, base: Object.assign({}, base, o.base), item: !!o.item });
      tl.total += dur;
      consumed.forEach((id) => held.delete(id));
      anims.forEach((a) => a.produce && held.set(a.produce, a.out || a.b));
      if (o.after) base = Object.assign({}, base, o.after);
    }
    const bare = (r) => Object.assign({}, r, { label: null });
    const mv = (a, b, extra) => Object.assign({ k: "move", a, b }, extra);
    const hueCopy = (r, i, label) => wsRow(r.v, i, label, { hue: true, src: ID });

    // Shift group: three copies of x at slots s..s+2, shifted, then XORed into slot out.
    function shiftGroup(fname, x, s) {
      const ops = FUNCS[fname].ops;
      const copies = ops.map(([op, n], k) => hueCopy({ v: x }, s + k, `${op === "rotr" ? "ROTR" : "SHR"} ${n}`));
      const shifted = ops.map((op, k) => {
        const [kind, n] = op;
        const src = ID.map((j) => (kind === "rotr" ? (j - n + 32) % 32 : j < n ? -1 : j - n));
        return Object.assign({}, copies[k], { v: shift(x, op), src });
      });
      return { copies, shifted };
    }

    // ---- input and padding
    where = "Input";
    chapter("Input");
    const { cw } = (() => {
      const n = Math.max(1, chars.length);
      return { cw: Math.min(10, L.text.w / n) };
    })();
    const msgLen = bytes.length;
    seg(
      Math.max(1.6, Math.min(3, 1 + msgLen / 40)),
      "Your message as UTF-8 bytes: each character becomes 8 bits, laid out in 32-bit words.",
      Array.from(bytes, (v, k) => {
        const s0 = msgLen > 1 ? (k / (msgLen - 1)) * 0.5 : 0;
        return mv(
          { v, n: 8, x: L.text.x + byteChar[k] * cw, y: L.text.y + 6, c: cw / 8, alpha: 0.3, colors: "msg" },
          Object.assign({ v, n: 8, colors: "msg" }, miniPos(k)),
          { range: [s0, s0 + 0.5] }
        );
      }),
      { after: { msg: "bytes" } }
    );

    const total = tr.blocks.length * 64;
    const endX = L.text.x + Math.min(chars.length * cw, L.text.w - 20) + 6;
    const padAnims = [];
    padAnims.push(mv({ v: 1, n: 1, x: endX, y: L.text.y - 8, c: 8, alpha: 0.4, colors: "one" }, Object.assign({ v: 1, n: 1, colors: "one" }, miniPos(msgLen)), { range: [0, 0.45] }));
    for (let k = msgLen; k < total - 8; k++) {
      const off = k === msgLen ? 1 : 0;
      const to = Object.assign({ v: 0, n: 8 - off, colors: "zero" }, miniPos(k, off));
      const s0 = 0.2 + ((k - msgLen) / Math.max(1, total - 8 - msgLen)) * 0.4;
      padAnims.push(mv(Object.assign({}, to, { x: to.x - 4 * to.c, alpha: 0 }), to, { range: [s0, s0 + 0.25], flat: true }));
    }
    const last = tr.blocks.length - 1;
    for (const w of [14, 15]) {
      const v = tr.blocks[last].W[w];
      const to = Object.assign({ v, colors: "len" }, miniPos(last * 64 + w * 4));
      padAnims.push(mv({ v, x: endX, y: L.text.y - 4, c: 2, alpha: 0.3, colors: "len" }, to, { range: [0.5, 1] }));
    }
    seg(
      2,
      `Pad: append a 1 bit, then zeros, then the length (${msgLen * 8} bits) as a 64-bit number, filling ${tr.blocks.length} block${tr.blocks.length > 1 ? "s" : ""} of 512 bits.`,
      padAnims,
      { after: { msg: "padded" } }
    );

    // ---- blocks
    tr.blocks.forEach((blk, b) => {
      const W = blk.W;
      const B = `Block ${b + 1}`;
      where = B;
      chapter(tr.blocks.length > 1 ? `B${b + 1} schedule` : "Schedule");
      const load = [];
      if (b > 0) for (let i = 0; i < 64; i++) load.push(mv(row(tr.blocks[b - 1].W[i], "sched", i, { label: "W" + i, hex: true }), row(tr.blocks[b - 1].W[i], "sched", i, { alpha: 0, label: "W" + i }), { flat: true, range: [0, 0.3] }));
      for (let w = 0; w < 16; w++) {
        load.push(mv(Object.assign({ v: W[w], colors: blk.colors[w] }, miniPos(b * 64 + w * 4)), row(W[w], "sched", w, { label: "W" + w, hex: true, colors: blk.colors[w] }), { range: [0.2 + w * 0.03, 0.55 + w * 0.03] }));
      }
      seg(1.6, `${B}'s 16 words become the first 16 schedule words, W0 to W15.`, load, { base: { sb: b, n: 0, block: b }, after: { sb: b, n: 16, block: b }, item: true });

      for (let t = 16; t < 64; t++) {
        where = `${B} · W${t}`;
        const s1 = shiftGroup("sigma1", W[t - 2], 0);
        const s0 = shiftGroup("sigma0", W[t - 15], 4);
        const v1 = apply("sigma1", W[t - 2]);
        const v0 = apply("sigma0", W[t - 15]);
        const src = (i) => row(W[i], "sched", i, { label: "W" + i, hex: true });
        seg(0.9, `W${t} = σ1(W${t - 2}) + W${t - 7} + σ0(W${t - 15}) + W${t - 16}. Lift copies of W${t - 2} and W${t - 15}.`,
          [mv(src(t - 2), wsRow(W[t - 2], 1, "W" + (t - 2)), { produce: "x1" }), mv(src(t - 15), wsRow(W[t - 15], 5, "W" + (t - 15)), { produce: "x0" })],
          { base: { hl: [["sched", t - 2], ["sched", t - 15]] }, item: true });
        seg(0.5, `σ1 works on three copies of W${t - 2}, σ0 on three copies of W${t - 15}.`, [
          ...s1.copies.map((c, k) => mv(wsRow(W[t - 2], 1, "W" + (t - 2)), c, { consume: k ? [] : ["x1"], flat: true })),
          ...s0.copies.map((c, k) => mv(wsRow(W[t - 15], 5, "W" + (t - 15)), c, { consume: k ? [] : ["x0"], flat: true })),
        ]);
        seg(1.2, "Rotate and shift. In a rotation (ROTR) bits pushed off the right come back on the left; in a shift (SHR) they fall off and zeros come in.", [
          ...s1.copies.map((c, k) => ({ k: "shift", a: c, b: s1.shifted[k], op: FUNCS.sigma1.ops[k] })),
          ...s0.copies.map((c, k) => ({ k: "shift", a: c, b: s0.shifted[k], op: FUNCS.sigma0.ops[k] })),
        ]);
        seg(0.9, `XOR each group of three into one word: σ1(W${t - 2}) and σ0(W${t - 15}).`, [
          { k: "merge", srcs: s1.shifted, b: wsRow(v1, 0, `σ1(W${t - 2})`), glyph: "⊕", produce: "s1" },
          { k: "merge", srcs: s0.shifted, b: wsRow(v0, 2, `σ0(W${t - 15})`), glyph: "⊕", produce: "s0" },
        ]);
        seg(0.8, `Lift W${t - 7} and W${t - 16}.`,
          [mv(src(t - 7), wsRow(W[t - 7], 1, "W" + (t - 7)), { produce: "w7" }), mv(src(t - 16), wsRow(W[t - 16], 3, "W" + (t - 16)), { produce: "w16" })],
          { base: { hl: [["sched", t - 7], ["sched", t - 16]] } });
        seg(0.9, "Add the four words. Carries past the top bit are dropped (mod 2³²).", [
          { k: "merge", srcs: [wsRow(v1, 0, `σ1(W${t - 2})`), wsRow(W[t - 7], 1, "W" + (t - 7)), wsRow(v0, 2, `σ0(W${t - 15})`), wsRow(W[t - 16], 3, "W" + (t - 16))], b: wsRow(W[t], 5, "W" + t), glyph: "+", consume: ["s1", "s0", "w7", "w16"], produce: "wt" },
        ]);
        seg(0.8, `Store the sum as W${t}.`, [mv(wsRow(W[t], 5, "W" + t), row(W[t], "sched", t, { label: "W" + t, hex: true }), { consume: ["wt"] })], { after: { n: t + 1 } });
      }

      // ---- rounds
      chapter(tr.blocks.length > 1 ? `B${b + 1} rounds` : "Rounds");
      where = `${B} · start`;
      const Hname = b ? "H" : "IV";
      seg(1.2, `Copy the ${b ? "chaining value H" : "initial value IV"} into the registers a to h.`,
        blk.Hin.map((v, i) => mv(hRow(v, i, Hname), regRow(v, i), { range: [i * 0.05, 0.65 + i * 0.05] })),
        { after: { regs: blk.Hin }, item: true });

      for (let t = 0; t < 64; t++) {
        where = `${B} · round ${t}`;
        const s = blk.states[t];
        const [a, bb, c, d, e, f, g, h] = s;
        const S1 = apply("Sigma1", e), CH = ch(e, f, g), S0 = apply("Sigma0", a), MAJ = maj(a, bb, c);
        const T1 = add(h, S1, CH, K[t], W[t]), T2 = add(S0, MAJ);
        const nx = blk.states[t + 1];
        const reg = (i) => regRow(s[i], i);
        const g1 = shiftGroup("Sigma1", e, 0);
        const g0 = shiftGroup("Sigma0", a, 0);

        seg(0.8, `Round ${t}. Lift e for Σ1, and e, f, g for Ch.`, [
          mv(reg(4), wsRow(e, 1, "e"), { produce: "e" }),
          mv(reg(4), wsRow(e, 4, "e"), { produce: "ce" }),
          mv(reg(5), wsRow(f, 5, "f", { colors: "f" }), { produce: "cf" }),
          mv(reg(6), wsRow(g, 6, "g", { colors: "g" }), { produce: "cg" }),
        ], { base: { hl: [["regs", 4], ["regs", 5], ["regs", 6]] }, item: true });
        seg(0.45, "Σ1(e) works on three copies of e.", g1.copies.map((cp, k) => mv(wsRow(e, 1, "e"), cp, { consume: k ? [] : ["e"], flat: true })));
        seg(1.1, "Rotate right by 6, 11 and 25. Bits pushed off the right come back on the left.",
          g1.copies.map((cp, k) => ({ k: "shift", a: cp, b: g1.shifted[k], op: FUNCS.Sigma1.ops[k] })));
        seg(1, "XOR the rotations into Σ1(e). Ch: where e has a 1, take f's bit; where it has a 0, take g's.", [
          { k: "merge", srcs: g1.shifted, b: wsRow(S1, 0, "Σ1(e)"), glyph: "⊕", produce: "S1" },
          { k: "merge", srcs: [wsRow(e, 4, "e"), wsRow(f, 5, "f", { colors: "f" }), wsRow(g, 6, "g", { colors: "g" })], b: wsRow(CH, 1, "Ch(e,f,g)"),
            keep: (i, j) => (i === 0 ? false : i === 1 ? bitOf(e, j) === 1 : bitOf(e, j) === 0), consume: ["ce", "cf", "cg"], produce: "CH" },
        ]);
        seg(0.8, `Lift h, the round constant K${t} and the schedule word W${t}.`, [
          mv(reg(7), wsRow(h, 2, "h"), { produce: "h" }),
          mv(row(K[t], "K", t, { colors: "muted" }), wsRow(K[t], 3, "K" + t), { produce: "k" }),
          mv(row(W[t], "sched", t, { label: "W" + t }), wsRow(W[t], 4, "W" + t), { produce: "w" }),
        ], { base: { hl: [["regs", 7], ["K", t], ["sched", t]] } });
        seg(0.9, `T1 = h + Σ1(e) + Ch + K${t} + W${t}, mod 2³².`, [
          { k: "merge", srcs: [wsRow(S1, 0, "Σ1(e)"), wsRow(CH, 1, "Ch(e,f,g)"), wsRow(h, 2, "h"), wsRow(K[t], 3, "K" + t), wsRow(W[t], 4, "W" + t)],
            b: wsRow(T1, 8, "T1", { labelColor: "ink" }), glyph: "+", consume: ["S1", "CH", "h", "k", "w"], produce: "T1" },
        ]);
        seg(0.8, "Lift a for Σ0, and a, b, c for Maj.", [
          mv(reg(0), wsRow(a, 1, "a"), { produce: "a" }),
          mv(reg(0), wsRow(a, 4, "a"), { produce: "ma" }),
          mv(reg(1), wsRow(bb, 5, "b"), { produce: "mb" }),
          mv(reg(2), wsRow(c, 6, "c"), { produce: "mc" }),
        ], { base: { hl: [["regs", 0], ["regs", 1], ["regs", 2]] } });
        seg(0.45, "Σ0(a) works on three copies of a.", g0.copies.map((cp, k) => mv(wsRow(a, 1, "a"), cp, { consume: k ? [] : ["a"], flat: true })));
        seg(1.1, "Rotate right by 2, 13 and 22.", g0.copies.map((cp, k) => ({ k: "shift", a: cp, b: g0.shifted[k], op: FUNCS.Sigma0.ops[k] })));
        seg(1, "XOR the rotations into Σ0(a). Maj: each bit takes the majority of a, b and c.", [
          { k: "merge", srcs: g0.shifted, b: wsRow(S0, 0, "Σ0(a)"), glyph: "⊕", produce: "S0" },
          { k: "merge", srcs: [wsRow(a, 4, "a"), wsRow(bb, 5, "b"), wsRow(c, 6, "c")], b: wsRow(MAJ, 1, "Maj(a,b,c)"),
            keep: (i, j) => bitOf(s[i], j) === bitOf(MAJ, j), consume: ["ma", "mb", "mc"], produce: "MAJ" },
        ]);
        seg(0.8, "T2 = Σ0(a) + Maj, mod 2³².", [
          { k: "merge", srcs: [wsRow(S0, 0, "Σ0(a)"), wsRow(MAJ, 1, "Maj(a,b,c)")], b: wsRow(T2, 7, "T2", { labelColor: "ink" }), glyph: "+", consume: ["S0", "MAJ"], produce: "T2" },
        ]);
        const t1 = wsRow(T1, 8, "T1"), t2 = wsRow(T2, 7, "T2");
        seg(1.4, "Every register moves down one place and h drops out. The new e is d + T1, the new a is T1 + T2.", [
          mv(bare(reg(7)), Object.assign(bare(reg(7)), { y: reg(7).y + 10, alpha: 0 }), { flat: true }),
          ...[0, 1, 2, 4, 5, 6].map((i) => mv(bare(reg(i)), bare(regRow(s[i], i + 1)), { flat: true })),
          { k: "merge", srcs: [reg(3), t1], b: regRow(nx[4], 4), glyph: "+" },
          { k: "merge", srcs: [t1, t2], b: regRow(nx[0], 0), glyph: "+", consume: ["T1", "T2"] },
        ], { base: { regsHide: true }, after: { regs: nx } });
      }

      chapter(tr.blocks.length > 1 ? `B${b + 1} add` : "Add");
      where = `${B} · output`;
      seg(1.6, `Add each register to the chaining value (mod 2³²). The sums are the ${b === last ? "final hash" : "chaining value for the next block"}.`,
        blk.Hout.map((v, i) => ({ k: "merge", srcs: [hRow(blk.Hin[i], i, Hname), regRow(blk.states[64][i], i)], b: hRow(v, i, "H"), glyph: "+" })),
        { base: { regsHide: true, Hhide: true }, after: { H: blk.Hout, Hname: "H", regs: null }, item: true });
    });

    chapter("Digest");
    where = "Digest";
    const Hf = tr.blocks[last].Hout;
    seg(1.6, "The final chaining value, written out as 64 hex digits, is the SHA-256 digest.",
      Hf.map((v, i) => {
        const r = hRow(v, i, "H");
        return { k: "text", s: hex(v), a: { x: r.x + 32 * r.c + 8, y: r.y + r.c / 2, size: fontPx(r.c) }, b: { x: digestX(i), y: L.digest.y, size: L.digest.size }, range: [i * 0.06, 0.58 + i * 0.06] };
      }),
      { after: { digest: true }, item: true });
    seg(0.6, "Done. Change the message and every bit of the digest has about an even chance of flipping.", []);
  }

  // --- rendering -------------------------------------------------------------
  let lastSeg = -1;
  function segAt(t) {
    const s = tl.segs;
    let lo = 0, hi = s.length - 1;
    while (lo < hi) {
      const mid = (lo + hi + 1) >> 1;
      if (s[mid].t0 <= t) lo = mid;
      else hi = mid - 1;
    }
    return lo;
  }

  function render() {
    const i = segAt(T);
    const sg = tl.segs[i];
    const p = clamp((T - sg.t0) / sg.dur);
    const scale = canvas.width / L.W;
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    ctx.globalAlpha = 1;
    ctx.fillStyle = th.panel;
    ctx.fillRect(0, 0, L.W, L.H);
    drawBase(sg.base);
    sg.statics.forEach((r) => drawRow(r));
    sg.anims.forEach((an) => DRAW[an.k](an, p));
    ctx.globalAlpha = 1;

    if (i !== lastSeg) {
      lastSeg = i;
      $("where").textContent = sg.where;
      $("caption").textContent = sg.caption;
      const ci = chapterAt(T);
      [...$("chapters").children].forEach((el, k) => el.classList.toggle("on", k === ci));
    }
    $("time").value = T;
    const sec = (x) => { const s = Math.round((x * UNIT) / speed()); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; };
    $("clock").textContent = `${sec(T)} / ${sec(tl.total)}`;
  }

  function chapterAt(t) {
    let k = 0;
    tl.chapters.forEach((c, i) => { if (c.t0 <= t) k = i; });
    return k;
  }

  function sizeCanvas() {
    const w = $("stageWrap").clientWidth;
    const next = w < 700 ? LAYOUTS.narrow : LAYOUTS.wide;
    const changed = next !== L;
    L = next;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round((w * L.H / L.W) * dpr);
    canvas.style.height = `${(w * L.H) / L.W}px`;
    return changed;
  }

  function renderChapters() {
    const box = $("chapters");
    box.textContent = "";
    tl.chapters.forEach((c, i) => {
      const end = i + 1 < tl.chapters.length ? tl.chapters[i + 1].t0 : tl.total;
      const b = document.createElement("button");
      b.textContent = c.name;
      b.title = c.name;
      b.className = i % 2 ? "alt" : "";
      b.style.flex = `${Math.max(end - c.t0, tl.total * 0.03)} 1 0`;
      b.onclick = () => { pause(); T = c.t0; lastSeg = -1; render(); };
      box.appendChild(b);
    });
    lastSeg = -1;
  }

  // --- playback ----------------------------------------------------------------
  let playing = false, stopAt = null, lastNow = 0;
  const speed = () => +$("speed").value;

  function frame(now) {
    if (!playing) return;
    const dt = Math.min(0.1, (now - lastNow) / 1000);
    lastNow = now;
    T += (dt * speed()) / UNIT;
    if (stopAt != null && T >= stopAt) { T = stopAt; pause(); }
    if (T >= tl.total) { T = tl.total; pause(); }
    render();
    if (playing) requestAnimationFrame(frame);
  }
  function play(until = null) {
    if (T >= tl.total) T = 0;
    stopAt = until;
    if (playing) return;
    playing = true;
    $("play").textContent = "Pause";
    lastNow = performance.now();
    requestAnimationFrame(frame);
  }
  function pause() {
    playing = false;
    stopAt = null;
    $("play").textContent = "Play";
  }

  function nextBoundary(pred) {
    const i = segAt(T);
    for (let k = i + 1; k < tl.segs.length; k++) if (pred(tl.segs[k])) return tl.segs[k].t0;
    return tl.total;
  }
  function prevBoundary(pred) {
    const i = segAt(T);
    const s = tl.segs;
    // inside a segment, the first press goes back to its start
    let k = T - s[i].t0 > 0.05 && pred(s[i]) ? i : i - 1;
    for (; k >= 0; k--) if (pred(s[k])) return s[k].t0;
    return 0;
  }

  $("play").onclick = () => (playing ? pause() : play());
  $("nextStep").onclick = () => play(nextBoundary(() => true));
  $("prevStep").onclick = () => { pause(); T = prevBoundary(() => true); render(); };
  $("nextItem").onclick = () => { pause(); T = nextBoundary((s) => s.item); render(); };
  $("prevItem").onclick = () => { pause(); T = prevBoundary((s) => s.item); render(); };
  $("time").addEventListener("input", (e) => { pause(); T = +e.target.value; render(); });
  $("speed").onchange = () => render();

  document.addEventListener("keydown", (e) => {
    if (e.target.matches("input[type=text], select")) return;
    if (e.key === " ") { e.preventDefault(); $("play").click(); }
    else if (e.key === "ArrowRight" && e.target.id !== "time") { e.preventDefault(); $("nextStep").click(); }
    else if (e.key === "ArrowLeft" && e.target.id !== "time") { e.preventDefault(); $("prevStep").click(); }
  });

  // --- input ---------------------------------------------------------------------
  function readMessage() {
    const enc = new TextEncoder();
    let text = $("msg").value;
    let note = "";
    if (enc.encode(text).length > MAX_BYTES) {
      const chars = Array.from(text);
      while (enc.encode(chars.join("")).length > MAX_BYTES) chars.pop();
      text = chars.join("");
      note = `(first ${MAX_BYTES} bytes)`;
    }
    $("note").textContent = note;
    return { text, bytes: enc.encode(text) };
  }

  function rebuild() {
    const { text, bytes } = readMessage();
    build(bytes, text);
    $("digest").textContent = tl.tr.digest;
    $("time").max = tl.total;
    T = Math.min(T, tl.total);
    renderChapters();
    render();
  }

  $("msg").addEventListener("input", () => { pause(); rebuild(); });
  window.addEventListener("resize", () => {
    if (sizeCanvas()) rebuild();
    else render();
  });
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { readTheme(); render(); });

  readTheme();
  sizeCanvas();
  rebuild();
})();
