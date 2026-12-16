"use strict";

// Zero-knowledge proof of 3-colorability (Goldreich–Micali–Wigderson).
// Each round: the prover relabels the colors with a random permutation, commits
// to every node's color as H(color | nonce), the verifier picks one edge, the
// prover opens its two endpoints, and the verifier checks the colors differ.

const NS = "http://www.w3.org/2000/svg";
const W = 600, H = 400, R = 17, L = 23, PAD = 26;
const NAMES = ["red", "gold", "blue"];
const MAX_NODES = 40;   // editor limit
const MAX_AUTO = 40;    // auto-color only for graphs this small
const $ = (id) => document.getElementById(id);

function svgEl(tag, attrs, parent) {
	const e = document.createElementNS(NS, tag);
	for (const k in attrs) e.setAttribute(k, attrs[k]);
	if (parent) parent.appendChild(e);
	return e;
}
function html(tag, cls, text) {
	const e = document.createElement(tag);
	if (cls) e.className = cls;
	if (text != null) e.textContent = text;
	return e;
}
const fillOf = (c) => `var(--c${c})`;
const chip = (c) => `<span class="chip" style="background:${fillOf(c)}"></span>`;

function randInt(n) {
	const a = new Uint32Array(1);
	const lim = Math.floor(0x100000000 / n) * n;
	do crypto.getRandomValues(a); while (a[0] >= lim);
	return a[0] % n;
}
function shuffled(arr) {
	const a = arr.slice();
	for (let i = a.length - 1; i > 0; i--) {
		const j = randInt(i + 1);
		[a[i], a[j]] = [a[j], a[i]];
	}
	return a;
}
function randHex(bytes) {
	const a = new Uint8Array(bytes);
	crypto.getRandomValues(a);
	return [...a].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function sha256hex(s) {
	if (crypto.subtle) {
		const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
		return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
	}
	// Insecure contexts have no crypto.subtle; FNV-1a keeps the demo working.
	let out = "";
	for (let seed = 0; seed < 8; seed++) {
		let h = (0x811c9dc5 ^ seed) >>> 0;
		for (const ch of seed + s) h = Math.imul(h ^ ch.charCodeAt(0), 0x01000193) >>> 0;
		out += h.toString(16).padStart(8, "0");
	}
	return out;
}

// ---------------------------------------------------------------------------
// 3-coloring solver: backtracking, most-constrained node first (DSATUR order).

function solve3(n, edges, budget = 300000) {
	const adj = Array.from({ length: n }, () => []);
	for (const [a, b] of edges) { adj[a].push(b); adj[b].push(a); }
	const col = new Array(n).fill(-1);
	let steps = 0;
	const pick = () => {
		let best = -1, bs = -1, bd = -1;
		for (let v = 0; v < n; v++) {
			if (col[v] >= 0) continue;
			const sat = new Set(adj[v].map((u) => col[u]).filter((c) => c >= 0)).size;
			if (sat > bs || (sat === bs && adj[v].length > bd)) { best = v; bs = sat; bd = adj[v].length; }
		}
		return best;
	};
	const rec = (left) => {
		if (left === 0) return true;
		if (++steps > budget) throw "budget";
		const v = pick();
		for (const c of shuffled([0, 1, 2])) {
			if (adj[v].every((u) => col[u] !== c)) {
				col[v] = c;
				if (rec(left - 1)) return true;
				col[v] = -1;
			}
		}
		return false;
	};
	try { return rec(n) ? col : null; } catch (e) { if (e === "budget") return "timeout"; throw e; }
}

// ---------------------------------------------------------------------------
// Editor

const G = { nodes: [], edges: [], next: 1 }; // nodes {id,x,y,c}, edges {a,b} by id
let mode = "draw";
let drag = null;
const board = $("board");

const byId = (id) => G.nodes.find((n) => n.id === id);
const hasEdge = (a, b) => G.edges.some((e) => (e.a === a && e.b === b) || (e.a === b && e.b === a));
const isBad = (e) => { const A = byId(e.a), B = byId(e.b); return A.c >= 0 && A.c === B.c; };
const clampX = (x) => Math.max(PAD, Math.min(W - PAD, x));
const clampY = (y) => Math.max(PAD, Math.min(H - PAD, y));

function svgPoint(svg, e) {
	const m = svg.getScreenCTM().inverse();
	return { x: m.a * e.clientX + m.c * e.clientY + m.e, y: m.b * e.clientX + m.d * e.clientY + m.f };
}
function nodeAt(p, except) {
	let best = null, bd = (R + 8) ** 2;
	for (const n of G.nodes) {
		const d = (n.x - p.x) ** 2 + (n.y - p.y) ** 2;
		if (n.id !== except && d < bd) { best = n; bd = d; }
	}
	return best;
}

function renderEditor() {
	board.innerHTML = "";
	board.setAttribute("class", "mode-" + mode);
	const eL = svgEl("g", {}, board);
	G.edges.forEach((e, j) => {
		const A = byId(e.a), B = byId(e.b);
		const g = svgEl("g", { "data-edge": j }, eL);
		const pos = { x1: A.x, y1: A.y, x2: B.x, y2: B.y };
		svgEl("line", { ...pos, class: "edge-hit" }, g);
		svgEl("line", { ...pos, class: "edge" + (isBad(e) ? " bad" : "") }, g);
	});
	if (drag && drag.kind === "edge" && drag.moved) {
		const A = byId(drag.from);
		svgEl("line", { x1: A.x, y1: A.y, x2: drag.x, y2: drag.y, class: "rubber" }, board);
	}
	const nL = svgEl("g", {}, board);
	G.nodes.forEach((n, i) => {
		const g = svgEl("g", { "data-node": n.id, class: "node", transform: `translate(${n.x} ${n.y})` }, nL);
		if (drag && drag.kind === "edge" && drag.from === n.id) g.classList.add("src");
		const d = svgEl("circle", { r: R, class: "dot" + (n.c < 0 ? " blank" : "") }, g);
		if (n.c >= 0) d.style.fill = fillOf(n.c);
		svgEl("text", { class: "num" }, g).textContent = i + 1;
	});
	$("emptyMsg").hidden = G.nodes.length > 0;
	updateStatus();
}

function updateStatus() {
	const n = G.nodes.length, m = G.edges.length;
	const blank = G.nodes.filter((x) => x.c < 0).length;
	const bad = G.edges.filter(isBad).length;
	const parts = [`<b>${n}</b> node${n === 1 ? "" : "s"}`, `<b>${m}</b> edge${m === 1 ? "" : "s"}`];
	if (n) {
		if (blank) parts.push(`${blank} uncolored`);
		if (bad) parts.push(`<span class="warn">${bad} edge${bad === 1 ? "" : "s"} with matching colors</span>`);
		if (!blank && !bad && m) parts.push(`<span class="ok">valid 3-coloring</span>`);
	}
	$("status").innerHTML = parts.join(" · ");
	const btn = $("lockBtn");
	btn.disabled = !(n >= 2 && m >= 1 && blank === 0);
	btn.classList.toggle("cheat", !btn.disabled && bad > 0);
	btn.textContent = !btn.disabled && bad > 0 ? "Lock in (the prover will cheat) →" : "Lock in coloring →";
	btn.title = btn.disabled ? "Color every node and add at least one edge first" : "";
	const auto = $("autoBtn");
	auto.disabled = n === 0 || n > MAX_AUTO;
	auto.title = n > MAX_AUTO ? `Auto-color works for graphs up to ${MAX_AUTO} nodes` : "Find a valid 3-coloring by search";
}

function setHint(text, warn) {
	const h = $("hint");
	h.textContent = text;
	h.style.color = warn ? "var(--bad)" : "";
}
const HINTS = {
	draw: "Click empty space to add a node. Drag from one node to another to join them. Click a node to cycle its color.",
	move: "Drag nodes to rearrange the graph.",
	erase: "Click a node or an edge to delete it.",
};

function removeNode(id) {
	G.nodes = G.nodes.filter((n) => n.id !== id);
	G.edges = G.edges.filter((e) => e.a !== id && e.b !== id);
}

board.addEventListener("pointerdown", (e) => {
	if (e.button !== 0) return;
	const p = svgPoint(board, e);
	const nodeEl = e.target.closest("[data-node]");
	const edgeEl = e.target.closest("[data-edge]");
	if (mode === "erase") {
		if (nodeEl) removeNode(+nodeEl.dataset.node);
		else if (edgeEl) G.edges.splice(+edgeEl.dataset.edge, 1);
		renderEditor();
		return;
	}
	if (nodeEl) {
		const id = +nodeEl.dataset.node;
		drag = { kind: mode === "move" ? "move" : "edge", from: id, x: p.x, y: p.y, sx: p.x, sy: p.y, moved: false };
		board.setPointerCapture(e.pointerId);
		renderEditor();
		return;
	}
	if (mode === "draw" && !edgeEl) {
		if (G.nodes.length >= MAX_NODES) return setHint(`That's the limit of ${MAX_NODES} nodes.`, true);
		const q = { x: clampX(p.x), y: clampY(p.y) };
		if (nodeAt(q) || G.nodes.some((n) => Math.hypot(n.x - q.x, n.y - q.y) < 2 * R + 6)) return;
		G.nodes.push({ id: G.next++, x: q.x, y: q.y, c: -1 });
		setHint(HINTS.draw);
		renderEditor();
	}
});

board.addEventListener("pointermove", (e) => {
	if (!drag) return;
	const p = svgPoint(board, e);
	if (Math.hypot(p.x - drag.sx, p.y - drag.sy) > 6) drag.moved = true;
	drag.x = p.x; drag.y = p.y;
	if (drag.kind === "move") {
		const n = byId(drag.from);
		n.x = clampX(p.x); n.y = clampY(p.y);
	}
	renderEditor();
});

function endDrag(e) {
	if (!drag) return;
	const d = drag;
	drag = null;
	if (d.kind === "edge") {
		if (!d.moved) {
			const n = byId(d.from);
			n.c = n.c >= 2 ? -1 : n.c + 1;
		} else if (e.type === "pointerup") {
			const t = nodeAt(svgPoint(board, e), d.from);
			if (t && !hasEdge(d.from, t.id)) G.edges.push({ a: d.from, b: t.id });
		}
	}
	renderEditor();
}
board.addEventListener("pointerup", endDrag);
board.addEventListener("pointercancel", endDrag);

document.querySelectorAll(".seg button").forEach((b) => b.addEventListener("click", () => {
	mode = b.dataset.mode;
	document.querySelectorAll(".seg button").forEach((x) => x.classList.toggle("on", x === b));
	setHint(HINTS[mode]);
	renderEditor();
}));

$("clearBtn").addEventListener("click", () => { G.nodes = []; G.edges = []; renderEditor(); });
$("uncolorBtn").addEventListener("click", () => { G.nodes.forEach((n) => (n.c = -1)); renderEditor(); });
$("autoBtn").addEventListener("click", () => {
	const idx = new Map(G.nodes.map((n, i) => [n.id, i]));
	const res = solve3(G.nodes.length, G.edges.map((e) => [idx.get(e.a), idx.get(e.b)]));
	if (res === "timeout") return setHint("The search gave up on this graph. Try coloring it by hand.", true);
	if (!res) return setHint("No 3-coloring exists for this graph. Any coloring you lock in will be a cheat.", true);
	G.nodes.forEach((n, i) => (n.c = res[i]));
	setHint("Found a valid 3-coloring.");
	renderEditor();
});

// Presets ------------------------------------------------------------------

function ring(k, r, cx = 300, cy = 200, rot = -Math.PI / 2) {
	return Array.from({ length: k }, (_, i) => ({ x: cx + r * Math.cos(rot + (2 * Math.PI * i) / k), y: cy + r * Math.sin(rot + (2 * Math.PI * i) / k) }));
}
function segCross(p1, p2, p3, p4) {
	const o = (a, b, c) => Math.sign((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x));
	return o(p1, p2, p3) * o(p1, p2, p4) < 0 && o(p3, p4, p1) * o(p3, p4, p2) < 0;
}
// A random graph with a planted 3-coloring, drawn without crossings.
function plantedGraph(n) {
	const pts = [];
	const minD = n > 12 ? 78 : 100;
	for (let tries = 0; pts.length < n && tries < 5000; tries++) {
		const p = { x: 50 + Math.random() * (W - 100), y: 45 + Math.random() * (H - 90) };
		if (pts.every((q) => Math.hypot(p.x - q.x, p.y - q.y) > minD)) pts.push(p);
	}
	const plant = pts.map((_, i) => i % 3);
	const order = shuffled(plant);
	const cand = [];
	for (let i = 0; i < pts.length; i++)
		for (let j = i + 1; j < pts.length; j++)
			if (order[i] !== order[j]) cand.push([i, j, Math.hypot(pts[i].x - pts[j].x, pts[i].y - pts[j].y)]);
	cand.sort((a, b) => a[2] - b[2]);
	const edges = [];
	const deg = new Array(pts.length).fill(0);
	for (const [i, j, d] of cand) {
		if (d > 260 || deg[i] >= 4 || deg[j] >= 4) continue;
		if (edges.some(([a, b]) => a !== i && a !== j && b !== i && b !== j && segCross(pts[i], pts[j], pts[a], pts[b]))) continue;
		edges.push([i, j]); deg[i]++; deg[j]++;
	}
	return { pts, edges };
}
const PRESETS = {
	house: () => ({ pts: [{ x: 300, y: 80 }, { x: 200, y: 170 }, { x: 400, y: 170 }, { x: 210, y: 320 }, { x: 390, y: 320 }],
		edges: [[0, 1], [0, 2], [1, 2], [1, 3], [2, 4], [3, 4]] }),
	prism: () => ({ pts: [...ring(3, 150, 300, 215), ...ring(3, 60, 300, 215)],
		edges: [[0, 1], [1, 2], [2, 0], [3, 4], [4, 5], [5, 3], [0, 3], [1, 4], [2, 5]] }),
	petersen: () => {
		const pts = [...ring(5, 165, 300, 210), ...ring(5, 75, 300, 210)];
		const edges = [];
		for (let i = 0; i < 5; i++) edges.push([i, (i + 1) % 5], [i, i + 5], [i + 5, ((i + 2) % 5) + 5]);
		return { pts, edges };
	},
	wheel: () => ({ pts: [{ x: 300, y: 205 }, ...ring(5, 155, 300, 210)],
		edges: [[1, 2], [2, 3], [3, 4], [4, 5], [5, 1], [0, 1], [0, 2], [0, 3], [0, 4], [0, 5]] }),
	random: () => plantedGraph(10),
	big: () => plantedGraph(18),
};
$("preset").addEventListener("change", (e) => {
	const make = PRESETS[e.target.value];
	e.target.value = "";
	if (!make) return;
	const { pts, edges } = make();
	G.next = 1;
	G.nodes = pts.map((p) => ({ id: G.next++, x: Math.round(p.x), y: Math.round(p.y), c: -1 }));
	G.edges = edges.map(([a, b]) => ({ a: G.nodes[a].id, b: G.nodes[b].id }));
	setHint("Color it by clicking nodes, or press Auto-color.");
	renderEditor();
});

// ---------------------------------------------------------------------------
// Animation helpers. Every await goes through these, so leaving the protocol
// (epoch++) unwinds whatever round is in flight.

const ABORT = Symbol("abort");
let epoch = 0;
let speed = 1;
const fx = $("fx");

async function guard(promise) {
	const e = epoch;
	const value = await promise;
	if (e !== epoch) throw ABORT;
	return value;
}
const sleep = (ms) => guard(new Promise((r) => setTimeout(r, ms / speed)));
function anim(el, frames, ms, opts = {}) {
	const a = el.animate(frames, { duration: ms / speed, easing: "ease", fill: "forwards", ...opts, delay: (opts.delay || 0) / speed });
	return guard(a.finished.catch(() => {}));
}
function screenPt(svg, x, y) {
	const m = svg.getScreenCTM();
	return { x: m.a * x + m.c * y + m.e, y: m.b * x + m.d * y + m.f };
}
const at = (p, extra = "") => `translate(${p.x}px, ${p.y}px) translate(-50%, -50%) ${extra}`;

// Fly an element along an arc from a to b (screen coordinates).
function fly(el, a, b, ms, { lift = 70, spin = 0, scale = 1 } = {}) {
	fx.appendChild(el);
	const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 - lift };
	return anim(el, [
		{ transform: at(a, `rotate(0deg) scale(${0.4 * scale})`), opacity: 0 },
		{ transform: at(a, `rotate(${spin * 0.1}deg) scale(${scale})`), opacity: 1, offset: 0.12 },
		{ transform: at(mid, `rotate(${spin * 0.55}deg) scale(${scale * 1.15})`), opacity: 1, offset: 0.55 },
		{ transform: at(b, `rotate(${spin}deg) scale(${scale})`), opacity: 1 },
	], ms, { easing: "cubic-bezier(.45,.05,.4,1)" });
}

