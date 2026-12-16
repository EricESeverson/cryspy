"use strict";

// Zero-knowledge proof that a sudoku has a solution (Gradwohl, Naor, Pinkas and
// Rothblum, 2007). Each round: the prover relabels the digits with a random
// permutation, commits to every cell as H(digit | nonce), the verifier picks a
// row, a column, a box or the clues, the prover opens those cells, and the
// verifier checks them. An n×n grid has 3n + 1 challenges.

const NS = "http://www.w3.org/2000/svg";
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
// Nine hand-picked digit colors; bigger grids spread hues around the wheel.
let digits = 9;
const hue = (d) => (digits <= 9 ? `var(--d${d})` : `hsl(${Math.round(((d - 1) * 360) / digits)} 68% 55%)`);
const tint = (d) => `color-mix(in srgb, ${hue(d)} var(--tint), var(--panel))`;
const chip = (d) => `<span class="chip" style="background:${tint(d)}">${d}</span>`;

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
// Sudoku rules. A grid is a flat array of n*n digits, 0 for blank.

const boxOf = (i, n) => {
	const b = Math.sqrt(n);
	return Math.floor(Math.floor(i / n) / b) * b + Math.floor((i % n) / b);
};

// Everything the verifier can ask for: n rows, n columns, n boxes and the clues.
function challenges(n, clue) {
	const all = [...Array(n * n).keys()];
	const hs = [];
	for (let k = 0; k < n; k++) hs.push({ type: "row", k, label: `Row ${k + 1}`, cells: all.filter((i) => Math.floor(i / n) === k) });
	for (let k = 0; k < n; k++) hs.push({ type: "col", k, label: `Column ${k + 1}`, cells: all.filter((i) => i % n === k) });
	for (let k = 0; k < n; k++) hs.push({ type: "box", k, label: `Box ${k + 1}`, cells: all.filter((i) => boxOf(i, n) === k) });
	hs.push({ type: "clues", k: 0, label: "The clues", cells: all.filter((i) => clue[i]) });
	return hs;
}

// Cells that break a challenge. In a row, column or box no digit may repeat. The
// opened clues must be a relabeling of the printed ones: equal clues open to equal
// digits and different clues to different digits.
function badCells(h, vals, clue) {
	const bad = new Set(), to = new Map(), from = new Map();
	for (const i of h.cells) {
		const v = vals[i];
		if (!v) continue;
		const key = h.type === "clues" ? clue[i] : i;
		if (to.has(key) && vals[to.get(key)] !== v) { bad.add(i); bad.add(to.get(key)); }
		if (from.has(v) && (h.type === "clues" ? clue[from.get(v)] : from.get(v)) !== key) { bad.add(i); bad.add(from.get(v)); }
		if (!to.has(key)) to.set(key, i);
		if (!from.has(v)) from.set(v, i);
	}
	return bad;
}

// Backtracking search, fewest candidates first, digits in random order. Returns up
// to `limit` solutions, or null if it runs out of budget.
function solve(clue, n, limit = 1, budget = 60000) {
	const g = clue.slice(), full = (1 << n) - 1;
	const row = new Array(n).fill(0), col = new Array(n).fill(0), box = new Array(n).fill(0);
	const put = (i, b) => { row[Math.floor(i / n)] ^= b; col[i % n] ^= b; box[boxOf(i, n)] ^= b; };
	const used = (i) => row[Math.floor(i / n)] | col[i % n] | box[boxOf(i, n)];
	for (let i = 0; i < g.length; i++) {
		if (!g[i]) continue;
		const b = 1 << (g[i] - 1);
		if (used(i) & b) return [];
		put(i, b);
	}
	const out = [];
	const rec = () => {
		if (--budget < 0) return true;
		let best = -1, free = 0, count = n + 1;
		for (let i = 0; i < g.length && count > 1; i++) {
			if (g[i]) continue;
			const f = full & ~used(i);
			let c = 0;
			for (let x = f; x; x &= x - 1) c++;
			if (c < count) { best = i; free = f; count = c; }
		}
		if (best < 0) { out.push(g.slice()); return out.length >= limit; }
		for (const d of shuffled([...Array(n).keys()])) {
			if (!(free & (1 << d))) continue;
			g[best] = d + 1; put(best, 1 << d);
			const stop = rec();
			g[best] = 0; put(best, 1 << d);
			if (stop) return true;
		}
		return false;
	};
	rec();
	return budget < 0 && out.length < limit ? null : out;
}

// A random puzzle with exactly one solution.
// A random full grid for any size: the standard pattern, with rows shuffled within
// bands, bands shuffled, the same for columns, and the digits relabeled.
function randomGrid(n) {
	const b = Math.sqrt(n);
	const lines = () => shuffled([...Array(b).keys()]).flatMap((band) => shuffled([...Array(b).keys()]).map((k) => band * b + k));
	const rows = lines(), cols = lines(), names = shuffled([...Array(n).keys()]);
	const g = [];
	for (const r of rows) for (const c of cols) g.push(names[(b * (r % b) + Math.floor(r / b) + c) % n] + 1);
	return g;
}

// A big puzzle: a random grid with a fraction of the cells kept as clues. It may
// have more than one solution, which doesn't matter for the proof; the grid it came
// from is kept so Solve can answer instantly.
function bigPuzzle(n, keep) {
	const grid = randomGrid(n);
	const clue = grid.map((d) => (Math.random() < keep ? d : 0));
	return [n, clue, grid];
}

