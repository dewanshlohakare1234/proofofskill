(function () {
  const state = { analysis: null, challenges: null, proof: null, username: "demo" };

  async function api(path, opts) {
    let res = null;
    let data = null;
    try {
      res = await fetch(path, Object.assign({ headers: { "Content-Type": "application/json" } }, opts || {}));
      try { data = await res.json(); } catch (e) { data = null; }
    } catch (e) {
      return { res: { ok: false, status: 0 }, data: { error: "Network error" } };
    }
    return { res: res, data: data };
  }

  function toast(msg) {
    let t = document.getElementById("toast");
    if (!t) { t = document.createElement("div"); t.id = "toast"; document.body.appendChild(t); }
    t.textContent = msg;
    t.style.display = "block";
    clearTimeout(t._tid);
    t._tid = setTimeout(() => { t.style.display = "none"; }, 3400);
  }

  function showView(name) {
    const home = document.getElementById("view-home");
    const results = document.getElementById("view-results");
    if (home) home.classList.toggle("hidden", name !== "home");
    if (results) results.classList.toggle("hidden", name !== "results");
    window.scrollTo({ top: 0 });
  }

  function setLoading(show, text) {
    let box = document.getElementById("loading-box");
    if (show) {
      if (!box) { box = document.createElement("div"); box.id = "loading-box"; document.querySelector("main").appendChild(box); }
      box.className = "loading-box";
      box.style.display = "flex";
      box.innerHTML = '<div class="spinner"></div><h3>' + (text || "Working...") + '</h3><p class="pulse">Please wait</p>';
    } else if (box) { box.style.display = "none"; }
  }

  function escapeHtml(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  async function runAnalysis(username) {
    showView("results");
    setLoading(true, "Analyzing " + username + " on GitHub...");
    const btn = document.getElementById("analyze-btn");
    if (btn) { btn.disabled = true; btn.textContent = "Analyzing..."; }
    const { res, data } = await api("/api/analyze", { method: "POST", body: JSON.stringify({ username }) });
    setLoading(false);
    if (btn) { btn.disabled = false; btn.textContent = "Connect GitHub"; }
    if (!res.ok) { showView("home"); toast((data && data.error) || "Analysis failed."); return null; }
    state.analysis = data;
    state.username = username;
    renderAnalysis(data);
    return data;
  }

  function renderAnalysis(data) {
    const profile = data.profile || {};
    document.getElementById("profile-card").innerHTML =
      '<div class="card profile-card">' +
      '  <img class="avatar" src="' + (profile.avatar_url || "") + '" alt="avatar">' +
      '  <div style="flex:1;min-width:0">' +
      '    <h2>' + escapeHtml(profile.name || data.username) + '</h2>' +
      '    <div class="muted">@' + escapeHtml(data.username) + '</div>' +
      '    <p class="bio">' + escapeHtml(profile.bio || "") + '</p>' +
      '    <div class="chips">' +
      '      <span class="chip">' + ((profile.public_repos || 0)) + ' repos</span>' +
      '      <span class="chip">' + ((data.stats && data.stats.commits) || 0) + ' commits</span>' +
      '      <span class="chip">' + ((data.stats && data.stats.prs) || 0) + ' PRs</span>' +
      '      ' + Object.keys((data.stats && data.languages) || {}).map(l => '<span class="chip">' + escapeHtml(l) + '</span>').join("") +
      '    </div>' +
      "  </div>" +
      "</div>";
    document.getElementById("score-card").innerHTML =
      '<div class="card score-card">' +
      '<div class="ring-wrap"><svg width="150" height="150" viewBox="0 0 150 150">' +
      '<defs><linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#6fc4f2"/><stop offset="100%" stop-color="#ff3b3b"/></linearGradient></defs>' +
      '<circle class="ring-bg" cx="75" cy="75" r="62"></circle>' +
      '<circle class="ring-fg" id="ringFg" cx="75" cy="75" r="62"></circle></svg>' +
      '<div class="ring-label"><b id="ringScore">0</b><span class="muted" style="font-size:0.62rem">PROOF</span></div></div>' +
      '<div class="badge" id="badgeEl" style="border-color:#6fc4f2;color:#6fc4f2">—</div>' +
      '<div class="muted" style="margin-top:10px;font-size:0.8rem">Proof score / Verified skill level</div>' +
      '<div id="scoreMeta" style="margin-top:14px;font-size:0.8rem"></div>' +
      "</div>";
    renderScore(document.getElementById("score-card"), data);
    renderRadar(document.getElementById("radar-wrap"), (data.graph || {}).axes || []);
    renderActivity(document.getElementById("activity-wrap"), data.stats);
    renderAuthorship(document.getElementById("authorship-wrap"), data.authorship);
    renderAxes(document.getElementById("axes-wrap"), data.graph);
    startChallenges();
  }

  function renderAuthorship(container, auth) {
    if (!container) return;
    if (!auth || auth.verdict === "Not enough commit history") {
      container.innerHTML = '<div class="card"><h3>AI vs human authorship</h3><p class="muted" style="font-size:.88rem">Not enough commit history to measure authorship signals.</p></div>';
      return;
    }
    const human = auth.human_pct, ai = auth.ai_pct, bot = auth.bot_pct;
    const tools = (auth.signals || []).filter(s => s.count > 0).map(s => '<span class="chip ai-chip">' + escapeHtml(s.label) + '</span>').join("");
    const cfg = (auth.config_files || []).map(c => '<span class="chip cfg-chip">' + escapeHtml(c) + '</span>').join("");
    const ev = (auth.evidence || []).slice(0, 5).map(e => '<li>' + escapeHtml(e) + '</li>').join("");
    container.innerHTML =
      '<div class="card auth-card">' +
      '  <div>' +
      '    <div class="auth-verdict">' + escapeHtml(auth.verdict) + '</div>' +
      '    <div class="auth-bar-wrap">' +
      '      <div class="auth-seg human" data-w="' + human + '" style="width:0%"></div>' +
      '      <div class="auth-seg ai" data-w="' + ai + '" style="width:0%"></div>' +
      (bot > 0 ? '<div class="auth-seg bot" data-w="' + bot + '" style="width:0%"></div>' : '') +
      '    </div>' +
      '    <div class="auth-legend">' +
      '      <span><i class="dot h"></i>Human-authored <b>' + human + '%</b></span>' +
      '      <span><i class="dot a"></i>AI-assisted <b>' + ai + '%</b></span>' +
      (bot > 0 ? '<span><i class="dot b"></i>Bots/CI <b>' + bot + '%</b></span>' : '') +
      '    </div>' +
      '    <div class="auth-tools" style="margin-top:12px">' + tools + cfg + '</div>' +
      '  </div>' +
      '  <div>' +
      '    <h3 style="margin-bottom:10px">Evidence trail</h3>' +
      '    <ul class="auth-evidence" style="margin:0;padding-left:16px">' + ev + '</ul>' +
      '    <div class="auth-disclaimer">' + escapeHtml(auth.disclaimer || "") + '</div>' +
      '  </div>' +
      '</div>';
    setTimeout(() => {
      container.querySelectorAll(".auth-seg").forEach(el => {
        el.style.width = (el.getAttribute("data-w") || 0) + "%";
      });
    }, 200);
  }

  function renderScore(cardEl, payload) {
    const proof_score = (payload && payload.proof_score) != null ? payload.proof_score : ((payload && payload.graph && payload.graph.avg) || 0);
    const badge = (payload && payload.badge) || "—";
    const badge_color = (payload && payload.badge_color) || "#6fc4f2";
    const circ = 2 * Math.PI * 62;
    const ring = document.getElementById("ringFg");
    if (ring) { ring.style.strokeDasharray = circ; ring.style.strokeDashoffset = circ * (1 - proof_score / 100); }
    const ringScore = document.getElementById("ringScore");
    if (ringScore) ringScore.textContent = Math.round(proof_score);
    const badgeEl = document.getElementById("badgeEl");
    if (badgeEl) { badgeEl.textContent = badge; badgeEl.style.borderColor = badge_color; badgeEl.style.color = badge_color; }
  }

  function renderRadar(container, axes) {
    if (!axes || !axes.length) { container.innerHTML = "<div class='card'>Not enough data.</div>"; return; }
    const size = 340, cx = 170, cy = 165, R = 100;
    const n = axes.length;
    const angle = i => -Math.PI / 2 + (i * 2 * Math.PI) / n;
    const pt = (i, r) => [cx + r * Math.cos(angle(i)), cy + r * Math.sin(angle(i))];
    let rings = "";
    for (let f = 1; f <= 4; f++) {
      const r = (R * f) / 4;
      let d = "";
      for (let i = 0; i < n; i++) { const p = pt(i, r); d += (i === 0 ? "M" : "L") + p[0].toFixed(1) + " " + p[1].toFixed(1); }
      rings += '<path d="' + d + 'Z" class="radar-ring" />';
    }
    const pts = axes.map((a, i) => { const p = pt(i, (a.score / 100) * R); return p[0].toFixed(1) + "," + p[1].toFixed(1); }).join(" ");
    const labels = axes.map((a, i) => {
      const p = pt(i, R + 24);
      return '<text x="' + Math.max(14, Math.min(size - 60, p[0])) + '" y="' + Math.max(12, Math.min(300, p[1])) + '" class="radar-label" text-anchor="middle" dominant-baseline="middle">' + escapeHtml(a.label) + '<tspan x="' + p[0] + '" dy="14" class="radar-score">' + a.score + "</tspan></text>";
    }).join("");
    container.innerHTML = '<div class="card radar-box"><svg viewBox="0 0 340 310">' + rings + '<polygon points="' + pts.trim() + '" class="radar-shape" />' + labels + "</svg></div>";
    const shape = container.querySelector(".radar-shape");
    if (shape) { shape.style.transformOrigin = cx + "px " + cy + "px"; shape.style.transform = "scale(0)"; setTimeout(() => { shape.style.transform = "scale(1)"; }, 80); }
  }

  function renderActivity(container, stats) {
    const months = (stats && stats.months) || [];
    if (!months.length) { container.innerHTML = '<div class="card"><div class="activity-title">Commit activity</div><div class="muted" style="font-size:.85rem">Not enough commit data.</div></div>'; return; }
    const max = Math.max(...months.map(m => m.count)) || 1;
    const bars = months.map(m => {
      const h = Math.max(3, Math.round((m.count / max) * 110));
      return '<div class="bar-col"><div class="bar" style="height:' + h + 'px"></div><span>' + m.key + '</span></div>';
    }).join("");
    container.innerHTML = '<div class="card"><div class="activity-title">Commit activity (last 6 months)</div><div class="bars">' + bars + "</div></div>";
  }

  function renderAxes(container, graph) {
    const axes = (graph && graph.axes) || [];
    if (!axes.length) { container.innerHTML = "<div class='card'>Not enough data.</div>"; return; }
    const rows = axes.map(a =>
      '<div class="axis-row"><div class="axis-head"><b>' + escapeHtml(a.label) + "</b><span>" + a.score + "/100</span></div>" +
      '<div class="bar"><i style="width:' + a.score + '%"></i></div>' +
      '<div class="axis-ev">' + escapeHtml((a.evidence || []).join(" ")) + "</div></div>"
    ).join("");
    container.innerHTML = '<div class="card"><h3 style="margin-bottom:16px">Skill axes</h3><div class="axes">' + rows + "</div></div>";
  }

  async function startChallenges() {
    const box = document.getElementById("challenges");
    box.innerHTML = '<div class="card"><div class="challenges-head"><h3>AI Micro-Challenges</h3><span class="muted">Generating from your code...</span></div><div class="loading-box" style="padding:30px 0"><div class="spinner"></div><p class="pulse">Reading your code</p></div></div>';
    const { res, data } = await api("/api/challenges", { method: "POST", body: JSON.stringify({ username: state.username }) });
    if (!res.ok) { box.innerHTML = '<div class="card"><h3>Challenges unavailable</h3><p class="muted">Run analysis first.</p></div>'; return; }
    state.challenges = data;
    renderChallenges(data);
  }

  function highlight(code) {
    const esc = String(code == null ? "" : code).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    const re = /(\/\/[^\n]*|#[^\n]*|\/\*[\s\S]*?\*\/)|("(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*')|\b(\d+(?:\.\d+)?)\b|\b([A-Za-z_][\w$]*)\b/g;
    let out = "", last = 0, m;
    while ((m = re.exec(esc)) !== null) {
      out += esc.slice(last, m.index);
      if (m[1]) out += '<span class="tk-com">' + m[1] + "</span>";
      else if (m[2]) out += '<span class="tk-str">' + m[2] + "</span>";
      else if (m[3]) out += '<span class="tk-num">' + m[3] + "</span>";
      else if (m[4]) out += '<span class="tk-kw">' + m[4] + "</span>";
      last = m.index + m[0].length;
    }
    out += esc.slice(last);
    return out.split("\n").map(l => '<div class="code-line">' + (l || "&nbsp;") + "</div>").join("");
  }

  function qCard(q) {
    const ctx = q.context ? '<div class="q-ctx">' + escapeHtml(q.context) + "</div>" : "";
    const code = q.code ? '<div class="code">' + highlight(q.code) + "</div>" : "";
    const exp = (q.expected_points || []).map(p => "<span>" + escapeHtml(p) + "</span>").join("");
    return '<div class="card q-card">' +
      '<div class="q-top"><span class="q-type">' + escapeHtml(q.type) + "</span><span class=\"q-diff\">Difficulty: " + escapeHtml(q.difficulty) + "</span></div>" +
      "<h4>" + escapeHtml(q.question) + "</h4>" + ctx + code +
      (exp ? '<div class="expected">Expected: ' + exp + "</div>" : "") +
      '<textarea class="textarea" data-qid="' + q.id + '" placeholder="Write your answer..."></textarea>' +
      "</div>";
  }

  function renderChallenges(gen) {
    state.challenges = gen;
    const box = document.getElementById("challenges");
    const src = (gen.source && gen.source.repo) ? gen.source.repo + ":" + gen.source.path : "";
    box.innerHTML =
      '<div class="card">' +
      '<div class="challenges-head"><h3>AI Micro-Challenges</h3><span class="muted">Engine: ' + escapeHtml(gen.engine || "local") + (src ? " · Source: " + escapeHtml(src) : "") + "</span></div>" +
      (gen.snippet_code ? '<div class="code">' + highlight(gen.snippet_code) + "</div>" : "") +
      '<div id="q-list"></div>' +
      '<button id="submit-answers" class="btn primary" style="margin-top:16px">Submit answers</button>' +
      "</div>";
    const qlist = document.getElementById("q-list");
    qlist.innerHTML = (gen.challenges || []).map(qCard).join("");
  }

  async function submitAnswers() {
    const answers = {};
    document.querySelectorAll(".q-card textarea").forEach(ta => {
      const id = ta.getAttribute("data-qid");
      if (id) answers[id] = ta.value;
    });
    const { res, data } = await api("/api/submit", { method: "POST", body: JSON.stringify({ username: state.username, answers }) });
    const box = document.getElementById("challenges");
    if (!res.ok) { box.innerHTML = '<div class="card"><h3>Submission failed</h3><p class="muted">' + ((data && data.error) || "Unknown error") + "</p></div>"; return; }
    state.proof = data;
    renderScore(document.getElementById("score-card"), data);
    box.innerHTML = renderSubmitHTML(data);
  }

  function renderSubmitHTML(proof) {
    const items = (proof.results || []).map(r =>
      '<div class="result-item"><div class="score-pill">' + r.score + "</div><div><b>" + escapeHtml(r.type) + '</b> <span class="muted" style="font-size:.8rem">Score: ' + r.score + '/10</span><div class="muted" style="font-size:.82rem;margin-top:4px">' + escapeHtml(r.feedback) + "</div></div></div>"
    ).join("");
    const path = ((proof.analysis && proof.analysis.learning_path) || []).map(s =>
      "<li><b>" + escapeHtml(s.title) + ":</b> " + escapeHtml(s.detail) + "</li>"
    ).join("");
    const badgeColor = proof.badge_color || "#6fc4f2";
    return '<div class="card">' +
      '<h3>Challenge results</h3>' +
      '<div class="result-score">' +
        '<div><div class="score-num" style="font-size:2.2rem">' + Math.round(proof.challenge_avg || 0) + '</div><span class="muted" style="font-size:.75rem">AVG SCORE</span></div>' +
        '<div><div class="score-num" style="font-size:2.2rem;color:' + badgeColor + '">' + Math.round(proof.proof_score || 0) + '</div><span class="muted" style="font-size:.75rem">PROOF SCORE</span></div>' +
        '<div><div class="score-num" style="font-size:2.2rem">' + (proof.badge || "") + '</div><span class="muted" style="font-size:.75rem">BADGE</span></div>' +
      "</div>" +
      items +
      (path ? '<div class="learning"><h4>Learning path</h4><ol>' + path + "</ol></div>" : "") +
      '<div style="margin-top:16px;display:flex;gap:10px;flex-wrap:wrap">' +
      '<button id="copy-link" class="btn ghost">Copy share link</button>' +
      '<button id="again-btn" class="btn ghost">Analyze another</button>' +
      "</div>" +
      "</div>";
  }

  function initPage() {
    // Preloader
    const pre = document.getElementById("preloader");
    if (pre) {
      setTimeout(() => {
        pre.classList.add("done");
        runCounters();
      }, 700);
    } else { runCounters(); }

    // Custom cursor
    const dot = document.getElementById("cursor-dot");
    const ring = document.getElementById("cursor-ring");
    if (dot && ring && window.matchMedia("(hover: hover)").matches) {
      let rx = 0, ry = 0, tx = 0, ty = 0;
      document.addEventListener("mousemove", e => {
        tx = e.clientX; ty = e.clientY;
        dot.style.left = tx + "px"; dot.style.top = ty + "px";
      });
      (function loop() {
        rx += (tx - rx) * 0.16; ry += (ty - ry) * 0.16;
        ring.style.left = rx + "px"; ring.style.top = ry + "px";
        requestAnimationFrame(loop);
      })();
      document.addEventListener("mouseover", e => {
        const interactive = e.target.closest("a, button, input, textarea, .chip, .card");
        ring.classList.toggle("hover", !!interactive);
      });
    }

    // Scroll reveals
    const revealEls = document.querySelectorAll(".reveal");
    if ("IntersectionObserver" in window && revealEls.length) {
      const io = new IntersectionObserver(entries => {
        entries.forEach(en => {
          if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
        });
      }, { threshold: 0.15 });
      revealEls.forEach(el => io.observe(el));
    } else {
      revealEls.forEach(el => el.classList.add("in"));
    }

    // Nav blur on scroll
    const nav = document.getElementById("nav");
    if (nav) {
      window.addEventListener("scroll", () => {
        nav.classList.toggle("scrolled", window.scrollY > 30);
      }, { passive: true });
    }
  }

  function runCounters() {
    document.querySelectorAll("[data-count]").forEach(el => {
      const target = parseInt(el.getAttribute("data-count") || "0", 10);
      const dur = 1100; const t0 = performance.now();
      (function tick(now) {
        const p = Math.min(1, (now - t0) / dur);
        const eased = 1 - Math.pow(1 - p, 3);
        el.textContent = Math.round(target * eased);
        if (p < 1) requestAnimationFrame(tick);
      })(t0);
    });
  }

  // Form handlers
  document.addEventListener("DOMContentLoaded", () => {
    initPage();
    const form = document.getElementById("analyze-form");
    const input = document.getElementById("username");
    const demoBtn = document.getElementById("demo-btn");
    if (form) {
      form.addEventListener("submit", e => {
        e.preventDefault();
        const u = (input.value || "").trim().replace(/^@/, "");
        if (!u) { toast("Enter a GitHub username first."); return; }
        runAnalysis(u.toLowerCase());
      });
    }
    if (demoBtn) demoBtn.addEventListener("click", () => runAnalysis("demo"));
  });

  // Delegated clicks
  document.addEventListener("click", e => {
    const t = e.target;
    if (!t || !t.id) return;
    if (t.id === "submit-answers") submitAnswers();
    else if (t.id === "copy-link") {
      navigator.clipboard.writeText(location.origin + "/p/" + state.username).then(() => toast("Share link copied!"));
    }
    else if (t.id === "again-btn") location.href = "/";
  });
})();