// ---------------------------------------------------------------------------
// Protocol state

const P = {
	nodes: [], edges: [], secret: [], cheating: 0,
	phase: 0, round: 0,
	perm: null, colors: null, nonces: null, hashes: null, chosen: -1,
	p: null, v: null, // svg refs for the prover and verifier views
	stats: null,
};
let running = false, auto = false;
const pSvg = $("pSvg"), vSvg = $("vSvg");

const PHASES = [
	{ label: "Shuffle colors", run: phShuffle,
		text: "The prover relabels the three colors with a fresh random permutation. The coloring is still valid, but which color a node has now says nothing about the original." },
	{ label: "Lock the boxes", run: phLock,
		text: "Each node's color goes into a locked box: a commitment SHA-256(color | random nonce), whose first hex digits are printed on the box. The prover can't change a color later without the hash changing." },
	{ label: "Send to verifier", run: phSend,
		text: "The prover hands over all the locked boxes at once. The verifier sees the graph and the hashes, but no colors." },
	{ label: "Pick an edge", run: phChallenge,
		text: "The verifier picks one edge at random. Because the boxes are already locked, the prover can't adapt to the choice." },
	{ label: "Send the keys", run: phOpen,
		text: "The prover sends keys for the two endpoints only: their colors and nonces. Every other box stays shut." },
	{ label: "Check", run: phCheck,
		text: "The verifier rehashes each opened color with its nonce, checks it matches the box, and checks the two colors differ." },
];