function randomPuzzle(n, target) {
	const clue = solve(new Array(n * n).fill(0), n)[0];
	let left = n * n;
	for (const i of shuffled([...clue.keys()])) {
		if (left <= target) break;
		const d = clue[i];
		clue[i] = 0;
		const s = solve(clue, n, 2);
		if (s && s.length === 1) left--; else clue[i] = d;
	}
	return clue;
}

// ---------------------------------------------------------------------------
// Drawing the grid

const SIZE = 600, EDGE = 5;
const cellSize = (n) => (SIZE - 2 * EDGE) / n;
const center = (i, n) => ({ x: EDGE + cellSize(n) * ((i % n) + 0.5), y: EDGE + cellSize(n) * (Math.floor(i / n) + 0.5) });

function gridLines(svg, n) {
	const g = svgEl("g", { "pointer-events": "none" }, svg), b = Math.sqrt(n), c = cellSize(n);
	for (const thick of [false, true]) {
		for (let k = 1; k < n; k++) {
			if ((k % b === 0) !== thick) continue;
			const p = EDGE + k * c, cls = thick ? "thick" : "thin";
			svgEl("line", { x1: p, x2: p, y1: EDGE, y2: SIZE - EDGE, class: cls }, g);
			svgEl("line", { y1: p, y2: p, x1: EDGE, x2: SIZE - EDGE, class: cls }, g);
		}
	}
	svgEl("rect", { x: EDGE, y: EDGE, width: SIZE - 2 * EDGE, height: SIZE - 2 * EDGE, rx: 4, class: "frame" }, g);
}
const paper = (svg) => svgEl("rect", { x: EDGE, y: EDGE, width: SIZE - 2 * EDGE, height: SIZE - 2 * EDGE, rx: 4, class: "paper" }, svg);

// The printed clue, small, in a cell's top left corner.
function corner(parent, c, d) {
	const t = svgEl("text", { x: -c * 0.33, y: -c * 0.31, class: "corner", "font-size": c * 0.22 }, parent);
	t.textContent = d;
	return t;
}

// ---------------------------------------------------------------------------
// Editor

const G = { n: 9, clue: [], sol: [], sel: -1, known: null };
let mode = "solution";
const board = $("board");

function load(n, clue, known = null) {
	G.n = n;
	G.clue = clue;
	G.known = known;
	G.sol = clue.slice();
	G.sel = clue.indexOf(0);
	buildPad();
	renderEditor();
}

function failing() {
	return challenges(G.n, G.clue).filter((h) => badCells(h, G.sol, G.clue).size);
}

function renderEditor() {
	const { n, clue, sol, sel } = G, c = cellSize(n);
	board.innerHTML = "";
	paper(board);
	const fails = failing();
	const bad = new Set();
	for (const h of fails) if (h.type !== "clues") for (const i of badCells(h, sol, clue)) bad.add(i);
	for (let i = 0; i < n * n; i++) {
		const p = center(i, n);
		const peer = sel >= 0 && (i % n === sel % n || Math.floor(i / n) === Math.floor(sel / n) || boxOf(i, n) === boxOf(sel, n));
		svgEl("rect", { "data-cell": i, x: p.x - c / 2, y: p.y - c / 2, width: c, height: c,
			class: "tile" + (clue[i] ? " clue" : "") + (i === sel ? " sel" : peer ? " peer" : "") }, board);
		const ignored = clue[i] && sol[i] !== clue[i];
		if (sol[i]) {
			svgEl("text", { x: p.x, y: p.y, "font-size": c * 0.56, class: "digit" + (clue[i] ? " clue" : "") + (bad.has(i) || ignored ? " bad" : "") }, board).textContent = sol[i];
		}
		if (ignored) corner(svgEl("g", { transform: `translate(${p.x} ${p.y})` }, board), c, clue[i]);
	}
	gridLines(board, n);

	const clues = clue.filter(Boolean).length;
	const blank = sol.filter((d) => !d).length;
	const ignored = clue.filter((d, i) => d && sol[i] !== d).length;
	const parts = [`<b>${clues}</b> clue${clues === 1 ? "" : "s"}`];
	if (blank) parts.push(`${blank} blank`);
	if (bad.size) parts.push(`<span class="warn">${bad.size} cells clash</span>`);
	if (ignored) parts.push(`<span class="warn">${ignored} clue${ignored === 1 ? "" : "s"} ignored</span>`);
	if (!blank && !fails.length && clues) parts.push(`<span class="ok">valid solution</span>`);
	$("status").innerHTML = parts.join(" · ");
	const btn = $("lockBtn");
	btn.disabled = blank > 0 || clues === 0;
	const cheats = !btn.disabled && fails.length > 0;
	btn.classList.toggle("cheat", cheats);
	btn.textContent = cheats ? "Lock in (the prover will cheat) →" : "Lock in solution →";
	btn.title = btn.disabled ? "Add at least one clue and fill every cell first" : "";
}

function buildPad() {
	const pad = $("pad");
	pad.innerHTML = "";
	pad.className = "pad n" + G.n;
	pad.style.gridTemplateColumns = `repeat(${G.n === 9 ? 3 : Math.sqrt(G.n)}, 1fr)`;
	for (let d = 1; d <= G.n; d++) {
		const b = html("button", null, d);
		b.addEventListener("click", () => enter(d));
		pad.appendChild(b);
	}
	const e = html("button", "erase", "Erase");
	e.addEventListener("click", () => enter(0));
	pad.appendChild(e);
}

