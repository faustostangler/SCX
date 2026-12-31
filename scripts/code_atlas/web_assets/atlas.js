/* SCX Interactive 4-Axis Blueprint Code Atlas Cockpit
 * Powered by locally inlined Cytoscape.js, ELK.js (cytoscape-elk), and D3.js.
 * 100% offline, zero external CDN requests, safe DOM construction.
 */
(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const cyLib = typeof window.cytoscape === "function" ? window.cytoscape : null;
  const d3Lib = typeof window.d3 === "object" && window.d3 !== null ? window.d3 : null;
  let elkAvailable = false;

  if (cyLib && typeof window.cytoscapeElk === "function") {
    try {
      cyLib.use(window.cytoscapeElk);
      elkAvailable = true;
    } catch (err) {
      console.warn("cytoscape-elk registration failed, using fallback layout:", err);
    }
  }

  let cyInstance = null;
  let graphRenderGen = 0;
  let activeLayout = null;

  function normCtx(value) {
    return String(value || "").replace(/^ctx:/, "");
  }

  // ── Safe DOM helpers ────────────────────────────────────────────────────────
  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (v === null || v === undefined || v === false) continue;
        if (k === "className") node.className = String(v);
        else if (k === "text") node.textContent = String(v);
        else if (k.startsWith("on") && typeof v === "function") {
          node.addEventListener(k.slice(2).toLowerCase(), v);
        } else if (v === true) {
          node.setAttribute(k, "");
        } else {
          node.setAttribute(k, String(v));
        }
      }
    }
    for (const c of children) {
      if (c === null || c === undefined || c === false) continue;
      if (Array.isArray(c)) {
        for (const sub of c) {
          if (sub) node.appendChild(typeof sub === "string" ? document.createTextNode(sub) : sub);
        }
      } else {
        node.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
      }
    }
    return node;
  }

  function svgEl(tag, attrs, ...children) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (v === null || v === undefined || v === false) continue;
        node.setAttribute(k, String(v));
      }
    }
    for (const c of children) {
      if (c === null || c === undefined || c === false) continue;
      node.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
    }
    return node;
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function announce(msg) {
    const region = document.getElementById("live-status");
    if (region) region.textContent = msg;
  }

  function clamp(val, lo, hi) {
    return Math.max(lo, Math.min(hi, val));
  }

  function trunc(str, max) {
    const s = String(str || "");
    return s.length > max ? s.slice(0, max - 1) + "…" : s;
  }

  // ── Load embedded payload ───────────────────────────────────────────────────
  const dataNode = document.getElementById("atlas-data");
  let payload = { repo_name: "SCX", repo_root: "", commits: [], lineage: {} };
  try {
    payload = JSON.parse(dataNode ? dataNode.textContent || "{}" : "{}");
  } catch (err) {
    console.error("Failed to parse embedded atlas JSON:", err);
  }

  const commits = Array.isArray(payload.commits) ? payload.commits : [];
  const lineageMap = payload.lineage && typeof payload.lineage === "object" ? payload.lineage : {};
  const repoRoot = String(payload.repo_root || "");

  // ── Semantic Blueprint Palette ──────────────────────────────────────────────
  const PALETTE = {
    hero: { fill: "#1e293b", stroke: "#0f172a", text: "#ffffff", style: "solid" },
    amber: { fill: "#fef3c7", stroke: "#f59e0b", text: "#451a03", style: "solid" },
    purple: { fill: "#f3e8ff", stroke: "#a855f7", text: "#3b0764", style: "solid" },
    blue: { fill: "#e0f2fe", stroke: "#3b82f6", text: "#0f172a", style: "solid" },
    green: { fill: "#dcfce7", stroke: "#22c55e", text: "#14532d", style: "solid" },
    teal: { fill: "#ccfbf1", stroke: "#14b8a6", text: "#134e4a", style: "solid" },
    rose: { fill: "#ffe4e6", stroke: "#f43f5e", text: "#881337", style: "solid" },
    slate: { fill: "#f8fafc", stroke: "#94a3b8", text: "#475569", style: "dashed" },
  };

  function zoneColor(zone, kind) {
    const z = String(zone || "").toLowerCase();
    if (z.includes("kernel") || z.includes("shared") || z.includes("core")) return PALETTE.amber;
    if (z.includes("contract") || z.includes("meta") || z.includes("port") || z.includes("schema")) return PALETTE.purple;
    if (z.includes("export") || z.includes("adapter") || z.includes("output") || z.includes("infra")) return PALETTE.teal;
    if (z.includes("runtime") || z.includes("service") || z.includes("engine") || z.includes("layer")) return PALETTE.blue;
    if (z.includes("test") || z.includes("domain")) return PALETTE.green;
    if (z.includes("stub")) return PALETTE.slate;
    if (kind === "class") return PALETTE.purple;
    if (kind === "method" || kind === "function") return PALETTE.blue;
    return PALETTE.blue;
  }

  function heatColor(score, maxScore) {
    const ratio = maxScore > 0 ? clamp(score / maxScore, 0, 1) : 0;
    if (ratio < 0.25) return { fill: "#dbeafe", stroke: "#3b82f6", text: "#1e3a8a", style: "solid" };
    if (ratio < 0.55) return { fill: "#fef3c7", stroke: "#f59e0b", text: "#451a03", style: "solid" };
    if (ratio < 0.8) return { fill: "#fed7aa", stroke: "#ea580c", text: "#7c2d12", style: "solid" };
    return { fill: "#ffe4e6", stroke: "#e11d48", text: "#881337", style: "solid" };
  }

  function qualityColor(mod) {
    const tests = Array.isArray(mod.mapped_tests) ? mod.mapped_tests.length : 0;
    const doc = Number(mod.docstring_coverage || 0);
    if (!mod.is_populated) return PALETTE.slate;
    if (tests > 0 && doc >= 0.7) return PALETTE.green;
    if (tests > 0 || doc >= 0.4) return PALETTE.amber;
    return PALETTE.rose;
  }

  // ── Global 4-Axis State ─────────────────────────────────────────────────────
  const state = {
    commitIndex: Math.max(0, commits.length - 1),
    mode: "snapshot", // "snapshot" | "diff"
    baseIndex: Math.max(0, commits.length - 2),
    targetIndex: Math.max(0, commits.length - 1),
    playing: false,
    playTimer: null,

    activeTab: "panel-graph",

    // Axis Z (Semantic Zoom)
    zoomLevel: 0, // 0: Contexts, 1: Modules, 2: Classes, 3: Call Graph
    showStubs: true,
    scope: { context: null, module: null, cls: null },

    // Axis L (Analytical Lens)
    lens: "architecture", // architecture | diff | hotspots | quality | adr
    adrRef: "",

    // Axis F (Focus & Blast Radius)
    selected: null,
    blastRadius: false,
    inspectorOpen: true,

    // Tab-specific state
    treemapMetric: "loc",
    treemapScope: { context: null, module: null },
    dsmScope: "contexts",
    treeFilter: "",
    treeExpanded: new Set(),
    lineageFilter: "",
    lineageState: "all",
    searchActiveIdx: 0,
    diffCache: null,
    diffCacheKey: "",
  };

  function getActiveCommit() {
    if (!commits.length) return null;
    const idx = state.mode === "diff" ? state.targetIndex : state.commitIndex;
    return commits[clamp(idx, 0, commits.length - 1)] || null;
  }

  function getBaseCommit() {
    if (!commits.length) return null;
    if (state.mode === "diff") return commits[clamp(state.baseIndex, 0, commits.length - 1)] || null;
    if (state.commitIndex > 0) return commits[state.commitIndex - 1] || null;
    return null;
  }

  // ── Client-Side Live Diff Engine (A <-> B) ──────────────────────────────────
  function computeDiff(base, target) {
    const key = `${base ? base.index : "none"}::${target ? target.index : "none"}`;
    if (state.diffCacheKey === key && state.diffCache) return state.diffCache;

    const moduleStatus = new Map();
    const symbolStatus = new Map();
    const addedModuleEdges = new Set();
    const addedContextEdges = new Set();
    const contextStatus = new Map();

    const baseMods = new Map(((base && base.modules) || []).map((m) => [m.id, m]));
    const targetMods = new Map(((target && target.modules) || []).map((m) => [m.id, m]));

    let added = 0;
    let modified = 0;
    let removed = 0;

    for (const [id, tm] of targetMods.entries()) {
      const bm = baseMods.get(id);
      if (!bm) {
        moduleStatus.set(id, "added");
        added += 1;
      } else if (
        bm.loc !== tm.loc ||
        bm.complexity_sum !== tm.complexity_sum ||
        (bm.classes || []).length !== (tm.classes || []).length ||
        (bm.functions || []).length !== (tm.functions || []).length
      ) {
        moduleStatus.set(id, "modified");
        modified += 1;
      } else {
        moduleStatus.set(id, "unchanged");
      }

      const bSyms = collectModuleSymbols(bm);
      const tSyms = collectModuleSymbols(tm);
      for (const [sid, tsig] of tSyms.entries()) {
        if (!bSyms.has(sid)) symbolStatus.set(sid, "added");
        else if (bSyms.get(sid) !== tsig) symbolStatus.set(sid, "modified");
      }
      for (const sid of bSyms.keys()) {
        if (!tSyms.has(sid)) symbolStatus.set(sid, "removed");
      }
    }

    for (const id of baseMods.keys()) {
      if (!targetMods.has(id)) {
        moduleStatus.set(id, "removed");
        removed += 1;
      }
    }

    for (const tm of (target && target.modules) || []) {
      const st = moduleStatus.get(tm.id);
      const ck = normCtx(tm.context);
      const prev = contextStatus.get(ck) || "unchanged";
      if (st === "added" && prev === "unchanged") contextStatus.set(ck, "added");
      else if (st === "modified" || (st === "added" && prev === "modified")) contextStatus.set(ck, "modified");
      else if (!contextStatus.has(ck)) contextStatus.set(ck, "unchanged");
    }

    const edgeKey = (e) => `${e.source || e[0]}->${e.target || e[1]}`;
    const bModEdges = new Set((((base && base.edges) || {}).module_deps || []).map(edgeKey));
    for (const e of (((target && target.edges) || {}).module_deps || [])) {
      const k = edgeKey(e);
      if (!bModEdges.has(k)) addedModuleEdges.add(k);
    }
    const bCtxEdges = new Set((((base && base.edges) || {}).context_deps || []).map(edgeKey));
    for (const e of (((target && target.edges) || {}).context_deps || [])) {
      const k = edgeKey(e);
      if (!bCtxEdges.has(k)) addedContextEdges.add(k);
    }

    const result = {
      moduleStatus,
      contextStatus,
      symbolStatus,
      addedModuleEdges,
      addedContextEdges,
      counts: { added, modified, removed },
    };
    state.diffCacheKey = key;
    state.diffCache = result;
    return result;
  }

  function collectModuleSymbols(mod) {
    const map = new Map();
    if (!mod) return map;
    for (const cls of mod.classes || []) {
      map.set(cls.id, `${cls.name}:${(cls.fields || []).length}:${(cls.methods || []).length}:${(cls.bases || []).join(",")}`);
      for (const m of cls.methods || []) {
        map.set(m.id, `${m.signature || ""}|${m.snippet || ""}`);
      }
    }
    for (const fn of mod.functions || []) {
      map.set(fn.id, `${fn.signature || ""}|${fn.snippet || ""}`);
    }
    return map;
  }

  function lensStyle(entity, kind, commit, diff) {
    const lens = state.lens;
    if (lens === "diff") {
      let st = "unchanged";
      if (kind === "context") st = diff.contextStatus.get(normCtx(entity.id)) || "unchanged";
      else if (kind === "module") st = diff.moduleStatus.get(entity.id) || "unchanged";
      else st = diff.symbolStatus.get(entity.id) || "unchanged";
      if (st === "added") return PALETTE.green;
      if (st === "modified") return PALETTE.amber;
      if (st === "removed") return PALETTE.rose;
      return PALETTE.slate;
    }
    if (lens === "hotspots") {
      const mods = (commit && commit.modules) || [];
      let maxHeat = 1;
      for (const m of mods) maxHeat = Math.max(maxHeat, (m.churn || 0) * (m.complexity_max || 1));
      if (kind === "context") {
        const score = ((entity.churn || 0) * (entity.complexity_sum || 1)) / Math.max(1, entity.files || 1);
        return heatColor(score, maxHeat);
      }
      if (kind === "module") return heatColor((entity.churn || 0) * (entity.complexity_max || 1), maxHeat);
      return heatColor(entity.complexity || entity.churn || 1, 15);
    }
    if (lens === "quality") {
      if (kind === "module") return qualityColor(entity);
      if (kind === "context") {
        const ratio = entity.files ? (entity.populated_files || 0) / entity.files : 0;
        if ((entity.test_count || 0) > 0 && ratio >= 0.6) return PALETTE.green;
        if ((entity.test_count || 0) > 0 || ratio >= 0.3) return PALETTE.amber;
        return PALETTE.rose;
      }
      return entity.doc_summary ? PALETTE.green : PALETTE.amber;
    }
    if (lens === "adr" && state.adrRef) {
      const refs = Array.isArray(entity.refs) ? entity.refs : [];
      if (refs.includes(state.adrRef)) return PALETTE.hero;
      return { fill: "#f8fafc", stroke: "#cbd5e1", text: "#94a3b8", style: "dashed" };
    }
    if (kind === "module" && !entity.is_populated) return PALETTE.slate;
    return zoneColor(entity.zone || entity.layer || "", kind);
  }

  // ── Initialization & Controls ───────────────────────────────────────────────
  function initUI() {
    document.getElementById("atlas-title").textContent = `${payload.repo_name || "SCX"} Code Atlas`;

    const slider = document.getElementById("time-slider");
    slider.min = "0";
    slider.max = String(Math.max(0, commits.length - 1));
    slider.value = String(state.commitIndex);
    syncSliderProgress(slider);

    const baseSel = document.getElementById("diff-base-select");
    const targetSel = document.getElementById("diff-target-select");
    clear(baseSel);
    clear(targetSel);
    for (const c of commits) {
      const label = `#${c.index} ${c.short_sha} — ${trunc(c.subject, 36)}`;
      baseSel.appendChild(el("option", { value: String(c.index), text: label }));
      targetSel.appendChild(el("option", { value: String(c.index), text: label }));
    }
    baseSel.value = String(state.baseIndex);
    targetSel.value = String(state.targetIndex);

    slider.addEventListener("input", () => {
      state.commitIndex = Number(slider.value);
      if (state.mode === "diff") {
        state.targetIndex = state.commitIndex;
        targetSel.value = String(state.targetIndex);
      }
      syncSliderProgress(slider);
      state.diffCache = null;
      renderAll();
    });

    document.getElementById("btn-prev-commit").addEventListener("click", () => stepCommit(-1));
    document.getElementById("btn-next-commit").addEventListener("click", () => stepCommit(1));
    document.getElementById("btn-play-toggle").addEventListener("click", togglePlay);
    document.getElementById("mode-snapshot").addEventListener("click", () => setMode("snapshot"));
    document.getElementById("mode-diff").addEventListener("click", () => setMode("diff"));

    baseSel.addEventListener("change", () => {
      state.baseIndex = Number(baseSel.value);
      state.diffCache = null;
      renderAll();
    });
    targetSel.addEventListener("change", () => {
      state.targetIndex = Number(targetSel.value);
      state.commitIndex = state.targetIndex;
      slider.value = String(state.commitIndex);
      syncSliderProgress(slider);
      state.diffCache = null;
      renderAll();
    });

    const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
    tabs.forEach((tab, idx) => {
      tab.addEventListener("click", () => activateTab(tab));
      tab.addEventListener("keydown", (e) => {
        let next = -1;
        if (e.key === "ArrowRight") next = (idx + 1) % tabs.length;
        else if (e.key === "ArrowLeft") next = (idx - 1 + tabs.length) % tabs.length;
        else if (e.key === "Home") next = 0;
        else if (e.key === "End") next = tabs.length - 1;
        if (next >= 0) {
          e.preventDefault();
          tabs[next].focus();
          activateTab(tabs[next]);
        }
      });
    });

    const lensSel = document.getElementById("lens-select");
    const adrSel = document.getElementById("adr-select");
    lensSel.addEventListener("change", () => {
      state.lens = lensSel.value;
      const showAdr = state.lens === "adr";
      adrSel.hidden = !showAdr;
      document.getElementById("adr-select-label").hidden = !showAdr;
      if (showAdr) populateAdrSelect();
      renderAll();
    });
    adrSel.addEventListener("change", () => {
      state.adrRef = adrSel.value;
      renderAll();
    });

    document.querySelectorAll(".zoom-btn").forEach((btn) => {
      btn.addEventListener("click", () => setSemanticZoom(Number(btn.dataset.zoom)));
    });
    const stubChk = document.getElementById("chk-show-stubs");
    stubChk.checked = state.zoomLevel === 0;
    state.showStubs = stubChk.checked;
    stubChk.addEventListener("change", () => {
      state.showStubs = stubChk.checked;
      renderBlueprintGraph();
    });

    document.getElementById("btn-zoom-in").addEventListener("click", () => zoomGraphBy(1.2));
    document.getElementById("btn-zoom-out").addEventListener("click", () => zoomGraphBy(1 / 1.2));
    document.getElementById("btn-zoom-fit").addEventListener("click", fitGraph);

    document.querySelectorAll(".tm-metric-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.treemapMetric = btn.dataset.metric;
        document.querySelectorAll(".tm-metric-btn").forEach((b) => {
          b.setAttribute("aria-pressed", String(b === btn));
        });
        renderTreemap();
      });
    });

    document.querySelectorAll(".dsm-scope-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.dsmScope = btn.dataset.scope;
        document.querySelectorAll(".dsm-scope-btn").forEach((b) => {
          b.setAttribute("aria-pressed", String(b === btn));
        });
        renderDSM();
      });
    });

    document.getElementById("tree-filter").addEventListener("input", (e) => {
      state.treeFilter = e.target.value.trim().toLowerCase();
      renderTree();
    });
    document.getElementById("btn-tree-expand").addEventListener("click", () => {
      const c = getActiveCommit();
      if (!c) return;
      for (const ctx of c.contexts || []) state.treeExpanded.add(`ctx:${ctx.id}`);
      for (const mod of c.modules || []) state.treeExpanded.add(`mod:${mod.id}`);
      renderTree();
    });
    document.getElementById("btn-tree-collapse").addEventListener("click", () => {
      state.treeExpanded.clear();
      renderTree();
    });

    document.getElementById("lineage-filter").addEventListener("input", (e) => {
      state.lineageFilter = e.target.value.trim().toLowerCase();
      renderLineageTable();
    });
    document.getElementById("lineage-state-filter").addEventListener("change", (e) => {
      state.lineageState = e.target.value;
      renderLineageTable();
    });

    document.getElementById("btn-toggle-inspector").addEventListener("click", () => toggleInspector());
    document.getElementById("btn-close-inspector").addEventListener("click", () => toggleInspector(false));

    document.getElementById("btn-export-svg").addEventListener("click", exportCurrentSVG);
    document.getElementById("btn-export-png").addEventListener("click", exportCurrentPNG);

    initSearchDialog();

    document.addEventListener("keydown", (e) => {
      const tag = (e.target && e.target.tagName) || "";
      const inInput = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        openSearchDialog();
      } else if (!inInput && e.key === "/") {
        e.preventDefault();
        openSearchDialog();
      } else if (!inInput && e.key === "ArrowLeft" && !e.altKey && !e.metaKey) {
        if (document.activeElement && document.activeElement.getAttribute("role") === "tab") return;
        stepCommit(-1);
      } else if (!inInput && e.key === "ArrowRight" && !e.altKey && !e.metaKey) {
        if (document.activeElement && document.activeElement.getAttribute("role") === "tab") return;
        stepCommit(1);
      }
    });

    renderAll();
  }

  function syncSliderProgress(slider) {
    slider.style.setProperty("--attr-min", slider.min || "0");
    slider.style.setProperty("--attr-max", slider.max || "1");
    slider.style.setProperty("--control-value", slider.value || "0");
    const c = getActiveCommit();
    if (c) {
      slider.setAttribute("aria-valuetext", `Commit ${c.index + 1} of ${commits.length}: ${c.short_sha} ${c.subject}`);
    }
  }

  function stepCommit(delta) {
    if (!commits.length) return;
    const next = clamp(state.commitIndex + delta, 0, commits.length - 1);
    if (next === state.commitIndex) return;
    state.commitIndex = next;
    const slider = document.getElementById("time-slider");
    slider.value = String(next);
    syncSliderProgress(slider);
    if (state.mode === "diff") {
      state.targetIndex = next;
      document.getElementById("diff-target-select").value = String(next);
    }
    state.diffCache = null;
    renderAll();
  }

  function togglePlay() {
    const btn = document.getElementById("btn-play-toggle");
    if (state.playing) {
      state.playing = false;
      clearInterval(state.playTimer);
      state.playTimer = null;
      btn.textContent = "▶";
      btn.setAttribute("aria-pressed", "false");
      btn.setAttribute("aria-label", "Play commit evolution");
      return;
    }
    if (commits.length < 2) return;
    state.playing = true;
    btn.textContent = "❚❚";
    btn.setAttribute("aria-pressed", "true");
    btn.setAttribute("aria-label", "Pause commit evolution");
    if (state.commitIndex >= commits.length - 1) state.commitIndex = -1;
    state.playTimer = setInterval(() => {
      if (state.commitIndex >= commits.length - 1) {
        togglePlay();
        return;
      }
      stepCommit(1);
    }, 1200);
  }

  function setMode(mode) {
    state.mode = mode;
    document.getElementById("mode-snapshot").setAttribute("aria-pressed", String(mode === "snapshot"));
    document.getElementById("mode-diff").setAttribute("aria-pressed", String(mode === "diff"));
    document.getElementById("diff-pickers").hidden = mode !== "diff";
    if (mode === "diff" && state.lens === "architecture") {
      state.lens = "diff";
      document.getElementById("lens-select").value = "diff";
    }
    state.diffCache = null;
    renderAll();
  }

  function activateTab(tab) {
    const tabs = Array.from(document.querySelectorAll('[role="tab"]'));
    tabs.forEach((t) => {
      const selected = t === tab;
      t.setAttribute("aria-selected", String(selected));
      t.setAttribute("tabindex", selected ? "0" : "-1");
      const panel = document.getElementById(t.dataset.panel);
      if (panel) panel.hidden = !selected;
    });
    state.activeTab = tab.dataset.panel;
    renderActivePanel();
  }

  function setSemanticZoom(z) {
    state.zoomLevel = clamp(z, 0, 3);
    document.querySelectorAll(".zoom-btn").forEach((btn) => {
      btn.setAttribute("aria-pressed", String(Number(btn.dataset.zoom) === state.zoomLevel));
    });
    const stubChk = document.getElementById("chk-show-stubs");
    state.showStubs = state.zoomLevel === 0;
    stubChk.checked = state.showStubs;
    renderBlueprintGraph();
  }

  function toggleInspector(force) {
    state.inspectorOpen = typeof force === "boolean" ? force : !state.inspectorOpen;
    const panel = document.getElementById("inspector");
    panel.classList.toggle("is-collapsed", !state.inspectorOpen);
    document.getElementById("btn-toggle-inspector").setAttribute("aria-expanded", String(state.inspectorOpen));
    if (cyInstance) setTimeout(() => cyInstance.resize(), 60);
  }

  function populateAdrSelect() {
    const c = getActiveCommit();
    const sel = document.getElementById("adr-select");
    const refs = new Set();
    if (c) {
      for (const r of c.adrs || []) refs.add(r);
      for (const r of c.specs || []) refs.add(r);
      for (const m of c.modules || []) for (const r of m.refs || []) refs.add(r);
      for (const ctx of c.contexts || []) for (const r of ctx.refs || []) refs.add(r);
    }
    const sorted = Array.from(refs).sort();
    clear(sel);
    if (!sorted.length) {
      sel.appendChild(el("option", { value: "", text: "No ADR/SPEC refs" }));
      state.adrRef = "";
      return;
    }
    for (const r of sorted) sel.appendChild(el("option", { value: r, text: r }));
    if (!state.adrRef || !refs.has(state.adrRef)) state.adrRef = sorted[0];
    sel.value = state.adrRef;
  }

  // ── Master Render Dispatcher ────────────────────────────────────────────────
  function renderAll() {
    renderTimeBar();
    if (state.lens === "adr") populateAdrSelect();
    renderActivePanel();
    renderInspector();
  }

  function renderActivePanel() {
    if (state.activeTab === "panel-graph") renderBlueprintGraph();
    else if (state.activeTab === "panel-treemap") renderTreemap();
    else if (state.activeTab === "panel-dsm") renderDSM();
    else if (state.activeTab === "panel-tree") renderTree();
    else if (state.activeTab === "panel-analytics") renderAnalytics();
  }

  function renderTimeBar() {
    const c = getActiveCommit();
    const diff = computeDiff(getBaseCommit(), c);
    document.getElementById("btn-prev-commit").disabled = state.commitIndex <= 0;
    document.getElementById("btn-next-commit").disabled = state.commitIndex >= commits.length - 1;
    if (!c) {
      document.getElementById("commit-subject").textContent = "No commits loaded.";
      return;
    }
    document.getElementById("commit-index-badge").textContent = `${c.index + 1} / ${commits.length}`;
    document.getElementById("commit-ts").textContent = c.file_ts || c.iso_date || "";
    document.getElementById("commit-sha").textContent = c.short_sha || (c.sha || "").slice(0, 7);
    document.getElementById("commit-subject").textContent = c.subject || "";

    const refsBox = document.getElementById("commit-refs");
    clear(refsBox);
    for (const r of (c.refs || []).slice(0, 4)) {
      refsBox.appendChild(el("span", { className: "pill pill-purple", text: r }));
    }
    const m = c.metrics || {};
    document.getElementById("commit-delta").textContent =
      `+${m.added || 0}/~${m.modified || 0}/-${m.removed || 0} · ${m.total_symbols || 0} sym · ${m.total_tests || 0} tests`;
    if (state.mode === "diff") {
      document.getElementById("diff-summary-badge").textContent =
        `+${diff.counts.added} / ~${diff.counts.modified} / -${diff.counts.removed}`;
    }
  }

  function selectEntity(entity) {
    state.selected = entity;
    if (!state.inspectorOpen) toggleInspector(true);
    renderInspector();
    if (state.activeTab === "panel-graph") applyBlastRadiusToCy();
    if (state.activeTab === "panel-tree") renderTree();
    announce(`Selected ${entity.kind} ${entity.name}`);
  }

  // ── Tab 1: Blueprint Graph (Cytoscape.js + ELK.js) ──────────────────────────
  function renderGraphBreadcrumb() {
    const bc = document.getElementById("graph-breadcrumb");
    clear(bc);
    const items = [
      { label: "All", onClick: () => { state.scope = { context: null, module: null, cls: null }; setSemanticZoom(0); } },
    ];
    if (state.scope.context) {
      items.push({ label: state.scope.context, onClick: () => { state.scope.module = null; state.scope.cls = null; setSemanticZoom(1); } });
    }
    if (state.scope.module) {
      items.push({ label: state.scope.module.split(".").pop(), onClick: () => { state.scope.cls = null; setSemanticZoom(2); } });
    }
    if (state.scope.cls) {
      items.push({ label: state.scope.cls, onClick: () => setSemanticZoom(3) });
    }
    items.forEach((item, i) => {
      if (i > 0) bc.appendChild(el("span", { className: "crumb-sep", text: "›" }));
      bc.appendChild(el("button", {
        type: "button",
        className: "crumb-btn",
        "aria-current": i === items.length - 1 ? "location" : null,
        text: item.label,
        onClick: item.onClick,
      }));
    });
  }

  function buildCytoscapeElements(commit, diff) {
    const elements = [];
    const nodeIds = new Set();
    const parentsAdded = new Set();

    const addParent = (id, label) => {
      if (parentsAdded.has(id)) return;
      parentsAdded.add(id);
      elements.push({ group: "nodes", data: { id, label: label.toUpperCase(), isGroup: true } });
    };

    const addNode = (id, parent, label, width, height, style, entity) => {
      nodeIds.add(id);
      elements.push({
        group: "nodes",
        data: {
          id,
          parent: parent || undefined,
          label,
          w: width,
          h: height,
          fill: style.fill,
          stroke: style.stroke,
          textColor: style.text,
          borderStyle: style.style || "solid",
          entity,
        },
      });
    };

    if (state.zoomLevel === 0) {
      const ctxs = (commit.contexts || []).filter((c) => state.showStubs || (c.populated_files || 0) > 0);
      for (const c of ctxs) {
        const pid = `zone:${c.zone || "Architecture"}`;
        addParent(pid, c.zone || "Architecture");
        const label = `${c.name || c.id}\n${c.populated_files || 0}/${c.files || 0} files · ${c.loc || 0} LOC`;
        addNode(c.id, pid, label, 210, 62, lensStyle(c, "context", commit, diff), {
          kind: "context", id: c.id, name: c.name || c.id, context: c.id, data: c,
        });
      }
      for (const e of ((commit.edges && commit.edges.context_deps) || [])) {
        const s = e.source || e[0];
        const t = e.target || e[1];
        if (!nodeIds.has(s) || !nodeIds.has(t) || s === t) continue;
        const added = diff.addedContextEdges.has(`${s}->${t}`);
        elements.push({
          group: "edges",
          data: {
            id: `e:${s}->${t}`,
            source: s,
            target: t,
            label: e.label || (e.weight ? `${e.weight} imports` : ""),
            color: added ? "#22c55e" : "#64748b",
            edgeStyle: "solid",
          },
        });
      }
    } else if (state.zoomLevel === 1) {
      let mods = (commit.modules || []).filter((m) => state.showStubs || m.is_populated);
      if (state.scope.context) mods = mods.filter((m) => normCtx(m.context) === normCtx(state.scope.context));
      for (const m of mods) {
        const pid = `ctx:${m.context || "root"}`;
        addParent(pid, m.context || "root");
        const label = `${m.short_name || m.module_name}\n${m.loc || 0} LOC · CC ${m.complexity_max || 0}`;
        addNode(m.id, pid, label, 195, 58, lensStyle(m, "module", commit, diff), {
          kind: "module", id: m.id, name: m.short_name || m.module_name, module: m.id, context: m.context, data: m,
        });
      }
      for (const e of ((commit.edges && commit.edges.module_deps) || [])) {
        const s = e.source || e[0];
        const t = e.target || e[1];
        if (!nodeIds.has(s) || !nodeIds.has(t) || s === t) continue;
        const added = diff.addedModuleEdges.has(`${s}->${t}`);
        elements.push({
          group: "edges",
          data: {
            id: `e:${s}->${t}`,
            source: s,
            target: t,
            label: e.label || "",
            color: added ? "#22c55e" : "#64748b",
            edgeStyle: "solid",
          },
        });
      }
    } else if (state.zoomLevel === 2) {
      let mods = (commit.modules || []).filter((m) => state.showStubs || m.is_populated);
      if (state.scope.module) mods = mods.filter((m) => m.id === state.scope.module);
      else if (state.scope.context) mods = mods.filter((m) => normCtx(m.context) === normCtx(state.scope.context));
      for (const m of mods) {
        if (!(m.classes || []).length) continue;
        const pid = `mod:${m.id}`;
        addParent(pid, m.short_name || m.module_name);
        for (const cls of m.classes || []) {
          const label = `${cls.name}\n${cls.kind || "class"} · ${(cls.fields || []).length}f/${(cls.methods || []).length}m`;
          addNode(cls.id, pid, label, 200, 58, lensStyle(cls, "class", commit, diff), {
            kind: "class", id: cls.id, name: cls.name, module: m.id, context: m.context, data: cls,
          });
        }
      }
      for (const e of ((commit.edges && commit.edges.class_relations) || [])) {
        if (!nodeIds.has(e.source) || !nodeIds.has(e.target) || e.source === e.target) continue;
        elements.push({
          group: "edges",
          data: {
            id: `cr:${e.source}->${e.target}:${e.kind || ""}`,
            source: e.source,
            target: e.target,
            label: e.label || e.kind || "",
            color: e.kind === "inherits" ? "#a855f7" : "#64748b",
            edgeStyle: e.kind === "inherits" ? "solid" : "dashed",
          },
        });
      }
    } else {
      let mods = (commit.modules || []).filter((m) => state.showStubs || m.is_populated);
      if (state.scope.module) mods = mods.filter((m) => m.id === state.scope.module);
      else if (state.scope.context) mods = mods.filter((m) => normCtx(m.context) === normCtx(state.scope.context));
      let count = 0;
      for (const m of mods) {
        for (const cls of m.classes || []) {
          if (state.scope.cls && cls.name !== state.scope.cls) continue;
          for (const meth of cls.methods || []) {
            if (count++ >= 64) break;
            const label = `${cls.name}.${meth.name}\nCC ${meth.complexity || 1} · L${meth.lineno || 0}`;
            addNode(meth.id, null, label, 210, 54, lensStyle(meth, "method", commit, diff), {
              kind: "method", id: meth.id, name: meth.name, module: m.id, context: m.context, data: meth,
            });
          }
        }
        if (!state.scope.cls) {
          for (const fn of m.functions || []) {
            if (count++ >= 64) break;
            const label = `${fn.name}()\nCC ${fn.complexity || 1} · L${fn.lineno || 0}`;
            addNode(fn.id, null, label, 200, 54, lensStyle(fn, "function", commit, diff), {
              kind: "function", id: fn.id, name: fn.name, module: m.id, context: m.context, data: fn,
            });
          }
        }
      }
      for (const e of ((commit.edges && commit.edges.call_edges) || [])) {
        const s = e.source || e[0];
        const t = e.target || e[1];
        if (!nodeIds.has(s) || !nodeIds.has(t) || s === t) continue;
        elements.push({ group: "edges", data: { id: `call:${s}->${t}`, source: s, target: t, label: "calls", color: "#3b82f6", edgeStyle: "solid" } });
      }
      for (const e of ((commit.edges && commit.edges.raise_edges) || [])) {
        const s = e.source || e[0];
        const t = e.target || e[1];
        if (!nodeIds.has(s) || !nodeIds.has(t) || s === t) continue;
        elements.push({ group: "edges", data: { id: `raise:${s}->${t}`, source: s, target: t, label: "raises", color: "#f43f5e", edgeStyle: "dashed" } });
      }
    }
    return elements;
  }

  function ensureCyInstance(container) {
    if (cyInstance && !cyInstance.destroyed()) return cyInstance;
    cyInstance = cyLib({
      container,
      elements: [],
      minZoom: 0.2,
      maxZoom: 3.0,
      style: [
        {
          selector: "node[?isGroup]",
          style: {
            "background-color": "#f1f5f9",
            "background-opacity": 0.72,
            "border-color": "#94a3b8",
            "border-width": 1.4,
            "border-style": "dashed",
            shape: "round-rectangle",
            padding: "24px",
            label: "data(label)",
            "text-valign": "top",
            "text-halign": "left",
            "text-margin-y": -6,
            "text-margin-x": 12,
            "font-size": 10,
            "font-weight": 700,
            color: "#475569",
            "text-background-color": "#ffffff",
            "text-background-opacity": 1,
            "text-background-padding": "4px",
            "text-background-shape": "roundrectangle",
            "text-border-width": 1,
            "text-border-color": "#cbd5e1",
            "text-border-opacity": 1,
          },
        },
        {
          selector: "node[!isGroup]",
          style: {
            shape: "round-rectangle",
            width: "data(w)",
            height: "data(h)",
            "background-color": "data(fill)",
            "border-color": "data(stroke)",
            "border-width": 1.6,
            "border-style": "data(borderStyle)",
            label: "data(label)",
            color: "data(textColor)",
            "text-wrap": "wrap",
            "text-valign": "center",
            "text-halign": "center",
            "font-family": "Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif",
            "font-size": 11,
            "font-weight": 600,
            "line-height": 1.35,
          },
        },
        {
          selector: "edge",
          style: {
            width: 1.6,
            "line-color": "data(color)",
            "target-arrow-color": "data(color)",
            "target-arrow-shape": "triangle",
            "arrow-scale": 0.9,
            "curve-style": "taxi",
            "taxi-direction": "auto",
            "taxi-turn": 20,
            "line-style": "data(edgeStyle)",
            label: "data(label)",
            "font-size": 9.5,
            color: "#475569",
            "text-background-color": "#ffffff",
            "text-background-opacity": 1,
            "text-background-padding": "3px",
            "text-background-shape": "roundrectangle",
            "text-border-width": 0.8,
            "text-border-color": "#cbd5e1",
            "text-border-opacity": 1,
          },
        },
        {
          selector: ".is-selected",
          style: {
            "border-color": "#0f172a",
            "border-width": 3,
          },
        },
        {
          selector: ".blast-up",
          style: {
            "background-color": "#fef3c7",
            "border-color": "#f59e0b",
            "border-width": 2.4,
            "line-color": "#f59e0b",
            "target-arrow-color": "#f59e0b",
          },
        },
        {
          selector: ".blast-down",
          style: {
            "background-color": "#e0f2fe",
            "border-color": "#3b82f6",
            "border-width": 2.4,
            "line-color": "#3b82f6",
            "target-arrow-color": "#3b82f6",
          },
        },
        {
          selector: ".dimmed",
          style: { opacity: 0.18 },
        },
      ],
    });

    cyInstance.on("tap", "node[!isGroup]", (ev) => {
      const entity = ev.target.data("entity");
      if (entity) selectEntity(entity);
    });
    cyInstance.on("dbltap", "node[!isGroup]", (ev) => {
      const entity = ev.target.data("entity");
      if (!entity) return;
      if (entity.kind === "context") {
        state.scope = { context: entity.id, module: null, cls: null };
        setSemanticZoom(1);
      } else if (entity.kind === "module") {
        state.scope = { context: entity.context, module: entity.id, cls: null };
        setSemanticZoom(2);
      } else if (entity.kind === "class") {
        state.scope = { context: entity.context, module: entity.module, cls: entity.name };
        setSemanticZoom(3);
      }
    });
    cyInstance.on("zoom", () => {
      if (cyInstance && !cyInstance.destroyed()) {
        document.getElementById("graph-zoom-pct").textContent = `${Math.round(cyInstance.zoom() * 100)}%`;
      }
    });
    return cyInstance;
  }

  function renderBlueprintGraph() {
    renderGraphBreadcrumb();
    const container = document.getElementById("cy-container");
    const commit = getActiveCommit();
    if (!commit || !cyLib) {
      if (container && !cyLib) container.textContent = "Cytoscape.js bundle missing.";
      return;
    }

    const gen = ++graphRenderGen;
    if (activeLayout) {
      try { activeLayout.stop(); } catch (_err) { /* ignore stale stop errors */ }
      activeLayout = null;
    }

    const diff = computeDiff(getBaseCommit(), commit);
    const elements = buildCytoscapeElements(commit, diff);
    const cy = ensureCyInstance(container);

    cy.batch(() => {
      cy.elements().remove();
      cy.add(elements);
    });

    // Run ELK layered layout with clean fallback to breadthfirst/grid.
    const leafCount = elements.filter((e) => e.group === "nodes" && !e.data.isGroup).length;
    const runFallbackLayout = () => {
      if (gen !== graphRenderGen || !cyInstance || cyInstance.destroyed()) return;
      const layoutName = leafCount > 1 ? "breadthfirst" : "grid";
      activeLayout = cyInstance.layout({ name: layoutName, directed: true, padding: 36, fit: true, animate: false });
      activeLayout.run();
      applyBlastRadiusToCy();
    };

    if (elkAvailable && leafCount > 1) {
      try {
        const layout = cy.layout({
          name: "elk",
          fit: true,
          padding: 36,
          elk: {
            algorithm: "layered",
            "elk.direction": "RIGHT",
            "elk.edgeRouting": "ORTHOGONAL",
            "elk.spacing.nodeNode": 32,
            "elk.layered.spacing.nodeNodeBetweenLayers": 64,
            "elk.padding": "[top=36,left=22,bottom=22,right=22]",
          },
        });
        activeLayout = layout;
        layout.on("layoutstop", () => {
          if (gen !== graphRenderGen || !cyInstance || cyInstance.destroyed()) return;
          cyInstance.fit(undefined, 32);
          document.getElementById("graph-zoom-pct").textContent = `${Math.round(cyInstance.zoom() * 100)}%`;
          applyBlastRadiusToCy();
        });
        layout.run();
      } catch (err) {
        console.warn("ELK layout failed, falling back:", err);
        runFallbackLayout();
      }
    } else {
      runFallbackLayout();
    }
  }

  function applyBlastRadiusToCy() {
    if (!cyInstance) return;
    cyInstance.elements().removeClass("is-selected blast-up blast-down dimmed");
    if (!state.selected) return;
    const node = cyInstance.getElementById(state.selected.id);
    if (!node || !node.length) return;
    node.addClass("is-selected");
    if (!state.blastRadius) return;

    const up = node.predecessors();
    const down = node.successors();
    const focused = node.union(up).union(down).union(node.ancestors());
    cyInstance.elements().not(focused).addClass("dimmed");
    up.addClass("blast-up");
    down.addClass("blast-down");
  }

  function zoomGraphBy(factor) {
    if (!cyInstance) return;
    cyInstance.zoom({
      level: clamp(cyInstance.zoom() * factor, 0.2, 3.0),
      renderedPosition: { x: cyInstance.width() / 2, y: cyInstance.height() / 2 },
    });
  }

  function fitGraph() {
    if (!cyInstance) return;
    cyInstance.fit(undefined, 32);
    document.getElementById("graph-zoom-pct").textContent = `${Math.round(cyInstance.zoom() * 100)}%`;
  }

  // ── Tab 2: D3 Zoomable Squarified Treemap ───────────────────────────────────
  function metricValue(obj, kind) {
    if (state.treemapMetric === "cc") {
      return Math.max(1, (kind === "context" || kind === "module" ? obj.complexity_sum : obj.complexity) || 1);
    }
    if (state.treemapMetric === "symbols") {
      if (kind === "context") return Math.max(1, (obj.classes || 0) + (obj.methods || 0) + (obj.functions || 0));
      if (kind === "module") return Math.max(1, (obj.classes || []).length + (obj.functions || []).length);
      if (kind === "class") return Math.max(1, (obj.methods || []).length + 1);
      return 1;
    }
    if (kind === "class" || kind === "method" || kind === "function") {
      return Math.max(1, (obj.end_lineno || obj.lineno || 1) - (obj.lineno || 0) + 1);
    }
    return Math.max(1, obj.loc || 1);
  }

  function renderTreemap() {
    const svg = document.getElementById("treemap-svg");
    const frame = document.getElementById("treemap-frame");
    clear(svg);
    const commit = getActiveCommit();
    if (!commit || !d3Lib) return;
    const diff = computeDiff(getBaseCommit(), commit);

    const bc = document.getElementById("treemap-breadcrumb");
    clear(bc);
    const crumbs = [{ label: "All Contexts", onClick: () => { state.treemapScope = { context: null, module: null }; renderTreemap(); } }];
    if (state.treemapScope.context) {
      crumbs.push({ label: state.treemapScope.context, onClick: () => { state.treemapScope.module = null; renderTreemap(); } });
    }
    if (state.treemapScope.module) {
      crumbs.push({ label: state.treemapScope.module.split(".").pop(), onClick: () => {} });
    }
    crumbs.forEach((c, i) => {
      if (i > 0) bc.appendChild(el("span", { className: "crumb-sep", text: "›" }));
      bc.appendChild(el("button", { type: "button", className: "crumb-btn", text: c.label, onClick: c.onClick }));
    });

    const legend = document.getElementById("treemap-legend");
    clear(legend);
    const legendItems = state.lens === "diff"
      ? [["#dcfce7", "Added"], ["#fef3c7", "Modified"], ["#ffe4e6", "Removed"], ["#f8fafc", "Unchanged"]]
      : state.lens === "quality"
        ? [["#dcfce7", "High"], ["#fef3c7", "Partial"], ["#ffe4e6", "Gap"]]
        : state.lens === "hotspots"
          ? [["#dbeafe", "Cool"], ["#fef3c7", "Warm"], ["#fed7aa", "Hot"], ["#ffe4e6", "Critical"]]
          : [];
    for (const [color, text] of legendItems) {
      legend.appendChild(el("span", {}, el("span", { className: "legend-swatch", style: `background:${color}` }), text));
    }

    const W = Math.max(600, frame.clientWidth || 900);
    const H = Math.max(360, frame.clientHeight || 520);
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);

    let children = [];
    if (!state.treemapScope.context) {
      children = (commit.contexts || []).map((c) => ({
        label: c.name || c.id,
        sub: `${c.loc || 0} LOC`,
        value: metricValue(c, "context"),
        style: lensStyle(c, "context", commit, diff),
        entity: { kind: "context", id: c.id, name: c.name || c.id, context: c.id, data: c },
        drill: () => { state.treemapScope = { context: c.id, module: null }; renderTreemap(); },
      }));
    } else if (!state.treemapScope.module) {
      children = (commit.modules || []).filter((m) => normCtx(m.context) === normCtx(state.treemapScope.context)).map((m) => ({
        label: m.short_name || m.module_name,
        sub: `${m.loc || 0} LOC · CC ${m.complexity_max || 0}`,
        value: metricValue(m, "module"),
        style: lensStyle(m, "module", commit, diff),
        entity: { kind: "module", id: m.id, name: m.short_name || m.module_name, module: m.id, context: m.context, data: m },
        drill: () => { state.treemapScope.module = m.id; renderTreemap(); },
      }));
    } else {
      const mod = (commit.modules || []).find((m) => m.id === state.treemapScope.module);
      if (mod) {
        for (const cls of mod.classes || []) {
          children.push({
            label: cls.name,
            sub: `${(cls.methods || []).length} methods`,
            value: metricValue(cls, "class"),
            style: lensStyle(cls, "class", commit, diff),
            entity: { kind: "class", id: cls.id, name: cls.name, module: mod.id, context: mod.context, data: cls },
          });
        }
        for (const fn of mod.functions || []) {
          children.push({
            label: `${fn.name}()`,
            sub: `CC ${fn.complexity || 1}`,
            value: metricValue(fn, "function"),
            style: lensStyle(fn, "function", commit, diff),
            entity: { kind: "function", id: fn.id, name: fn.name, module: mod.id, context: mod.context, data: fn },
          });
        }
      }
    }

    if (!children.length) return;
    const root = d3Lib.hierarchy({ children }).sum((d) => d.value || 0).sort((a, b) => (b.value || 0) - (a.value || 0));
    d3Lib.treemap().tile(d3Lib.treemapSquarify).size([W - 24, H - 24]).paddingInner(4)(root);

    const gRoot = d3Lib.select(svg).append("g").attr("transform", "translate(12,12)");
    const cells = gRoot.selectAll("g.tm-cell").data(root.leaves()).join("g")
      .attr("class", "svg-node tm-cell")
      .attr("transform", (d) => `translate(${d.x0},${d.y0})`)
      .on("click", (_ev, d) => {
        selectEntity(d.data.entity);
        if (d.data.drill) d.data.drill();
      });

    cells.append("rect")
      .attr("width", (d) => Math.max(0, d.x1 - d.x0))
      .attr("height", (d) => Math.max(0, d.y1 - d.y0))
      .attr("rx", 6)
      .attr("fill", (d) => d.data.style.fill)
      .attr("stroke", (d) => d.data.style.stroke)
      .attr("stroke-width", 1.5);

    cells.append("title").text((d) => `${d.data.label} (${state.treemapMetric}: ${d.data.value})`);

    cells.filter((d) => (d.x1 - d.x0) > 48 && (d.y1 - d.y0) > 24)
      .append("text")
      .attr("x", 9).attr("y", 19)
      .attr("font-size", 11.5).attr("font-weight", 700)
      .attr("fill", (d) => d.data.style.text)
      .text((d) => trunc(d.data.label, Math.floor((d.x1 - d.x0 - 14) / 6.5)));

    cells.filter((d) => (d.x1 - d.x0) > 64 && (d.y1 - d.y0) > 40)
      .append("text")
      .attr("x", 9).attr("y", 34)
      .attr("font-size", 10).attr("opacity", 0.78)
      .attr("fill", (d) => d.data.style.text)
      .text((d) => trunc(d.data.sub, Math.floor((d.x1 - d.x0 - 14) / 5.8)));
  }

  // ── Tab 3: D3 DSM Dependency Structure Matrix ───────────────────────────────
  function renderDSM() {
    const svg = document.getElementById("dsm-svg");
    clear(svg);
    const commit = getActiveCommit();
    if (!commit || !d3Lib) return;
    const diff = computeDiff(getBaseCommit(), commit);

    const isCtx = state.dsmScope === "contexts";
    const items = isCtx ? (commit.contexts || []) : (commit.modules || []).filter((m) => m.is_populated);
    const edges = isCtx ? ((commit.edges && commit.edges.context_deps) || []) : ((commit.edges && commit.edges.module_deps) || []);
    const addedSet = isCtx ? diff.addedContextEdges : diff.addedModuleEdges;

    const n = items.length;
    if (!n) {
      svg.setAttribute("width", "400");
      svg.setAttribute("height", "80");
      svg.appendChild(svgEl("text", { x: 20, y: 40, fill: "#64748b", "font-size": 13 }, "No dependencies at this commit."));
      return;
    }

    const labelW = 185;
    const cell = clamp(Math.floor(540 / Math.max(1, n)), 16, 36);
    const size = n * cell;
    const totalW = labelW + size + 30;
    const totalH = labelW + size + 30;
    svg.setAttribute("width", String(totalW));
    svg.setAttribute("height", String(totalH));

    const ids = items.map((it) => it.id);
    const band = d3Lib.scaleBand().domain(ids).range([0, size]).padding(0.08);
    const edgeSet = new Set(edges.map((e) => `${e.source || e[0]}->${e.target || e[1]}`));

    const d3Svg = d3Lib.select(svg);
    const crossRow = d3Svg.append("rect").attr("x", 0).attr("y", 0).attr("width", totalW).attr("height", band.bandwidth())
      .attr("fill", "rgba(59,130,246,0.10)").style("visibility", "hidden");
    const crossCol = d3Svg.append("rect").attr("x", 0).attr("y", 0).attr("width", band.bandwidth()).attr("height", totalH)
      .attr("fill", "rgba(59,130,246,0.10)").style("visibility", "hidden");

    const labelsG = d3Svg.append("g");
    items.forEach((it) => {
      const label = trunc(isCtx ? (it.name || it.id) : (it.short_name || it.module_name), 24);
      const pos = labelW + (band(it.id) || 0) + band.bandwidth() / 2;
      labelsG.append("text").attr("x", labelW - 8).attr("y", pos + 4).attr("text-anchor", "end")
        .attr("font-size", 10.5).attr("font-weight", 600).attr("fill", "#334155").text(label);
      labelsG.append("text").attr("transform", `translate(${pos + 3},${labelW - 8}) rotate(-55)`)
        .attr("font-size", 10.5).attr("font-weight", 600).attr("fill", "#334155").text(label);
    });

    const cellsData = [];
    items.forEach((rowItem, r) => {
      items.forEach((colItem, c) => {
        const key = `${rowItem.id}->${colItem.id}`;
        cellsData.push({
          rowItem, colItem,
          isDiag: r === c,
          hasEdge: edgeSet.has(key),
          isAdded: addedSet.has(key),
        });
      });
    });

    d3Svg.append("g").attr("transform", `translate(${labelW},${labelW})`)
      .selectAll("rect").data(cellsData).join("rect")
      .attr("x", (d) => band(d.colItem.id) || 0)
      .attr("y", (d) => band(d.rowItem.id) || 0)
      .attr("width", band.bandwidth())
      .attr("height", band.bandwidth())
      .attr("rx", 3)
      .attr("fill", (d) => d.isDiag ? "#e2e8f0" : d.isAdded ? "#22c55e" : d.hasEdge ? "#3b82f6" : "#ffffff")
      .attr("stroke", "#cbd5e1").attr("stroke-width", 0.7)
      .style("cursor", "pointer")
      .on("pointerenter", (_ev, d) => {
        crossRow.attr("y", labelW + (band(d.rowItem.id) || 0)).style("visibility", "visible");
        crossCol.attr("x", labelW + (band(d.colItem.id) || 0)).style("visibility", "visible");
      })
      .on("click", (_ev, d) => {
        selectEntity({
          kind: isCtx ? "context" : "module",
          id: d.rowItem.id,
          name: d.rowItem.name || d.rowItem.short_name || d.rowItem.id,
          module: isCtx ? null : d.rowItem.id,
          context: isCtx ? d.rowItem.id : d.rowItem.context,
          data: d.rowItem,
        });
      })
      .append("title")
      .text((d) => `${d.rowItem.name || d.rowItem.short_name} → ${d.colItem.name || d.colItem.short_name}${d.isAdded ? " (NEW)" : d.hasEdge ? " (imports)" : ""}`);

    d3Svg.on("pointerleave", () => {
      crossRow.style("visibility", "hidden");
      crossCol.style("visibility", "hidden");
    });
  }

  // ── Tab 4: Forest-to-Leaf Tree (accessible HTML/DOM) ────────────────────────
  function renderTree() {
    const container = document.getElementById("tree-container");
    clear(container);
    const commit = getActiveCommit();
    if (!commit) return;
    const diff = computeDiff(getBaseCommit(), commit);
    const q = state.treeFilter;
    let count = 0;

    const match = (s) => !q || String(s || "").toLowerCase().includes(q);
    const rootUl = el("ul", { className: "tree-root", role: "tree" });

    for (const ctx of commit.contexts || []) {
      const ctxMods = (commit.modules || []).filter((m) => normCtx(m.context) === normCtx(ctx.id));
      const ctxKey = `ctx:${ctx.id}`;
      const ctxHit = match(ctx.id) || match(ctx.name);
      const childLis = [];

      for (const mod of ctxMods) {
        const modKey = `mod:${mod.id}`;
        const modHit = ctxHit || match(mod.module_name) || match(mod.repo_path);
        const symLis = [];

        for (const cls of mod.classes || []) {
          const clsHit = modHit || match(cls.name);
          const methLis = [];
          for (const meth of cls.methods || []) {
            if (!clsHit && !match(meth.name)) continue;
            count += 1;
            methLis.push(buildTreeLeaf(`${meth.name}()`, "method", meth.id, mod.id, ctx.id, meth, [
              el("span", { className: "pill pill-blue", text: `CC ${meth.complexity || 1}` }),
            ]));
          }
          if (clsHit || methLis.length) {
            count += 1;
            const clsKey = `cls:${cls.id}`;
            const exp = Boolean(q) || state.treeExpanded.has(clsKey);
            symLis.push(buildTreeBranch(cls.name, "class", cls.id, mod.id, ctx.id, cls, clsKey, exp, methLis, [
              el("span", { className: "pill pill-purple", text: `${(cls.fields || []).length}f/${(cls.methods || []).length}m` }),
            ]));
          }
        }
        for (const fn of mod.functions || []) {
          if (!modHit && !match(fn.name)) continue;
          count += 1;
          symLis.push(buildTreeLeaf(`${fn.name}()`, "function", fn.id, mod.id, ctx.id, fn, [
            el("span", { className: "pill pill-teal", text: `CC ${fn.complexity || 1}` }),
          ]));
        }

        if (modHit || symLis.length) {
          count += 1;
          const st = diff.moduleStatus.get(mod.id);
          const badges = [];
          if (st === "added") badges.push(el("span", { className: "pill pill-green", text: "+" }));
          else if (st === "modified") badges.push(el("span", { className: "pill pill-amber", text: "~" }));
          badges.push(el("span", { className: "pill pill-slate", text: `${mod.loc || 0} LOC` }));
          badges.push(el("span", { className: "pill pill-slate", text: `${Math.round((mod.docstring_coverage || 0) * 100)}% doc` }));
          if ((mod.mapped_tests || []).length) {
            badges.push(el("span", { className: "pill pill-green", text: `${mod.mapped_tests.length} tst` }));
          }
          const exp = Boolean(q) || state.treeExpanded.has(modKey);
          childLis.push(buildTreeBranch(mod.short_name || mod.module_name, "module", mod.id, mod.id, ctx.id, mod, modKey, exp, symLis, badges));
        }
      }

      if (ctxHit || childLis.length) {
        count += 1;
        const exp = Boolean(q) || state.treeExpanded.has(ctxKey) || (commit.contexts || []).length <= 6;
        rootUl.appendChild(buildTreeBranch(ctx.name || ctx.id, "context", ctx.id, null, ctx.id, ctx, ctxKey, exp, childLis, [
          el("span", { className: "pill pill-amber", text: `${ctx.populated_files || 0}/${ctx.files || 0} files` }),
          el("span", { className: "pill pill-slate", text: `${ctx.loc || 0} LOC` }),
        ]));
      }
    }

    container.appendChild(rootUl);
    document.getElementById("tree-count").textContent = `${count} items`;
  }

  function buildTreeBranch(label, kind, id, modId, ctxId, data, key, expanded, children, badges) {
    const isSel = state.selected && state.selected.id === id;
    const toggleBtn = el("button", {
      type: "button",
      className: "tree-toggle",
      "aria-label": expanded ? `Collapse ${label}` : `Expand ${label}`,
      text: children.length ? (expanded ? "▼" : "▶") : "·",
      onClick: (e) => {
        e.stopPropagation();
        if (state.treeExpanded.has(key)) state.treeExpanded.delete(key);
        else state.treeExpanded.add(key);
        renderTree();
      },
    });
    const row = el("div", {
      className: `tree-row${isSel ? " is-selected" : ""}`,
      onClick: () => selectEntity({ kind, id, name: label, module: modId, context: ctxId, data }),
    }, toggleBtn, el("span", { className: "pill pill-slate", text: kind.slice(0, 3).toUpperCase() }), el("span", { className: "tree-name", text: label }), el("span", { className: "tree-badges" }, badges));
    const li = el("li", { role: "treeitem", "aria-expanded": String(expanded) }, row);
    if (expanded && children.length) li.appendChild(el("ul", { className: "tree-children", role: "group" }, children));
    return li;
  }

  function buildTreeLeaf(label, kind, id, modId, ctxId, data, badges) {
    const isSel = state.selected && state.selected.id === id;
    return el("li", { role: "treeitem" },
      el("div", {
        className: `tree-row${isSel ? " is-selected" : ""}`,
        onClick: () => selectEntity({ kind, id, name: label, module: modId, context: ctxId, data }),
      }, el("span", { className: "tree-toggle", text: "•" }), el("span", { className: "pill pill-slate", text: kind.slice(0, 3).toUpperCase() }), el("span", { className: "tree-name", text: label }), el("span", { className: "tree-badges" }, badges))
    );
  }

  // ── Tab 5: D3 Analytics & Symbol Lineage ────────────────────────────────────
  function renderAnalytics() {
    renderEvolutionChart();
    renderHotspotScatter();
    renderLineageTable();
  }

  function renderEvolutionChart() {
    const svg = document.getElementById("evolution-svg");
    clear(svg);
    if (!commits.length || !d3Lib) return;
    const W = 560;
    const H = 250;
    const m = { top: 20, right: 48, bottom: 32, left: 44 };
    const pw = W - m.left - m.right;
    const ph = H - m.top - m.bottom;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);

    const x = d3Lib.scaleBand().domain(commits.map((c) => String(c.index))).range([0, pw]).padding(0.25);
    const ySym = d3Lib.scaleLinear().domain([0, Math.max(1, d3Lib.max(commits, (c) => (c.metrics && c.metrics.total_symbols) || 0) || 1)]).nice().range([ph, 0]);
    const yLoc = d3Lib.scaleLinear().domain([0, Math.max(1, d3Lib.max(commits, (c) => (c.metrics && c.metrics.total_loc) || 0) || 1)]).nice().range([ph, 0]);
    const yTst = d3Lib.scaleLinear().domain([0, Math.max(1, d3Lib.max(commits, (c) => (c.metrics && c.metrics.total_tests) || 0) || 1)]).nice().range([ph, 0]);

    const g = d3Lib.select(svg).append("g").attr("transform", `translate(${m.left},${m.top})`);
    g.append("g").call(d3Lib.axisLeft(ySym).ticks(5)).selectAll("text").attr("font-size", 10);
    g.append("g").attr("transform", `translate(${pw},0)`).call(d3Lib.axisRight(yLoc).ticks(5)).selectAll("text").attr("font-size", 10).attr("fill", "#3b82f6");

    g.selectAll("rect.evo-bar").data(commits).join("rect")
      .attr("class", "evo-bar")
      .attr("x", (c) => x(String(c.index)) || 0)
      .attr("y", (c) => ySym((c.metrics && c.metrics.total_symbols) || 0))
      .attr("width", x.bandwidth())
      .attr("height", (c) => Math.max(0, ph - ySym((c.metrics && c.metrics.total_symbols) || 0)))
      .attr("rx", 3)
      .attr("fill", (c) => c.index === state.commitIndex ? "#1e293b" : "#cbd5e1")
      .style("cursor", "pointer")
      .on("click", (_ev, c) => {
        state.commitIndex = c.index;
        const slider = document.getElementById("time-slider");
        slider.value = String(c.index);
        syncSliderProgress(slider);
        state.diffCache = null;
        renderAll();
      })
      .append("title").text((c) => `#${c.index + 1} ${c.short_sha}: ${(c.metrics && c.metrics.total_symbols) || 0} sym, ${(c.metrics && c.metrics.total_tests) || 0} tests, ${(c.metrics && c.metrics.total_loc) || 0} LOC`);

    const tstLine = d3Lib.line().x((c) => (x(String(c.index)) || 0) + x.bandwidth() / 2).y((c) => yTst((c.metrics && c.metrics.total_tests) || 0));
    const locLine = d3Lib.line().x((c) => (x(String(c.index)) || 0) + x.bandwidth() / 2).y((c) => yLoc((c.metrics && c.metrics.total_loc) || 0));
    g.append("path").datum(commits).attr("fill", "none").attr("stroke", "#22c55e").attr("stroke-width", 2.2).attr("d", tstLine);
    g.append("path").datum(commits).attr("fill", "none").attr("stroke", "#3b82f6").attr("stroke-width", 2.0).attr("stroke-dasharray", "5 3").attr("d", locLine);
  }

  function renderHotspotScatter() {
    const svg = document.getElementById("hotspot-svg");
    clear(svg);
    const commit = getActiveCommit();
    if (!commit || !d3Lib) return;
    const mods = (commit.modules || []).filter((mod) => mod.is_populated);
    const W = 560;
    const H = 250;
    const m = { top: 28, right: 32, bottom: 36, left: 46 };
    const pw = W - m.left - m.right;
    const ph = H - m.top - m.bottom;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);

    const maxChurn = Math.max(1, d3Lib.max(mods, (d) => d.churn || 1) || 1);
    const maxCC = Math.max(1, d3Lib.max(mods, (d) => d.complexity_max || 1) || 1);
    const maxLoc = Math.max(1, d3Lib.max(mods, (d) => d.loc || 1) || 1);
    const padX = Math.max(0.5, maxChurn * 0.18);
    const padY = Math.max(0.5, maxCC * 0.18);
    const x = d3Lib.scaleLinear().domain([0, maxChurn + padX]).range([0, pw]);
    const y = d3Lib.scaleLinear().domain([0, maxCC + padY]).range([ph, 0]);
    const rScale = d3Lib.scaleSqrt().domain([0, maxLoc]).range([5, 20]);

    const g = d3Lib.select(svg).append("g").attr("transform", `translate(${m.left},${m.top})`);
    g.append("g").attr("transform", `translate(0,${ph})`).call(d3Lib.axisBottom(x).ticks(5)).selectAll("text").attr("font-size", 10);
    g.append("g").call(d3Lib.axisLeft(y).ticks(5)).selectAll("text").attr("font-size", 10);
    g.append("text").attr("x", pw / 2).attr("y", ph + 28).attr("text-anchor", "middle").attr("font-size", 10.5).attr("fill", "#475569").text("Churn (commits)");
    g.append("text").attr("transform", `translate(-32,${ph / 2}) rotate(-90)`).attr("text-anchor", "middle").attr("font-size", 10.5).attr("fill", "#475569").text("Max CC");

    g.selectAll("circle").data(mods).join("circle")
      .attr("cx", (d) => x(d.churn || 0))
      .attr("cy", (d) => y(d.complexity_max || 0))
      .attr("r", (d) => rScale(d.loc || 1))
      .attr("fill", (d) => heatColor((d.churn || 0) * (d.complexity_max || 1), maxChurn * maxCC).fill)
      .attr("stroke", (d) => heatColor((d.churn || 0) * (d.complexity_max || 1), maxChurn * maxCC).stroke)
      .attr("stroke-width", 1.6)
      .attr("opacity", 0.88)
      .style("cursor", "pointer")
      .on("click", (_ev, d) => selectEntity({ kind: "module", id: d.id, name: d.short_name || d.module_name, module: d.id, context: d.context, data: d }))
      .append("title").text((d) => `${d.module_name}: churn ${d.churn || 0}, max CC ${d.complexity_max || 0}, ${d.loc || 0} LOC`);
  }

  function renderLineageTable() {
    const tbody = document.getElementById("lineage-tbody");
    clear(tbody);
    const q = state.lineageFilter;
    const stFilter = state.lineageState;
    for (const item of Object.values(lineageMap).slice(0, 500)) {
      const st = String(item.state || "active").toLowerCase();
      if (stFilter !== "all" && st !== stFilter) continue;
      if (q && !`${item.module} ${item.kind} ${item.symbol} ${item.summary}`.toLowerCase().includes(q)) continue;
      const badgeCls = st === "removed" ? "pill-rose" : st === "modified" ? "pill-amber" : "pill-green";
      tbody.appendChild(el("tr", { onClick: () => jumpToLineageItem(item) },
        el("td", { className: "mono", text: item.module || "" }),
        el("td", {}, el("span", { className: "pill pill-slate", text: item.kind || "" })),
        el("td", { className: "mono", text: item.symbol || "" }),
        el("td", {}, el("span", { className: `pill ${badgeCls}`, text: st })),
        el("td", { className: "mono", text: item.created_sha ? String(item.created_sha).slice(0, 7) : "" }),
        el("td", { className: "mono", text: item.last_sha ? String(item.last_sha).slice(0, 7) : "" }),
        el("td", { text: trunc(item.summary || item.last_subject || "", 60) })
      ));
    }
  }

  function jumpToLineageItem(item) {
    if (typeof item.last_index === "number" && item.last_index >= 0 && item.last_index < commits.length) {
      state.commitIndex = item.last_index;
      const slider = document.getElementById("time-slider");
      slider.value = String(state.commitIndex);
      syncSliderProgress(slider);
      state.diffCache = null;
      renderTimeBar();
    }
    const c = getActiveCommit();
    if (!c) return;
    const mod = (c.modules || []).find((m) => m.module_name === item.module || m.id === item.module);
    if (mod) selectEntity({ kind: "module", id: mod.id, name: mod.short_name || mod.module_name, module: mod.id, context: mod.context, data: mod });
  }

  // ── Right-Hand Zoom-4 Leaf Inspector ────────────────────────────────────────
  function getBlastCounts(targetId) {
    if (cyInstance) {
      const node = cyInstance.getElementById(targetId);
      if (node && node.length) {
        return { up: node.predecessors("node[!isGroup]").length, down: node.successors("node[!isGroup]").length };
      }
    }
    const c = getActiveCommit();
    if (!c) return { up: 0, down: 0 };
    const edges = [];
    for (const k of ["context_deps", "module_deps", "class_relations", "call_edges", "raise_edges"]) {
      for (const e of ((c.edges && c.edges[k]) || [])) edges.push([e.source || e[0], e.target || e[1]]);
    }
    let up = 0;
    let down = 0;
    for (const [s, t] of edges) {
      if (t === targetId) up += 1;
      if (s === targetId) down += 1;
    }
    return { up, down };
  }

  function renderInspector() {
    const body = document.getElementById("inspector-body");
    clear(body);
    const sel = state.selected;
    if (!sel) {
      body.appendChild(el("div", { className: "empty-state" },
        el("p", { className: "empty-title", text: "Select a node or symbol" }),
        el("p", { className: "empty-copy", text: "Click any Context, Module, Class, Method, or Function across Blueprint Graph, Treemap, DSM Matrix, Tree, or Lineage to inspect its contracts, blast radius, commit history, and source code." })
      ));
      return;
    }

    const commit = getActiveCommit();
    const data = sel.data || {};
    const blast = getBlastCounts(sel.id);
    const modObj = sel.kind === "module" ? data : (commit && (commit.modules || []).find((m) => m.id === sel.module || m.module_name === sel.module)) || null;
    const repoPath = data.repo_path || (modObj && modObj.repo_path) || "";
    const lineno = data.lineno || 1;
    const endLineno = data.end_lineno || "";
    const lineLabel = endLineno ? `L${lineno}-L${endLineno}` : `L${lineno}`;

    const actions = el("div", { className: "insp-actions" },
      el("button", {
        type: "button",
        className: `btn btn-sm${state.blastRadius ? " btn-active" : ""}`,
        "aria-pressed": String(state.blastRadius),
        text: `Blast Radius (↑${blast.up} / ↓${blast.down})`,
        onClick: () => {
          state.blastRadius = !state.blastRadius;
          renderInspector();
          if (state.activeTab === "panel-graph") applyBlastRadiusToCy();
        },
      })
    );
    if (repoRoot && repoPath) {
      actions.appendChild(el("a", {
        className: "btn btn-sm insp-link",
        href: `vscode://file/${repoRoot.replace(/\/$/, "")}/${repoPath}:${lineno}`,
        text: "Open in VS Code",
      }));
    }

    body.appendChild(el("div", { className: "insp-head-card" },
      el("div", { className: "pill-list" },
        el("span", { className: "pill pill-dark", text: sel.kind.toUpperCase() }),
        data.is_async ? el("span", { className: "pill pill-teal", text: "ASYNC" }) : null
      ),
      el("h3", { className: "insp-name", text: data.qualified_name || sel.name || sel.id }),
      repoPath ? el("div", { className: "insp-meta", text: `${repoPath} · ${lineLabel}` }) : null,
      actions
    ));

    const metricPills = [];
    if (data.loc !== undefined) metricPills.push(el("span", { className: "pill pill-slate", text: `LOC ${data.loc}` }));
    if (data.complexity !== undefined) metricPills.push(el("span", { className: "pill pill-blue", text: `CC ${data.complexity}` }));
    if (data.complexity_max !== undefined) metricPills.push(el("span", { className: "pill pill-blue", text: `Max CC ${data.complexity_max}` }));
    if (data.churn !== undefined) metricPills.push(el("span", { className: "pill pill-amber", text: `Churn ${data.churn}` }));
    if (data.docstring_coverage !== undefined) metricPills.push(el("span", { className: "pill pill-purple", text: `Doc ${Math.round(data.docstring_coverage * 100)}%` }));
    if (Array.isArray(data.mapped_tests)) metricPills.push(el("span", { className: "pill pill-green", text: `Tests ${data.mapped_tests.length}` }));
    if (metricPills.length) body.appendChild(el("div", { className: "insp-section" }, el("h4", { className: "insp-section-title", text: "Metrics" }), el("div", { className: "pill-list" }, metricPills)));

    if (data.doc_summary || data.doc) body.appendChild(el("div", { className: "insp-section" }, el("h4", { className: "insp-section-title", text: "Summary" }), el("div", { className: "kv-val", text: data.doc_summary || data.doc })));
    if (data.doc_args && Object.keys(data.doc_args).length) body.appendChild(buildKVSection("Args", data.doc_args));
    if (data.doc_attributes && Object.keys(data.doc_attributes).length) body.appendChild(buildKVSection("Attributes", data.doc_attributes));
    if (data.doc_returns) body.appendChild(el("div", { className: "insp-section" }, el("h4", { className: "insp-section-title", text: "Returns" }), el("div", { className: "kv-val", text: data.doc_returns })));
    if (data.doc_raises && Object.keys(data.doc_raises).length) body.appendChild(buildKVSection("Raises", data.doc_raises));

    if (Array.isArray(data.decorators) && data.decorators.length) body.appendChild(el("div", { className: "insp-section" }, el("h4", { className: "insp-section-title", text: "Decorators" }), el("div", { className: "pill-list" }, data.decorators.map((d) => el("span", { className: "pill pill-amber mono", text: String(d).startsWith("@") ? String(d) : `@${d}` })))));
    if (Array.isArray(data.fields) && data.fields.length) {
      const fMap = {};
      for (const f of data.fields) fMap[f.name] = `${f.annotation || "Any"}${f.default ? ` = ${f.default}` : ""}`;
      body.appendChild(buildKVSection("Fields", fMap));
    }
    if (Array.isArray(data.enum_members) && data.enum_members.length) {
      const eMap = {};
      for (const em of data.enum_members) eMap[em.name] = String(em.value ?? "");
      body.appendChild(buildKVSection("Enum Members", eMap));
    }
    if (Array.isArray(data.compositions) && data.compositions.length) {
      const cMap = {};
      for (const cp of data.compositions) cMap[cp.field] = cp.target;
      body.appendChild(buildKVSection("Compositions", cMap));
    }
    if (Array.isArray(data.calls) && data.calls.length) body.appendChild(el("div", { className: "insp-section" }, el("h4", { className: "insp-section-title", text: "Calls" }), el("div", { className: "pill-list" }, data.calls.slice(0, 24).map((cal) => el("button", { type: "button", className: "pill pill-blue pill-btn", text: cal, onClick: () => jumpBySymbolName(cal) })))));
    if (Array.isArray(data.raises) && data.raises.length) body.appendChild(el("div", { className: "insp-section" }, el("h4", { className: "insp-section-title", text: "Raises" }), el("div", { className: "pill-list" }, data.raises.map((rz) => el("span", { className: "pill pill-rose mono", text: rz })))));
    if (Array.isArray(data.comments) && data.comments.length) body.appendChild(el("div", { className: "insp-section" }, el("h4", { className: "insp-section-title", text: "Inline Comments" }), el("ul", { className: "kv-list" }, data.comments.slice(0, 12).map((cm) => el("li", { className: "kv-val", text: cm })))));
    if (Array.isArray(data.mapped_tests) && data.mapped_tests.length) body.appendChild(el("div", { className: "insp-section" }, el("h4", { className: "insp-section-title", text: "Mapped Tests" }), el("div", { className: "pill-list" }, data.mapped_tests.map((t) => el("span", { className: "pill pill-green mono", text: `${t.path.split("/").pop()} (${t.count || 0})` })))));

    const linKey = `${sel.module || ""}::${sel.kind}::${sel.name}`;
    const lin = lineageMap[linKey] || Object.values(lineageMap).find((x) => x.symbol === sel.name);
    if (lin && Array.isArray(lin.history) && lin.history.length) {
      body.appendChild(el("div", { className: "insp-section" },
        el("h4", { className: "insp-section-title", text: "Commit History" }),
        el("ul", { className: "history-list" }, lin.history.slice().reverse().slice(0, 12).map((h) =>
          el("li", {}, el("button", {
            type: "button",
            className: "btn history-btn",
            onClick: () => {
              if (typeof h.index === "number" && h.index >= 0 && h.index < commits.length) {
                state.commitIndex = h.index;
                const slider = document.getElementById("time-slider");
                slider.value = String(h.index);
                syncSliderProgress(slider);
                state.diffCache = null;
                renderAll();
              }
            },
          }, el("span", { className: "pill pill-slate mono", text: String(h.sha || "").slice(0, 7) }), el("span", { className: "commit-subj", text: h.subject || h.change || "" })))
        ))
      ));
    }

    const snippet = data.snippet || "";
    if (snippet || state.mode === "diff") {
      const codeSection = el("div", { className: "insp-section" });
      if (state.mode === "diff") {
        codeSection.appendChild(el("h4", { className: "insp-section-title", text: "Unified Diff (Base A → Target B)" }));
        codeSection.appendChild(renderUnifiedDiff(findSnippetInCommit(getBaseCommit(), sel.id) || "", snippet));
      } else {
        codeSection.appendChild(el("h4", { className: "insp-section-title", text: "Source Snippet" }));
        codeSection.appendChild(renderHighlightedPython(snippet));
      }
      body.appendChild(codeSection);
    }
  }

  function buildKVSection(title, obj) {
    return el("div", { className: "insp-section" },
      el("h4", { className: "insp-section-title", text: title }),
      el("div", { className: "kv-list" }, Object.entries(obj).map(([k, v]) =>
        el("div", { className: "kv-row" }, el("span", { className: "kv-key", text: k }), el("span", { className: "kv-val", text: String(v) }))
      ))
    );
  }

  function findSnippetInCommit(commit, targetId) {
    if (!commit || !targetId) return "";
    for (const m of commit.modules || []) {
      for (const cls of m.classes || []) {
        for (const meth of cls.methods || []) if (meth.id === targetId) return meth.snippet || "";
      }
      for (const fn of m.functions || []) if (fn.id === targetId) return fn.snippet || "";
    }
    return "";
  }

  function jumpBySymbolName(name) {
    const c = getActiveCommit();
    if (!c) return;
    const clean = name.split(".").pop();
    for (const m of c.modules || []) {
      for (const cls of m.classes || []) {
        if (cls.name === clean) return selectEntity({ kind: "class", id: cls.id, name: cls.name, module: m.id, context: m.context, data: cls });
        for (const meth of cls.methods || []) if (meth.name === clean) return selectEntity({ kind: "method", id: meth.id, name: meth.name, module: m.id, context: m.context, data: meth });
      }
      for (const fn of m.functions || []) if (fn.name === clean) return selectEntity({ kind: "function", id: fn.id, name: fn.name, module: m.id, context: m.context, data: fn });
    }
  }

  // Python Syntax Highlighter & LCS Unified Diff
  const PY_KEYWORDS = new Set([
    "def", "class", "async", "await", "return", "if", "elif", "else", "for", "while",
    "try", "except", "finally", "with", "as", "import", "from", "raise", "pass",
    "break", "continue", "yield", "lambda", "and", "or", "not", "in", "is", "None",
    "True", "False", "match", "case", "assert",
  ]);
  const PY_TOKEN_RE = /(#.*$|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|@\w+|\b\d+(?:\.\d+)?\b|\b[A-Za-z_]\w*\b)/gm;

  function renderHighlightedPython(code) {
    const pre = el("pre", { className: "code-block" });
    let last = 0;
    const src = String(code || "");
    PY_TOKEN_RE.lastIndex = 0;
    let m;
    while ((m = PY_TOKEN_RE.exec(src)) !== null) {
      if (m.index > last) pre.appendChild(document.createTextNode(src.slice(last, m.index)));
      const tok = m[0];
      let cls = "";
      if (tok.startsWith("#")) cls = "tok-com";
      else if (tok.startsWith('"') || tok.startsWith("'")) cls = "tok-str";
      else if (tok.startsWith("@")) cls = "tok-dec";
      else if (/^\d/.test(tok)) cls = "tok-num";
      else if (PY_KEYWORDS.has(tok)) cls = "tok-kw";
      else if (/^[A-Z][A-Za-z0-9_]*$/.test(tok)) cls = "tok-type";
      pre.appendChild(cls ? el("span", { className: cls, text: tok }) : document.createTextNode(tok));
      last = PY_TOKEN_RE.lastIndex;
    }
    if (last < src.length) pre.appendChild(document.createTextNode(src.slice(last)));
    return pre;
  }

  function renderUnifiedDiff(oldText, newText) {
    const pre = el("pre", { className: "code-block" });
    const a = String(oldText || "").split("\n");
    const b = String(newText || "").split("\n");
    const m = Math.min(a.length, 200);
    const n = Math.min(b.length, 200);
    const dp = Array.from({ length: m + 1 }, () => new Uint16Array(n + 1));
    for (let i = m - 1; i >= 0; i--) {
      for (let j = n - 1; j >= 0; j--) {
        dp[i][j] = a[i] === b[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
      }
    }
    let i = 0;
    let j = 0;
    while (i < m && j < n) {
      if (a[i] === b[j]) { pre.appendChild(el("span", { className: "diff-line diff-ctx", text: `  ${a[i]}` })); i += 1; j += 1; }
      else if (dp[i + 1][j] >= dp[i][j + 1]) { pre.appendChild(el("span", { className: "diff-line diff-del", text: `- ${a[i]}` })); i += 1; }
      else { pre.appendChild(el("span", { className: "diff-line diff-add", text: `+ ${b[j]}` })); j += 1; }
    }
    while (i < m) pre.appendChild(el("span", { className: "diff-line diff-del", text: `- ${a[i++]}` }));
    while (j < n) pre.appendChild(el("span", { className: "diff-line diff-add", text: `+ ${b[j++]}` }));
    return pre;
  }

  // ── Native Modal Quick Search Dialog (Ctrl+K / /) ───────────────────────────
  let searchItems = [];

  function initSearchDialog() {
    const dialog = document.getElementById("search-dialog");
    const input = document.getElementById("search-input");
    document.getElementById("btn-open-search").addEventListener("click", openSearchDialog);
    input.addEventListener("input", () => renderSearchResults(input.value.trim().toLowerCase()));
    input.addEventListener("keydown", (e) => {
      const rows = Array.from(document.querySelectorAll(".search-item"));
      if (!rows.length) return;
      if (e.key === "ArrowDown") { e.preventDefault(); state.searchActiveIdx = (state.searchActiveIdx + 1) % rows.length; updateSearchHighlight(rows); }
      else if (e.key === "ArrowUp") { e.preventDefault(); state.searchActiveIdx = (state.searchActiveIdx - 1 + rows.length) % rows.length; updateSearchHighlight(rows); }
      else if (e.key === "Enter") { e.preventDefault(); rows[state.searchActiveIdx]?.click(); }
    });
    dialog.addEventListener("close", () => { dialog.returnValue = ""; });
    if (!("closedBy" in HTMLDialogElement.prototype)) {
      dialog.addEventListener("click", (event) => {
        if (event.target !== dialog) return;
        const rect = dialog.getBoundingClientRect();
        const inside = rect.top <= event.clientY && event.clientY <= rect.top + rect.height &&
                       rect.left <= event.clientX && event.clientX <= rect.left + rect.width;
        if (!inside) dialog.close();
      });
    }
  }

  function buildSearchIndex() {
    const c = getActiveCommit();
    const list = [];
    if (!c) return list;
    for (const ctx of c.contexts || []) list.push({ label: ctx.name || ctx.id, sub: `context · ${ctx.zone || ""}`, kind: "context", id: ctx.id, context: ctx.id, module: null, data: ctx });
    for (const m of c.modules || []) {
      list.push({ label: m.short_name || m.module_name, sub: m.repo_path || m.module_name, kind: "module", id: m.id, context: m.context, module: m.id, data: m });
      for (const cls of m.classes || []) {
        list.push({ label: cls.name, sub: `${m.short_name} · class`, kind: "class", id: cls.id, context: m.context, module: m.id, data: cls });
        for (const meth of cls.methods || []) list.push({ label: `${cls.name}.${meth.name}`, sub: `${m.short_name} · method`, kind: "method", id: meth.id, context: m.context, module: m.id, data: meth });
      }
      for (const fn of m.functions || []) list.push({ label: fn.name, sub: `${m.short_name} · function`, kind: "function", id: fn.id, context: m.context, module: m.id, data: fn });
    }
    for (const ref of [...(c.adrs || []), ...(c.specs || [])]) list.push({ label: ref, sub: "ADR / SPEC ref", kind: "ref", id: ref });
    return list;
  }

  function openSearchDialog() {
    const dialog = document.getElementById("search-dialog");
    const input = document.getElementById("search-input");
    searchItems = buildSearchIndex();
    input.value = "";
    state.searchActiveIdx = 0;
    renderSearchResults("");
    if (!dialog.open) dialog.showModal();
    input.focus();
  }

  function updateSearchHighlight(rows) {
    rows.forEach((r, i) => r.classList.toggle("is-active", i === state.searchActiveIdx));
    rows[state.searchActiveIdx]?.scrollIntoView({ block: "nearest" });
  }

  function renderSearchResults(q) {
    const ul = document.getElementById("search-results");
    clear(ul);
    const hits = searchItems.filter((it) => !q || it.label.toLowerCase().includes(q) || it.sub.toLowerCase().includes(q)).slice(0, 40);
    state.searchActiveIdx = 0;
    hits.forEach((it, idx) => {
      ul.appendChild(el("li", {}, el("button", {
        type: "button",
        className: `search-item${idx === 0 ? " is-active" : ""}`,
        role: "option",
        onClick: () => {
          document.getElementById("search-dialog").close();
          if (it.kind === "ref") {
            state.lens = "adr";
            state.adrRef = it.id;
            document.getElementById("lens-select").value = "adr";
            document.getElementById("adr-select").hidden = false;
            document.getElementById("adr-select-label").hidden = false;
            populateAdrSelect();
            renderAll();
          } else {
            selectEntity({ kind: it.kind, id: it.id, name: it.label, module: it.module, context: it.context, data: it.data });
          }
        },
      }, el("span", {}, el("span", { className: "mono", text: it.label }), " ", el("span", { className: "search-item-sub", text: it.sub })), el("span", { className: "pill pill-slate", text: it.kind }))));
    });
  }

  // ── Export SVG / PNG (2x) ───────────────────────────────────────────────────
  function getActiveSVG() {
    if (state.activeTab === "panel-treemap") return document.getElementById("treemap-svg");
    if (state.activeTab === "panel-dsm") return document.getElementById("dsm-svg");
    if (state.activeTab === "panel-analytics") return document.getElementById("evolution-svg");
    return null;
  }

  function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function buildExportSVGString(src) {
    const c = getActiveCommit();
    const w = Math.max(960, Math.round(src.getBoundingClientRect().width || 1000));
    const h = Math.max(600, Math.round(src.getBoundingClientRect().height || 640));
    const headerH = 56;
    const totalH = h + headerH;
    const clone = src.cloneNode(true);
    clone.setAttribute("x", "0");
    clone.setAttribute("y", String(headerH));
    clone.setAttribute("width", String(w));
    clone.setAttribute("height", String(h));

    const wrapper = svgEl("svg", { xmlns: SVG_NS, width: w, height: totalH, viewBox: `0 0 ${w} ${totalH}` },
      svgEl("defs", {}, svgEl("pattern", { id: "bp-grid", width: 28, height: 28, patternUnits: "userSpaceOnUse" },
        svgEl("path", { d: "M 28 0 L 0 0 0 28", fill: "none", stroke: "#e8edf3", "stroke-width": 1 }))),
      svgEl("rect", { width: w, height: totalH, fill: "#f8fafc" }),
      svgEl("rect", { width: w, height: totalH, fill: "url(#bp-grid)" }),
      svgEl("rect", { width: w, height: headerH, fill: "#ffffff" }),
      svgEl("line", { x1: 0, y1: headerH, x2: w, y2: headerH, stroke: "#cbd5e1", "stroke-width": 1 }),
      svgEl("text", { x: 20, y: 26, "font-family": "sans-serif", "font-size": 16, "font-weight": 700, fill: "#0f172a" }, `${payload.repo_name || "SCX"} Code Atlas`),
      svgEl("text", { x: 20, y: 44, "font-family": "monospace", "font-size": 11, fill: "#475569" }, trunc(c ? `${c.file_ts || c.iso_date} · ${c.short_sha} · ${c.subject}` : "", 120)),
      clone
    );
    return { svg: new XMLSerializer().serializeToString(wrapper), w, h: totalH };
  }

  function exportCurrentSVG() {
    if (state.activeTab === "panel-graph" && cyInstance) {
      // Export Cytoscape PNG wrapped in an SVG container for lossless Blueprint header framing.
      const dataUrl = cyInstance.png({ full: true, scale: 2, bg: "#f8fafc" });
      const c = getActiveCommit();
      const wrapper = svgEl("svg", { xmlns: SVG_NS, width: 1400, height: 900, viewBox: "0 0 1400 900" },
        svgEl("rect", { width: 1400, height: 900, fill: "#f8fafc" }),
        svgEl("rect", { width: 1400, height: 56, fill: "#ffffff" }),
        svgEl("text", { x: 20, y: 26, "font-family": "sans-serif", "font-size": 16, "font-weight": 700, fill: "#0f172a" }, `${payload.repo_name || "SCX"} Code Atlas`),
        svgEl("text", { x: 20, y: 44, "font-family": "monospace", "font-size": 11, fill: "#475569" }, trunc(c ? `${c.file_ts || c.iso_date} · ${c.short_sha} · ${c.subject}` : "", 120)),
        svgEl("image", { href: dataUrl, x: 0, y: 56, width: 1400, height: 844, preserveAspectRatio: "xMidYMid meet" })
      );
      downloadBlob(new Blob([new XMLSerializer().serializeToString(wrapper)], { type: "image/svg+xml;charset=utf-8" }), "scx-code-atlas.svg");
      announce("Exported SVG diagram.");
      return;
    }
    const src = getActiveSVG();
    if (!src) return;
    const res = buildExportSVGString(src);
    downloadBlob(new Blob([res.svg], { type: "image/svg+xml;charset=utf-8" }), "scx-code-atlas.svg");
    announce("Exported SVG diagram.");
  }

  function exportCurrentPNG() {
    if (state.activeTab === "panel-graph" && cyInstance) {
      const dataUrl = cyInstance.png({ full: true, scale: 2, bg: "#f8fafc" });
      const img = new Image();
      img.onload = () => {
        const headerH = 96;
        const canvas = document.createElement("canvas");
        canvas.width = img.width;
        canvas.height = img.height + headerH;
        const ctx = canvas.getContext("2d");
        ctx.fillStyle = "#f8fafc";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(0, 0, canvas.width, headerH);
        ctx.fillStyle = "#0f172a";
        ctx.font = "bold 30px sans-serif";
        ctx.fillText(`${payload.repo_name || "SCX"} Code Atlas`, 36, 44);
        const c = getActiveCommit();
        ctx.fillStyle = "#475569";
        ctx.font = "20px monospace";
        ctx.fillText(trunc(c ? `${c.file_ts || c.iso_date} · ${c.short_sha} · ${c.subject}` : "", 110), 36, 76);
        ctx.drawImage(img, 0, headerH);
        canvas.toBlob((blob) => { if (blob) downloadBlob(blob, "scx-code-atlas-2x.png"); }, "image/png");
        announce("Exported 2x PNG diagram.");
      };
      img.src = dataUrl;
      return;
    }
    const src = getActiveSVG();
    if (!src) return;
    const res = buildExportSVGString(src);
    const img = new Image();
    const url = URL.createObjectURL(new Blob([res.svg], { type: "image/svg+xml;charset=utf-8" }));
    img.onload = () => {
      const canvas = document.createElement("canvas");
      canvas.width = res.w * 2;
      canvas.height = res.h * 2;
      const ctx = canvas.getContext("2d");
      ctx.scale(2, 2);
      ctx.drawImage(img, 0, 0);
      URL.revokeObjectURL(url);
      canvas.toBlob((blob) => { if (blob) downloadBlob(blob, "scx-code-atlas-2x.png"); }, "image/png");
      announce("Exported 2x PNG diagram.");
    };
    img.onerror = () => URL.revokeObjectURL(url);
    img.src = url;
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initUI);
  else initUI();
})();