function drawGraph(svg, { colors, hashes, see }) {
	svg.innerHTML = "";
	const refs = { edges: [], nodes: [], dots: [], locks: [] };
	const eL = svgEl("g", {}, svg), nL = svgEl("g", {}, svg);
	refs.lockLayer = svgEl("g", {}, svg);
	for (const [a, b] of P.edges) {
		const A = P.nodes[a], B = P.nodes[b];
		refs.edges.push(svgEl("line", { x1: A.x, y1: A.y, x2: B.x, y2: B.y, class: "edge" }, eL));
	}
	P.nodes.forEach((n, i) => {
		const g = svgEl("g", { class: "node", transform: `translate(${n.x} ${n.y})` }, nL);
		const pop = svgEl("g", { class: "pop" }, g);
		const d = svgEl("circle", { r: R, class: "dot" }, pop);
		if (colors) d.style.fill = fillOf(colors[i]);
		else d.classList.add("unknown");
		svgEl("text", { class: "num" }, pop).textContent = i + 1;
		refs.nodes.push(pop);
		refs.dots.push(d);
	});
	if (hashes) refs.locks = P.nodes.map((n, i) => makeLock(refs.lockLayer, n, hashes[i], see));
	return refs;
}

function makeLock(layer, n, hash, see) {
	const outer = svgEl("g", { class: "lock" + (see ? " see" : ""), transform: `translate(${n.x} ${n.y})` }, layer);
	const inner = svgEl("g", { class: "lock-inner" }, outer);
	svgEl("rect", { x: -L, y: -L, width: 2 * L, height: 2 * L, rx: 9, class: "box" }, inner);
	const pad = svgEl("g", { transform: "translate(0 -3)" }, inner);
	const shackle = svgEl("path", { class: "shackle", d: "M-5.5 -3 V-8.5 a5.5 5.5 0 0 1 11 0 V-3" }, pad);
	svgEl("rect", { x: -8.5, y: -4, width: 17, height: 13, rx: 2.5, class: "pbody" }, pad);
	svgEl("circle", { cx: 0, cy: 1.5, r: 1.9, class: "khole" }, pad);
	svgEl("rect", { x: -0.8, y: 1.5, width: 1.6, height: 4.2, class: "khole" }, pad);
	svgEl("text", { y: 18, class: "hash" }, inner).textContent = hash.slice(0, 6);
	return { outer, inner, shackle };
}