function setHint(text, warn) {
	$("hint").textContent = text;
	$("hint").style.color = warn ? "var(--bad)" : "";
}
const HINTS = {
	solution: "Click a cell and type a digit to fill in the solution, or press Solve.",
	clues: "Click a cell and type a digit to change the puzzle's clues.",
};

function enter(d) {
	const i = G.sel;
	if (i < 0) return setHint("Pick a cell first.", true);
	if (mode === "solution") {
		if (G.clue[i]) return setHint("That cell is a clue. Switch to Clues to change it.", true);
		G.sol[i] = d;
	} else {
		G.clue[i] = d;
		G.sol[i] = d;
	}
	setHint(HINTS[mode]);
	renderEditor();
}

board.addEventListener("pointerdown", (e) => {
	const t = e.target.closest("[data-cell]");
	if (!t) return;
	G.sel = +t.dataset.cell;
	renderEditor();
});
// On grids past 9 a second key right after the first makes two digits: 1 then 2 is 12.
let firstKey = null;
function typed(d) {
	const n = G.n, now = performance.now();
	if (firstKey && firstKey.cell === G.sel && now - firstKey.t < 900 && firstKey.d * 10 + d <= n) {
		enter(firstKey.d * 10 + d);
		firstKey = null;
		return true;
	}
	firstKey = null;
	if (d === 0 || d > n) return false;
	enter(d);
	if (d * 10 <= n) firstKey = { d, cell: G.sel, t: now };
	return true;
}

board.addEventListener("keydown", (e) => {
	if (e.metaKey || e.ctrlKey || e.altKey) return;
	const move = { ArrowLeft: [0, -1], ArrowRight: [0, 1], ArrowUp: [-1, 0], ArrowDown: [1, 0] }[e.key];
	const n = G.n;
	if (move) {
		const s = Math.max(0, G.sel);
		const r = (Math.floor(s / n) + move[0] + n) % n, c = ((s % n) + move[1] + n) % n;
		G.sel = r * n + c;
		renderEditor();
	} else if (/^[0-9]$/.test(e.key) && (typed(+e.key) || e.key !== "0")) {
		// handled by typed()
	} else if (["Backspace", "Delete", "0", " "].includes(e.key)) enter(0);
	else return;
	e.preventDefault();
});

document.querySelectorAll(".seg button").forEach((b) => b.addEventListener("click", () => {
	mode = b.dataset.mode;
	document.querySelectorAll(".seg button").forEach((x) => {
		x.classList.toggle("on", x === b);
		x.setAttribute("aria-pressed", x === b);
	});
	setHint(HINTS[mode]);
}));

// The solution to the clues, or null after explaining why there is none.
function solved() {
	const k = G.known;
	if (k && G.clue.every((d, i) => !d || d === k[i])) return k.slice();
	const s = solve(G.clue, G.n, 1, 20000 * G.n);
	if (!s) setHint("The search gave up on this puzzle. Try filling it in by hand.", true);
	else if (!s.length) setHint("This puzzle has no solution. To lock one in anyway, use Cheat… → Guess the blanks.", true);
	return s && s[0] ? s[0] : null;
}

$("unfillBtn").addEventListener("click", () => { G.sol = G.clue.slice(); setHint(HINTS[mode]); renderEditor(); });
$("autoBtn").addEventListener("click", () => {
	const s = solved();
	if (!s) return;
	G.sol = s;
	setHint("Solved. Lock it in to start proving.");
	renderEditor();
});

// Cheats -------------------------------------------------------------------

// Swap two cells in the same row that aren't clues.
function swapTwo(sol) {
	const { n, clue } = G;
	const pairs = [];
	for (let i = 0; i < n * n; i++)
		for (let j = i + 1; j < n * n && Math.floor(j / n) === Math.floor(i / n); j++)
			if (!clue[i] && !clue[j] && sol[i] !== sol[j]) pairs.push([i, j]);
	if (!pairs.length) return null;
	const [i, j] = pairs[randInt(pairs.length)];
	const s = sol.slice();
	[s[i], s[j]] = [s[j], s[i]];
	return s;
}

// Fill each box with its missing digits, then swap within boxes to hide clashes.
function guess() {
	const { n, clue } = G;
	const hs = challenges(n, clue);
	const score = (s) => hs.filter((h) => badCells(h, s, clue).size).length;
	const s = clue.slice();
	const open = hs.filter((h) => h.type === "box").map((h) => {
		const blanks = h.cells.filter((i) => !clue[i]);
		const have = new Set(h.cells.map((i) => clue[i]));
		const missing = shuffled([...Array(n).keys()].map((d) => d + 1).filter((d) => !have.has(d)));
		blanks.forEach((i, k) => (s[i] = missing[k]));
		return blanks;
	}).filter((b) => b.length > 1);
	let cur = score(s);
	for (let t = 0; open.length && cur > 2 && t < 2500; t++) {
		const b = open[randInt(open.length)];
		const i = b[randInt(b.length)], j = b[randInt(b.length)];
		[s[i], s[j]] = [s[j], s[i]];
		const next = score(s);
		if (next <= cur) cur = next; else [s[i], s[j]] = [s[j], s[i]];
	}
	return cur === 0 ? swapTwo(s) : s;
}