function keyIcon() {
	const s = svgEl("svg", { viewBox: "0 0 40 40", class: "key" });
	svgEl("circle", { cx: 12, cy: 20, r: 8.5, fill: "#e3b341", stroke: "#9a7414", "stroke-width": 1.5 }, s);
	svgEl("circle", { cx: 12, cy: 20, r: 3.2 }, s).style.fill = "var(--panel)";
	svgEl("path", { d: "M20 17.5 H37 V22.5 H34 V27 H30.5 V22.5 H28 V26 H24.5 V22.5 H20 Z", fill: "#e3b341", stroke: "#9a7414", "stroke-width": 1.2, "stroke-linejoin": "round" }, s);
	return s;
}

// Size a button to its widest label so the controls don't shift as it changes.
function fixWidth(btn, labels) {
	const cur = btn.textContent;
	btn.style.minWidth = "";
	let w = 0;
	for (const t of labels) { btn.textContent = t; w = Math.max(w, btn.getBoundingClientRect().width); }
	btn.textContent = cur;
	btn.style.minWidth = Math.ceil(w) + "px";
}

function setStepUI() {
	const lis = $("steps").children;
	for (let i = 0; i < lis.length; i++) {
		lis[i].classList.toggle("now", i === P.phase);
		lis[i].classList.toggle("done", i < P.phase);
	}
	$("caption").textContent = PHASES[P.phase].text;
	$("stepBtn").textContent = "Next: " + PHASES[P.phase].label;
	$("stepBtn").disabled = running;
	$("roundBtn").disabled = running;
	$("playBtn").textContent = auto ? "Stop ⏸" : "Auto ▶";
}

function log(htmlText) {
	const li = document.createElement("li");
	li.innerHTML = htmlText;
	$("log").prepend(li);
}

function startProtocol() {
	epoch++;
	const order = G.nodes.map((n) => n.id);
	P.nodes = G.nodes.map((n) => ({ x: n.x, y: n.y }));
	P.edges = G.edges.map((e) => [order.indexOf(e.a), order.indexOf(e.b)]);
	P.secret = G.nodes.map((n) => n.c);
	P.cheating = G.edges.filter(isBad).length;
	P.phase = 0; P.round = 0;
	P.stats = { accepted: 0, rejected: 0, pairs: [0, 0, 0, 0] };
	running = false; auto = false;
	$("log").innerHTML = "";
	$("editor").hidden = true;
	$("protocol").hidden = false;
	const note = $("cheatNote");
	note.hidden = !P.cheating;
	note.textContent = P.cheating
		? `This coloring has ${P.cheating} edge${P.cheating === 1 ? "" : "s"} with matching colors, so the prover is cheating. Each round the verifier has a ${pct(P.cheating / P.edges.length)} chance of landing on one.`
		: "";
	resetViews();
	renderStats();
	fixWidth($("stepBtn"), PHASES.map((ph) => "Next: " + ph.label));
	fixWidth($("playBtn"), ["Auto ▶", "Stop ⏸"]);
	setStepUI();
	window.scrollTo({ top: $("protocol").offsetTop - 12, behavior: "smooth" });
}

function resetViews() {
	fx.innerHTML = "";
	P.p = drawGraph(pSvg, { colors: P.secret });
	vSvg.innerHTML = "";
	P.v = null;
	$("vEmpty").hidden = false;
	$("perm").innerHTML = "Secret coloring";
	$("reel").innerHTML = "";
	$("pNote").innerHTML = "";
	$("vNote").innerHTML = "";
}

function leaveProtocol() {
	epoch++;
	auto = false; running = false;
	fx.innerHTML = "";
	$("protocol").hidden = true;
	$("editor").hidden = false;
	renderEditor();
}

function pct(x) {
	if (x >= 0.99995) return "99.99%+";
	return (100 * x).toFixed(x < 0.1 ? 1 : x > 0.99 ? 2 : 0) + "%";
}

function renderStats() {
	const s = P.stats, m = P.edges.length;
	const k = s.accepted + s.rejected;
	$("sRounds").textContent = k;
	$("sRes").textContent = s.rejected ? `${s.accepted} accepted · ${s.rejected} caught` : `${s.accepted} accepted`;
	let conf = 0, note;
	if (s.rejected) {
		conf = 1;
		note = "The verifier caught a bad edge, so the prover is lying.";
	} else {
		const fool = Math.pow(1 - 1 / m, s.accepted);
		conf = 1 - fool;
		note = `A prover with no valid coloring survives each round with probability at most 1 − 1/${m}. After ${s.accepted} round${s.accepted === 1 ? "" : "s"} that's ≤ ${fool < 1e-4 ? fool.toExponential(1) : fool.toFixed(4)}.`;
	}
	$("sConf").textContent = s.rejected ? "Rejected" : pct(conf);
	$("sConf").style.color = s.rejected ? "var(--bad)" : "";
	$("sBar").style.width = (100 * conf).toFixed(1) + "%";
	$("sBar").style.background = s.rejected ? "var(--bad)" : "";
	$("sConfNote").textContent = note;

	const pairs = $("pairs");
	pairs.innerHTML = "";
	const rows = [[0, 1], [0, 2], [1, 2]];
	const max = Math.max(1, ...s.pairs);
	rows.forEach(([a, b], i) => addPairRow(pairs, chip(a) + " " + chip(b), s.pairs[i], max, false));
	if (s.pairs[3] || P.cheating) addPairRow(pairs, "same", s.pairs[3], max, true);
}
function addPairRow(parent, label, n, max, same) {
	const l = html("span"); l.innerHTML = label;
	const bar = html("div", "bar" + (same ? " same" : ""));
	const fill = html("div"); fill.style.width = (100 * n) / max + "%";
	bar.appendChild(fill);
	parent.append(l, bar, html("span", null, n));
}