// A grid whose rows, columns and boxes are all perfect but that isn't a solution to
// these clues: swap two rows or two columns inside a band of the real solution.
function otherPuzzle(sol) {
	const { n, clue } = G, b = Math.sqrt(n);
	const clues = challenges(n, clue).pop();
	const tries = [];
	for (const byRow of [true, false])
		for (let x = 0; x < n; x++)
			for (let y = x + 1; y < n && Math.floor(y / b) === Math.floor(x / b); y++) tries.push([byRow, x, y]);
	for (const [byRow, x, y] of shuffled(tries)) {
		const s = sol.slice();
		for (let k = 0; k < n; k++) {
			const i = byRow ? x * n + k : k * n + x, j = byRow ? y * n + k : k * n + y;
			[s[i], s[j]] = [s[j], s[i]];
		}
		if (badCells(clues, s, clue).size) return s;
	}
	return null;
}

$("cheat").addEventListener("change", (e) => {
	const kind = e.target.value;
	e.target.value = "";
	let s;
	if (kind === "guess") s = guess();
	else {
		const real = solved();
		if (!real) return;
		s = kind === "swap" ? swapTwo(real) : otherPuzzle(real);
	}
	if (!s) return setHint("That cheat doesn't work on this puzzle. Try another one.", true);
	G.sol = s;
	setHint({
		guess: "Blanks filled with guesses. Clashing cells are red.",
		swap: "Two cells of the real solution are swapped. Clashing cells are red.",
		clues: "Every row, column and box is perfect, but some clues are wrong. Only a clue check can catch this.",
	}[kind]);
	renderEditor();
});

// Presets ------------------------------------------------------------------