// Phase 1: shuffle ---------------------------------------------------------

async function phShuffle() {
	P.round++;
	// Clear the previous round.
	if (P.v) {
		await Promise.all([anim(vSvg, [{ opacity: 1 }, { opacity: 0 }], 300), anim(pSvg, [{ opacity: 1 }, { opacity: 0 }], 300)]);
	}
	resetViews();
	vSvg.getAnimations().forEach((a) => a.cancel());
	pSvg.getAnimations().forEach((a) => a.cancel());
	log(`<b>Round ${P.round}</b>`);

	const perm = shuffled([0, 1, 2]);
	P.perm = perm;
	const permBox = $("perm");
	permBox.innerHTML = "";
	const targets = [0, 1, 2].map((c) => {
		const m = html("span", "map");
		m.innerHTML = `${chip(c)} → <span class="chip"></span>`;
		permBox.appendChild(m);
		return m.lastElementChild;
	});
	const show = (pm) => {
		targets.forEach((t, c) => (t.style.background = fillOf(pm[c])));
		P.p.dots.forEach((d, i) => (d.style.fill = fillOf(pm[P.secret[i]])));
	};
	// Slot-machine spin through permutations, slowing down, then settle.
	let delay = 55;
	for (let k = 0; k < 9; k++) {
		show(shuffled([0, 1, 2]));
		P.p.nodes.forEach((n) => n.animate([{ transform: "scale(1)" }, { transform: "scale(0.82)" }, { transform: "scale(1)" }], { duration: delay * 0.9 / speed }));
		await sleep(delay);
		delay *= 1.2;
	}
	show(perm);
	await Promise.all(P.p.nodes.map((n, i) => anim(n, [{ transform: "scale(1)" }, { transform: "scale(1.3)" }, { transform: "scale(1)" }], 380, { delay: i * 18, easing: "ease-out" })));
	P.colors = P.secret.map((c) => perm[c]);
	$("pNote").innerHTML = "Same coloring, new names for the colors.";
	log(`Prover relabels colors: ${[0, 1, 2].map((c) => chip(c) + "→" + chip(perm[c])).join("  ")}`);
}

// Phase 2: lock ------------------------------------------------------------

async function phLock() {
	P.nonces = P.nodes.map(() => randHex(16));
	P.hashes = await guard(Promise.all(P.colors.map((c, i) => sha256hex(`${NAMES[c]}|${P.nonces[i]}`))));
	const locks = P.nodes.map((n, i) => makeLock(P.p.lockLayer, n, P.hashes[i], true));
	P.p.locks = locks;
	await Promise.all(locks.map((lk) => {
		lk.inner.style.opacity = 0;
		return Promise.all([
			anim(lk.inner, [
				{ transform: "translateY(-80px) scale(1.5) rotate(-12deg)", opacity: 0 },
				{ transform: "translateY(5px) scale(0.95) rotate(2deg)", opacity: 1, offset: 0.65 },
				{ transform: "translateY(-3px) scale(1.02)", opacity: 1, offset: 0.82 },
				{ transform: "translateY(0) scale(1)", opacity: 1 },
			], 560, { easing: "ease-in" }),
			// Shackle snaps shut as the box lands.
			anim(lk.shackle, [
				{ transform: "translateY(-5px)" },
				{ transform: "translateY(-5px)", offset: 0.85 },
				{ transform: "translateY(0)" },
			], 700),
		]);
	}));
	$("pNote").innerHTML = `${P.nodes.length} boxes locked. The prover can still see inside; nobody else can.`;
	log(`Prover commits to ${P.nodes.length} colors: <code>${P.hashes.slice(0, 4).map((h) => h.slice(0, 6)).join(" ")}${P.nodes.length > 4 ? " …" : ""}</code>`);
}

// Phase 3: send ------------------------------------------------------------

async function phSend() {
	const a = pSvg.getBoundingClientRect();
	const b = vSvg.getBoundingClientRect();
	const ghost = html("div", "ghost");
	ghost.style.width = a.width + "px";
	ghost.style.height = a.height + "px";
	const gs = svgEl("svg", { viewBox: `0 0 ${W} ${H}` }, ghost);
	drawGraph(gs, { colors: null, hashes: P.hashes });
	fx.appendChild(ghost);
	const s = b.width / a.width;
	const dx = b.left - a.left, dy = b.top - a.top;
	const T = (x, y, sc, r) => `translate(${a.left + x}px, ${a.top + y}px) rotate(${r}deg) scale(${sc})`;
	ghost.style.transformOrigin = "0 0";
	await anim(ghost, [
		{ transform: T(0, 0, 1, 0), opacity: 0 },
		{ transform: T(0, -10, 0.92, -1.5), opacity: 1, offset: 0.15 },
		{ transform: T(dx / 2, dy / 2 - 70, 0.8 * s, 2), opacity: 1, offset: 0.55 },
		{ transform: T(dx, dy, s, 0), opacity: 1 },
	], 1300, { easing: "cubic-bezier(.5,0,.3,1)" });
	$("vEmpty").hidden = true;
	P.v = drawGraph(vSvg, { colors: null, hashes: P.hashes });
	P.vHashes = P.hashes.slice();
	await anim(ghost, [{ opacity: 1 }, { opacity: 0 }], 150);
	ghost.remove();
	$("vNote").innerHTML = `Received ${P.nodes.length} locked boxes and their hashes.`;
	log(`Prover → Verifier: ${P.nodes.length} locked boxes`);
}

// Phase 4: challenge ---------------------------------------------------------

async function phChallenge() {
	const m = P.edges.length;
	const chosen = randInt(m);
	const reel = $("reel");
	reel.innerHTML = "";
	const slot = html("span", "slot");
	reel.append("Edge", slot);
	const label = (j) => `${P.edges[j][0] + 1} – ${P.edges[j][1] + 1}`;

	const hot = (j, on, cls = "hot") => {
		P.v.edges[j].classList.toggle(cls, on);
		if (cls !== "hot") for (const v of P.edges[j]) P.v.locks[v].outer.classList.toggle(cls, on);
	};
	// Roulette: hop between random edges, each hop a little slower, landing on `chosen`.
	const delays = [];
	for (let d = 35; d < 300; d *= 1.11) delays.push(d);
	let prev = -1;
	for (let t = 0; t < delays.length; t++) {
		let j = t === delays.length - 1 ? chosen : randInt(m);
		if (m > 1 && j === prev && t !== delays.length - 1) j = (j + 1 + randInt(m - 1)) % m;
		if (t === delays.length - 2 && m > 1 && j === chosen) j = (chosen + 1) % m; // keep the landing a surprise
		if (prev >= 0) hot(prev, false);
		hot(j, true);
		slot.textContent = label(j);
		slot.animate([{ transform: "translateY(-6px)", opacity: 0.3 }, { transform: "translateY(0)", opacity: 1 }], { duration: Math.min(140, delays[t]) / speed });
		prev = j;
		await sleep(delays[t]);
	}
	// Landed: blink, then mark as chosen.
	slot.classList.add("land");
	for (let i = 0; i < 3; i++) {
		hot(chosen, false); await sleep(90);
		hot(chosen, true); await sleep(100);
	}
	hot(chosen, false);
	hot(chosen, true, "chosen");
	P.chosen = chosen;
	const [u, v] = P.edges[chosen];

	// Send the challenge back to the prover.
	const mid = (svg) => screenPt(svg, (P.nodes[u].x + P.nodes[v].x) / 2, (P.nodes[u].y + P.nodes[v].y) / 2);
	const pill = html("div", "pill", `Open ${u + 1} and ${v + 1}`);
	await fly(pill, mid(vSvg), mid(pSvg), 900, { lift: 50 });
	pill.remove();
	P.p.edges[chosen].classList.add("chosen");
	for (const x of [u, v]) P.p.locks[x].outer.classList.add("chosen");
	$("vNote").innerHTML = `Challenge: edge ${u + 1} – ${v + 1}, one of ${m}.`;
	$("pNote").innerHTML = `The verifier asks for nodes ${u + 1} and ${v + 1}.`;
	log(`Verifier → Prover: open edge ${u + 1}–${v + 1}`);
}

// Phase 5: open ------------------------------------------------------------

async function unlock(lk) {
	await anim(lk.shackle, [{ transform: "translateY(0)" }, { transform: "translateY(-6px)" }], 220, { easing: "ease-out" });
	await anim(lk.inner, [
		{ transform: "translateY(0) rotate(0)", opacity: 1 },
		{ transform: "translateY(-14px) rotate(-6deg)", opacity: 1, offset: 0.35 },
		{ transform: "translateY(-46px) rotate(-14deg) scale(0.8)", opacity: 0 },
	], 520, { easing: "ease-in" });
	lk.outer.remove();
}