const parse = (s) => [...s].map(Number);
const PRESETS = {
	small: () => [4, parse("1004300020000003")],
	classic: () => [9, parse("530070000600195000098000060800060003400803001700020006060000280000419005000080079")],
	random: () => [9, randomPuzzle(9, 32)],
	hard: () => [9, parse("100007090030020008009600500005300900010080002600004000300000010040000007007000300")],
	impossible: () => [4, parse("1230000400000000")],
	blank4: () => [4, new Array(16).fill(0)],
	blank9: () => [9, new Array(81).fill(0)],
	random16: () => bigPuzzle(16, 0.5),
	random25: () => bigPuzzle(25, 0.5),
	blank16: () => [16, new Array(256).fill(0)],
};
$("preset").addEventListener("change", (e) => {
	const name = e.target.value;
	e.target.value = "";
	if (!PRESETS[name]) return;
	load(...PRESETS[name]());
	document.querySelector(`.seg [data-mode=${name.startsWith("blank") ? "clues" : "solution"}]`).click();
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
	n: 9, clue: [], secret: [], hs: [], bad: 0,
	phase: 0, round: 0,
	perm: null, vals: null, nonces: null, hashes: null, vHashes: null, chosen: null,
	p: null, v: null, // svg refs for the prover and verifier views
	watch: 0, seen: [], // seen[cell][digit]: how often the verifier saw it there
	stats: null,
};
let running = false, auto = false;
const pSvg = $("pSvg"), vSvg = $("vSvg");

const PHASES = [
	{ label: "Shuffle digits", run: phShuffle,
		text: "The prover swaps the digits around with a fresh random relabeling. Rows, columns and boxes still hold each digit once, but what a cell shows now says nothing about its real digit." },
	{ label: "Lock the boxes", run: phLock,
		text: "Each cell's digit goes into a locked box: a commitment SHA-256(digit | random nonce), whose first hex digits are printed on it. The prover can't change a digit later without the hash changing." },
	{ label: "Send to verifier", run: phSend,
		text: "The prover hands over all the locked boxes at once. The verifier sees the hashes and the printed clues, but no digits of the solution." },
	{ label: "Pick a challenge", run: phChallenge,
		text: "The verifier picks a row, a column, a box or the clues at random. Because everything is already locked, the prover can't adapt to the choice." },
	{ label: "Send the keys", run: phOpen,
		text: "The prover sends keys for the challenged cells only: their digits and nonces. Every other box stays shut." },
	{ label: "Check", run: phCheck,
		text: "The verifier rehashes each opened digit with its nonce. A row, column or box must hold every digit once. Opened clues must be a relabeling of the printed ones: equal clues match, different clues differ." },
];

function drawGrid(svg, { vals, hashes, see }) {
	const { n, clue } = P, c = cellSize(n);
	svg.innerHTML = "";
	paper(svg);
	const refs = { cells: [], locks: [] };
	const cL = svgEl("g", {}, svg);
	for (let i = 0; i < n * n; i++) {
		const p = center(i, n);
		const g = svgEl("g", { class: "cell", "data-cell": i, transform: `translate(${p.x} ${p.y})` }, cL);
		const pop = svgEl("g", { class: "pop" }, g);
		const tile = svgEl("rect", { x: -c / 2, y: -c / 2, width: c, height: c, class: "tile" }, pop);
		const digit = svgEl("text", { class: "digit", "font-size": c * 0.5 }, pop);
		const mark = clue[i] ? corner(pop, c, clue[i]) : null;
		refs.cells.push({ pop, tile, digit, mark });
		if (vals) setCell(refs.cells[i], vals[i]);
		else if (clue[i]) { // only the printed clue
			tile.classList.add("clue");
			digit.textContent = clue[i];
			mark.style.display = "none";
		}
	}
	gridLines(svg, n);
	refs.lockLayer = svgEl("g", {}, svg);
	refs.houseLayer = svgEl("g", {}, svg);
	if (hashes) refs.locks = hashes.map((h, i) => makeLock(refs.lockLayer, i, h, see));
	return refs;
}

// Show a relabeled digit; the printed clue stays visible in the corner.
function setCell(cell, d) {
	cell.tile.style.fill = tint(d);
	cell.digit.textContent = d;
	if (cell.mark) cell.mark.style.display = "";
}

function makeLock(layer, i, hash, see) {
	const p = center(i, P.n), c = cellSize(P.n);
	const outer = svgEl("g", { class: "lock" + (see ? " see" : ""), "data-cell": i, transform: `translate(${p.x} ${p.y}) scale(${c / 52})` }, layer);
	const inner = svgEl("g", { class: "lock-inner" }, outer);
	svgEl("rect", { x: -24, y: -24, width: 48, height: 48, rx: 8, class: "box" }, inner);
	// The prover sees through their own boxes, so there the padlock moves off the digit.
	const pad = svgEl("g", { transform: see ? "translate(15 -13) scale(0.55)" : "translate(0 -2)" }, inner);
	const shackle = svgEl("path", { class: "shackle", d: "M-5.5 -3 V-8.5 a5.5 5.5 0 0 1 11 0 V-3" }, pad);
	svgEl("rect", { x: -8.5, y: -4, width: 17, height: 13, rx: 2.5, class: "pbody" }, pad);
	svgEl("circle", { cx: 0, cy: 1.5, r: 1.9, class: "khole" }, pad);
	svgEl("rect", { x: -0.8, y: 1.5, width: 1.6, height: 4.2, class: "khole" }, pad);
	if (P.n <= 16) svgEl("text", { y: 18.5, class: "hash" }, inner).textContent = hash.slice(0, 6); // too small to read past 16
	if (P.clue[i]) corner(inner, 52, P.clue[i]);
	return { outer, inner, shackle };
}

// Outline a challenge: one frame around a row, column or box, or one per clue.
function drawHouse(layer, h, cls) {
	const c = cellSize(P.n), b = Math.sqrt(P.n);
	const g = svgEl("g", { class: `house ${cls}` + (h.type === "clues" ? " many" : "") }, layer);
	if (h.type === "clues") {
		for (const i of h.cells) {
			const p = center(i, P.n);
			svgEl("rect", { x: p.x - c / 2 + 2, y: p.y - c / 2 + 2, width: c - 4, height: c - 4, rx: 5 }, g);
		}
		return g;
	}
	const p = center(h.cells[0], P.n);
	const w = h.type === "row" ? P.n : h.type === "col" ? 1 : b;
	const t = h.type === "col" ? P.n : h.type === "row" ? 1 : b;
	svgEl("rect", { x: p.x - c / 2, y: p.y - c / 2, width: w * c, height: t * c, rx: 6 }, g);
	return g;
}
function houseCenter(h) {
	const ps = h.cells.map((i) => center(i, P.n));
	if (h.type === "clues") return { x: SIZE / 2, y: SIZE / 2 };
	return { x: ps.reduce((s, p) => s + p.x, 0) / ps.length, y: ps.reduce((s, p) => s + p.y, 0) / ps.length };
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
	P.n = digits = G.n;
	P.clue = G.clue.slice();
	P.secret = G.sol.slice();
	P.hs = challenges(P.n, P.clue);
	const bad = P.hs.filter((h) => badCells(h, P.secret, P.clue).size);
	P.bad = bad.length;
	P.phase = 0; P.round = 0;
	P.watch = Math.max(0, P.clue.indexOf(0));
	P.seen = P.secret.map(() => new Array(P.n + 1).fill(0));
	P.stats = { accepted: 0, rejected: 0, forced: 0 };
	running = false; auto = false;
	$("log").innerHTML = "";
	$("editor").hidden = true;
	$("protocol").hidden = false;
	const note = $("cheatNote");
	note.hidden = !P.bad;
	note.textContent = P.bad
		? `The prover is cheating: ${P.bad} of the ${P.hs.length} possible challenges would expose them (${bad.map((h) => h.label.toLowerCase()).join(", ")}). Each round the verifier has a ${pct(P.bad / P.hs.length)} chance of picking one.`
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
	for (const svg of [pSvg, vSvg]) svg.getAnimations().forEach((a) => a.cancel());
	P.p = drawGrid(pSvg, { vals: P.secret });
	P.v = drawGrid(vSvg, {});
	drawWatch();
	$("perm").innerHTML = "Secret solution, with the clue in the corner of each clue cell";
	$("reel").innerHTML = "The public puzzle";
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
	const s = P.stats, m = P.hs.length;
	const k = s.accepted + s.rejected;
	$("sRounds").textContent = k;
	$("sRes").textContent = (s.rejected ? `${s.accepted} accepted · ${s.rejected} caught` : `${s.accepted} accepted`)
		+ (s.forced ? ` · ${s.forced} chosen by hand` : "");
	// Only random challenges count: a prover who knows the question can always pass.
	const random = s.accepted - s.forced;
	const fool = Math.pow(1 - 1 / m, random);
	const conf = s.rejected ? 1 : 1 - fool;
	$("sConf").textContent = s.rejected ? "Rejected" : pct(conf);
	$("sConf").style.color = s.rejected ? "var(--bad)" : "";
	$("sBar").style.width = (100 * conf).toFixed(1) + "%";
	$("sBar").style.background = s.rejected ? "var(--bad)" : "";
	$("sConfNote").textContent = s.rejected
		? "The opened cells broke a rule, so the prover is lying."
		: (s.forced ? `Accepted rounds whose challenge you chose don't count, since a cheater who knows the question in advance can always pass. ` : "") + `A prover without a solution fails at least 1 of the ${m} challenges, so they survive a round with probability at most ${m - 1}/${m}. After ${random} random round${random === 1 ? "" : "s"} that's ≤ ${fool < 1e-4 ? fool.toExponential(1) : fool.toFixed(4)}.`;
	renderHist();
}

function renderHist() {
	const counts = P.seen[P.watch], max = Math.max(1, ...counts);
	const r = Math.floor(P.watch / P.n) + 1, c = (P.watch % P.n) + 1;
	$("histLabel").textContent = `Digits seen in row ${r}, column ${c}`;
	const box = $("hist");
	box.innerHTML = "";
	for (let d = 1; d <= P.n; d++) {
		const col = html("div", "col");
		const track = html("div", "track"), bar = html("div");
		bar.style.height = (100 * counts[d]) / max + "%";
		bar.style.background = hue(d);
		track.appendChild(bar);
		const l = html("span"); l.innerHTML = chip(d);
		col.append(html("span", "muted", counts[d]), track, l);
		box.appendChild(col);
	}
}

// Dashed frame on the verifier's grid around the cell the histogram follows.
function drawWatch() {
	if (P.v.watch) P.v.watch.remove();
	const p = center(P.watch, P.n), c = cellSize(P.n);
	P.v.watch = svgEl("rect", { x: p.x - c / 2 + 3, y: p.y - c / 2 + 3, width: c - 6, height: c - 6, rx: 6, class: "watch" }, vSvg);
}
vSvg.addEventListener("click", (e) => {
	const t = e.target.closest("[data-cell]");
	if (!t) return;
	P.watch = +t.dataset.cell;
	drawWatch();
	renderHist();
});

// Phase 1: shuffle ---------------------------------------------------------

async function phShuffle() {
	P.round++;
	if (P.round > 1) { // clear the previous round
		await Promise.all([vSvg, pSvg].map((svg) => anim(svg, [{ opacity: 1 }, { opacity: 0 }], 300)));
	}
	resetViews();
	log(`<b>Round ${P.round}</b>`);

	const n = P.n, digits = [...Array(n).keys()].map((d) => d + 1);
	const perm = [0, ...shuffled(digits)];
	P.perm = perm;
	const permBox = $("perm");
	permBox.innerHTML = "";
	const targets = digits.map((d) => {
		const m = html("span", "map");
		m.innerHTML = `${d}→<span class="chip"></span>`;
		permBox.appendChild(m);
		return m.lastElementChild;
	});
	const show = (pm) => {
		targets.forEach((t, k) => { t.textContent = pm[k + 1]; t.style.background = tint(pm[k + 1]); });
		P.p.cells.forEach((cell, i) => setCell(cell, pm[P.secret[i]]));
	};
	// Slot-machine spin through relabelings, slowing down, then settle.
	let delay = 55;
	for (let k = 0; k < 9; k++) {
		show([0, ...shuffled(digits)]);
		await sleep(delay);
		delay *= 1.2;
	}
	show(perm);
	await Promise.all(P.p.cells.map((cell, i) => anim(cell.pop,
		[{ transform: "scale(1)" }, { transform: "scale(0.8)" }, { transform: "scale(1)" }], 320, { delay: ((i % n) + Math.floor(i / n)) * 22, easing: "ease-out" })));
	P.vals = P.secret.map((d) => perm[d]);
	$("pNote").innerHTML = "Same solution, new names for the digits.";
	log(`Prover relabels digits: ${digits.map((d) => `${d}→${chip(perm[d])}`).join(" ")}`);
}

// Phase 2: lock ------------------------------------------------------------

async function phLock() {
	const n = P.n;
	P.nonces = P.vals.map(() => randHex(16));
	P.hashes = await guard(Promise.all(P.vals.map((d, i) => sha256hex(`${d}|${P.nonces[i]}`))));
	const locks = P.hashes.map((h, i) => makeLock(P.p.lockLayer, i, h, true));
	P.p.locks = locks;
	await Promise.all(locks.map((lk, i) => {
		const delay = ((i % n) + Math.floor(i / n)) * 25;
		lk.inner.style.opacity = 0;
		return Promise.all([
			anim(lk.inner, [
				{ transform: "translateY(-60px) scale(1.5) rotate(-12deg)", opacity: 0 },
				{ transform: "translateY(4px) scale(0.95) rotate(2deg)", opacity: 1, offset: 0.65 },
				{ transform: "translateY(-2px) scale(1.02)", opacity: 1, offset: 0.82 },
				{ transform: "translateY(0) scale(1)", opacity: 1 },
			], 520, { easing: "ease-in", delay }),
			// Shackle snaps shut as the box lands.
			anim(lk.shackle, [
				{ transform: "translateY(-5px)" },
				{ transform: "translateY(-5px)", offset: 0.85 },
				{ transform: "translateY(0)" },
			], 660, { delay }),
		]);
	}));
	$("pNote").innerHTML = `${n * n} boxes locked. The prover can still see inside; nobody else can.`;
	log(`Prover commits to ${n * n} digits: <code>${P.hashes.slice(0, 4).map((h) => h.slice(0, 6)).join(" ")} …</code>`);
}

// Phase 3: send ------------------------------------------------------------

async function phSend() {
	const a = pSvg.getBoundingClientRect();
	const b = vSvg.getBoundingClientRect();
	const ghost = html("div", "ghost");
	ghost.style.width = a.width + "px";
	ghost.style.height = a.height + "px";
	drawGrid(svgEl("svg", { viewBox: `0 0 ${SIZE} ${SIZE}` }, ghost), { hashes: P.hashes });
	fx.appendChild(ghost);
	const s = b.width / a.width;
	const dx = b.left - a.left, dy = b.top - a.top;
	const T = (x, y, sc, r) => `translate(${a.left + x}px, ${a.top + y}px) rotate(${r}deg) scale(${sc})`;
	ghost.style.transformOrigin = "0 0";
	await anim(ghost, [
		{ transform: T(0, 0, 1, 0), opacity: 0 },
		{ transform: T(0, -10, 0.92, -1.5), opacity: 1, offset: 0.15 },
		{ transform: T(dx / 2, dy / 2 - 50, 0.8 * s, 2), opacity: 1, offset: 0.55 },
		{ transform: T(dx, dy, s, 0), opacity: 1 },
	], 1300, { easing: "cubic-bezier(.5,0,.3,1)" });
	P.vHashes = P.hashes.slice();
	P.v = drawGrid(vSvg, { hashes: P.vHashes });
	drawWatch();
	await anim(ghost, [{ opacity: 1 }, { opacity: 0 }], 150);
	ghost.remove();
	$("reel").innerHTML = "Locked boxes, with the public clues in the corners";
	$("vNote").innerHTML = `Received ${P.n * P.n} locked boxes and their hashes.`;
	log(`Prover → Verifier: ${P.n * P.n} locked boxes`);
}

// Phase 4: challenge ---------------------------------------------------------

async function phChallenge() {
	const m = P.hs.length;
	// The verifier picks at random, unless the "Challenge" menu forces a kind.
	const kind = $("force").value;
	const of = P.hs.map((h, j) => j).filter((j) => !kind || P.hs[j].type === kind);
	const pick = of[randInt(of.length)];
	P.forced = !!kind;
	const reel = $("reel");
	reel.innerHTML = "";
	const slot = html("span", "slot");
	reel.append("Open", slot);

	let frame = null;
	const hot = (j, cls = "hot") => {
		if (frame) frame.remove();
		frame = j < 0 ? null : drawHouse(P.v.houseLayer, P.hs[j], cls);
	};
	// Roulette: hop between random challenges, each hop a little slower, landing on `pick`.
	const delays = [];
	for (let d = 35; d < 300; d *= 1.11) delays.push(d);
	let prev = -1;
	for (let t = 0; t < delays.length; t++) {
		let j = pick;
		if (t < delays.length - 1) {
			do j = randInt(m); while (j === prev || (t === delays.length - 2 && j === pick)); // keep the landing a surprise
		}
		hot(j);
		slot.textContent = P.hs[j].label;
		slot.animate([{ transform: "translateY(-6px)", opacity: 0.3 }, { transform: "translateY(0)", opacity: 1 }], { duration: Math.min(140, delays[t]) / speed });
		prev = j;
		await sleep(delays[t]);
	}
	// Landed: blink, then mark as chosen.
	slot.classList.add("land");
	for (let i = 0; i < 3; i++) {
		hot(-1); await sleep(90);
		hot(pick); await sleep(100);
	}
	hot(pick, "chosen");
	const h = (P.chosen = P.hs[pick]);
	P.v.house = frame;

	// Send the challenge back to the prover.
	const mid = houseCenter(h), name = h.label.toLowerCase();
	const pill = html("div", "pill", `Open ${name}`);
	await fly(pill, screenPt(vSvg, mid.x, mid.y), screenPt(pSvg, mid.x, mid.y), 900, { lift: 50 });
	pill.remove();
	P.p.house = drawHouse(P.p.houseLayer, h, "chosen");
	const count = `${h.cells.length} cell${h.cells.length === 1 ? "" : "s"}`;
	$("vNote").innerHTML = `Challenge: ${name} (${count}), one of ${m} choices.`;
	$("pNote").innerHTML = `The verifier asks for ${name}.`;
	log(`Verifier → Prover: open ${name}${P.forced ? " (chosen by hand)" : ""}`);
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
	const cells = P.chosen.cells;
	const gap = Math.min(110, 900 / cells.length);
	const scale = P.n > 4 ? 0.75 : 1;
	const trips = cells.map(async (x, k) => {
		await sleep(k * gap);
		const key = keyIcon();
		const p = center(x, P.n);
		const b = screenPt(vSvg, p.x, p.y);
		await fly(key, screenPt(pSvg, p.x, p.y), b, 950, { lift: 80, spin: 360, scale });
		// Turn the key in the lock.
		await anim(key, [
			{ transform: at(b, `rotate(360deg) scale(${scale})`) },
			{ transform: at(b, `rotate(450deg) scale(${scale * 0.9})`) },
		], 240, { easing: "ease-in-out" });
		key.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 250 / speed, fill: "forwards" });
		setCell(P.v.cells[x], P.vals[x]);
		await unlock(P.v.locks[x]);
		key.remove();
		await anim(P.v.cells[x].pop, [{ transform: "scale(0.85)" }, { transform: "scale(1.15)" }, { transform: "scale(1)" }], 300, { easing: "ease-out" });
	});
	// The prover opens its own copies too, so both sides match.
	const own = cells.map(async (x, k) => { await sleep(k * gap); await unlock(P.p.locks[x]); });
	await Promise.all([...trips, ...own]);
	const rest = P.n * P.n - cells.length;
	$("pNote").innerHTML = `Sent ${cells.length} key${cells.length === 1 ? "" : "s"}. The other ${rest} boxes stay locked.`;
	log(`Prover → Verifier: ${cells.length} key${cells.length === 1 ? "" : "s"}, opening to ${cells.map((x) => (P.chosen.type === "clues" ? `${P.clue[x]}→` : "") + chip(P.vals[x])).join(" ")}`);
}