async function phOpen() {
	const [u, v] = P.edges[P.chosen];
	const trips = [u, v].map(async (x, k) => {
		await sleep(k * 220);
		const key = keyIcon();
		const a = screenPt(pSvg, P.nodes[x].x, P.nodes[x].y);
		const b = screenPt(vSvg, P.nodes[x].x, P.nodes[x].y);
		await fly(key, a, b, 1050, { lift: 80 + k * 30, spin: 360 });
		// Turn the key in the lock.
		await anim(key, [
			{ transform: at(b, "rotate(360deg) scale(1)") },
			{ transform: at(b, "rotate(450deg) scale(0.9)") },
		], 260, { easing: "ease-in-out" });
		key.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 250 / speed, fill: "forwards" });
		await unlock(P.v.locks[x]);
		key.remove();
		const dot = P.v.dots[x];
		dot.classList.remove("unknown");
		dot.style.fill = fillOf(P.colors[x]);
		await anim(P.v.nodes[x], [{ transform: "scale(0.6)" }, { transform: "scale(1.35)" }, { transform: "scale(1)" }], 380, { easing: "ease-out" });
	});
	// The prover opens its own copies too, so both sides match.
	const own = [u, v].map((x) => unlock(P.p.locks[x]));
	await Promise.all([...trips, ...own]);
	$("pNote").innerHTML = `Sent the keys for ${u + 1} and ${v + 1}. The other ${P.nodes.length - 2} boxes stay locked.`;
	log(`Prover → Verifier: keys for ${u + 1} (${chip(P.colors[u])}, nonce <code>${P.nonces[u].slice(0, 6)}…</code>) and ${v + 1} (${chip(P.colors[v])}, nonce <code>${P.nonces[v].slice(0, 6)}…</code>)`);
}

// Phase 6: check -------------------------------------------------------------

async function phCheck() {
	const [u, v] = P.edges[P.chosen];
	const note = $("vNote");
	note.innerHTML = "";
	let hashesOk = true;
	for (const x of [u, v]) {
		const h = await guard(sha256hex(`${NAMES[P.colors[x]]}|${P.nonces[x]}`));
		const ok = h === P.vHashes[x];
		hashesOk = hashesOk && ok;
		const line = html("span", "line");
		line.innerHTML = `H(${NAMES[P.colors[x]]} | ${P.nonces[x].slice(0, 6)}…) = ${h.slice(0, 6)} <span class="${ok ? "ok" : "warn"}">${ok ? "✓ matches box" : "✗ mismatch"}</span>`;
		note.appendChild(line);
		await anim(line, [{ opacity: 0, transform: "translateX(-8px)" }, { opacity: 1, transform: "none" }], 260);
		await sleep(250);
	}
	const differ = P.colors[u] !== P.colors[v];
	const pass = hashesOk && differ;
	const cls = pass ? "pass" : "fail";
	P.v.edges[P.chosen].classList.remove("chosen");
	P.v.edges[P.chosen].classList.add(cls);
	P.p.edges[P.chosen].classList.remove("chosen");
	P.p.edges[P.chosen].classList.add(cls);

	const verdict = html("span", "verdict " + (pass ? "ok" : "warn"));
	verdict.innerHTML = pass ? `${chip(P.colors[u])} ≠ ${chip(P.colors[v])} Different colors. Accept.` : `${chip(P.colors[u])} = ${chip(P.colors[v])} Same color. The prover is caught!`;
	const reel = $("reel");
	reel.innerHTML = "";
	reel.appendChild(verdict);
	await anim(verdict, [{ transform: "scale(0.6)", opacity: 0 }, { transform: "scale(1.1)", opacity: 1, offset: 0.7 }, { transform: "scale(1)", opacity: 1 }], 380);

	const s = P.stats;
	if (pass) s.accepted++; else s.rejected++;
	if (!differ) s.pairs[3]++;
	else {
		const a = Math.min(P.colors[u], P.colors[v]), b = Math.max(P.colors[u], P.colors[v]);
		s.pairs[a === 0 ? b - 1 : 2]++;
	}
	renderStats();
	log(pass ? `Verifier: hashes match, colors differ. <b>Accept.</b>` : `Verifier: <b style="color:var(--bad)">reject</b>, the prover is caught.`);
	if (!pass) auto = false;
}

// Controls -------------------------------------------------------------------

async function runSteps(untilRoundEnd) {
	if (running) return;
	running = true;
	const e = epoch;
	setStepUI();
	try {
		do {
			await PHASES[P.phase].run();
			P.phase = (P.phase + 1) % PHASES.length;
			setStepUI();
		} while (untilRoundEnd && P.phase !== 0);
	} catch (err) {
		if (err !== ABORT) throw err;
	} finally {
		if (e === epoch) { running = false; setStepUI(); }
	}
}

$("lockBtn").addEventListener("click", startProtocol);
$("editBtn").addEventListener("click", leaveProtocol);
$("stepBtn").addEventListener("click", () => runSteps(false));
$("roundBtn").addEventListener("click", () => runSteps(true));
$("playBtn").addEventListener("click", async () => {
	if (auto) { auto = false; setStepUI(); return; }
	if (running) return;
	auto = true;
	setStepUI();
	const e = epoch;
	while (auto && e === epoch) {
		await runSteps(true);
		if (!auto || e !== epoch) break;
		try { await sleep(700); } catch { break; }
	}
	if (e === epoch) setStepUI();
});
$("speed").addEventListener("change", (e) => (speed = +e.target.value));
if (matchMedia("(prefers-reduced-motion: reduce)").matches) { speed = 4; $("speed").value = "4"; }

// Start with something to play with.
{
	const { pts, edges } = PRESETS.petersen();
	G.nodes = pts.map((p) => ({ id: G.next++, x: Math.round(p.x), y: Math.round(p.y), c: -1 }));
	G.edges = edges.map(([a, b]) => ({ a: G.nodes[a].id, b: G.nodes[b].id }));
}
renderEditor();