// Phase 6: check -------------------------------------------------------------

async function phCheck() {
	const h = P.chosen, n = P.n, isClues = h.type === "clues";
	const note = $("vNote");
	note.innerHTML = "";
	const line = html("span", "line");
	const slots = html("div", "slots");
	note.append(line, slots);

	// One slot per digit (or per printed clue digit), filled as cells are checked.
	const keys = isClues ? [...new Set(h.cells.map((i) => P.clue[i]))].sort((a, b) => a - b) : [...Array(n).keys()].map((d) => d + 1);
	const slotOf = new Map(keys.map((d) => {
		const s = html("span", "s", isClues ? `${d}→` : d);
		slots.appendChild(s);
		return [d, { el: s, vals: [] }];
	}));
	let hashesOk = true;
	const pause = Math.min(170, 1500 / h.cells.length);
	for (let k = 0; k < h.cells.length; k++) {
		const i = h.cells[k], d = P.vals[i];
		const hash = await guard(sha256hex(`${d}|${P.nonces[i]}`));
		const ok = hash === P.vHashes[i];
		hashesOk = hashesOk && ok;
		line.innerHTML = `H(${d} | ${P.nonces[i].slice(0, 6)}…) = ${hash.slice(0, 6)} <span class="${ok ? "ok" : "warn"}">${ok ? "✓" : "✗"} ${k + 1} of ${h.cells.length}</span>`;
		const s = slotOf.get(isClues ? P.clue[i] : d);
		if (!isClues || !s.vals.includes(d)) s.vals.push(d);
		s.el.className = "s full" + (s.vals.length > 1 ? " dup" : "");
		if (isClues) s.el.innerHTML = `${P.clue[i]}→${s.vals.map(chip).join("")}`;
		else { s.el.style.background = tint(d); s.el.textContent = s.vals.length > 1 ? `${d} ×${s.vals.length}` : d; }
		s.el.animate([{ transform: "scale(1.25)" }, { transform: "scale(1)" }], { duration: 160 / speed });
		P.seen[i][d]++;
		await sleep(pause);
	}
	const bad = badCells(h, P.vals, P.clue);
	if (!isClues) for (const s of slotOf.values()) if (!s.vals.length) s.el.classList.add("miss");
	if (isClues) { // two printed digits that opened to the same one
		for (const s of slotOf.values())
			for (const t of slotOf.values())
				if (s !== t && s.vals.some((d) => t.vals.includes(d))) s.el.classList.add("dup");
	}
	const pass = hashesOk && !bad.size;
	for (const view of [P.v, P.p]) {
		view.house.remove();
		view.house = drawHouse(view.houseLayer, h, pass ? "pass" : "fail");
		const c = cellSize(n);
		for (const i of bad) svgEl("rect", { x: -c / 2 + 8, y: -c / 2 + 8, width: c - 16, height: c - 16, rx: 5, class: "badmark" }, view.cells[i].pop);
	}
	line.innerHTML = hashesOk ? `<span class="ok">✓ All ${h.cells.length} hashes match their boxes</span>` : `<span class="warn">✗ A hash doesn't match its box</span>`;

	const verdict = html("span", "verdict " + (pass ? "ok" : "warn"));
	verdict.textContent = pass
		? (isClues ? "The clues match, relabeled. Accept." : `${h.label}: 1 to ${n}, once each. Accept.`)
		: (isClues ? "The clues don't match. The prover is caught!" : `${h.label} repeats a digit. The prover is caught!`);
	$("reel").innerHTML = "";
	$("reel").appendChild(verdict);
	await anim(verdict, [{ transform: "scale(0.6)", opacity: 0 }, { transform: "scale(1.1)", opacity: 1, offset: 0.7 }, { transform: "scale(1)", opacity: 1 }], 380);

	if (pass) P.stats.accepted++; else P.stats.rejected++;
	if (pass && P.forced) P.stats.forced++;
	renderStats();
	log(pass ? `Verifier: hashes match, ${isClues ? "clues are a relabeling" : "every digit appears once"}. <b>Accept.</b>` : `Verifier: <b style="color:var(--bad)">reject</b>, the prover is caught.`);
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
load(...PRESETS.classic());
setHint(HINTS.solution);
