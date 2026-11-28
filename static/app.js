(function () {
  const state = { analysis: null, challenges: null, proof: null, username: "demo" };
  const SCORE_CARD_HTML = '<div class="card score-card">' +
    '<div class="ring-wrap"><svg width="150" height="150" viewBox="0 0 150 150">' +
      '<defs><linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#6fc4f2"/><stop offset="100%" stop-color="#ff3b3b"/></linearGradient></defs>' +
      '<circle class="ring-bg" cx="75" cy="75" r="62"></circle>' +
      '<circle class="ring-fg" id="ringFg" cx="75" cy="75" r="62"></circle></svg>' +
    '<div class="ring-label"><b id="ringScore">0</b><span class="muted" style="font-size:0.62rem">PROOF</span></div></div>' +
    '<div class="badge" id="badgeEl" style="border-color:#6fc4f2;color:#6fc4f2;margin-top:8px">—</div>' +
    '<div class="muted" style="margin-top:10px;font-size:0.8rem">Proof score / Verified skill level</div>' +
    '<div id="scoreMeta" style="margin-top:14px;font-size:0.82rem"></div>' +
    "</div>";


  async function api(path, opts) {
    let res = null;
    let data = null;
    try {
      res = await fetch(path, Object.assign({ headers: { "Content-Type": "application/json" } }, opts || {}));
      try { data = await res.json(); } catch (e) { data = null; }
    } catch (e) {
      return { res: { ok: false, status: 0 }, data: { error: "Network error: " + (e && e.message ? e.message : e) } };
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

  async function loadHealth() {
    const { res, data } = await api("/api/health");
    if (res.ok) { window.HEALTH = data; }
  }

  async function runAnalysis(username) {
    showView("results");
    setLoading(true, "Analyzing " + username + " on GitHub...");
    const btn = document.getElementById("analyze-btn");
    if (btn) { btn.disabled = true; btn.textContent = "Analyzing..."; }
    const { res, data } = await api("/api/analyze", { method: "POST", body: JSON.stringify({ username }) });
    setLoading(false);
    if (btn) { btn.disabled = false; btn.textContent = "Connect GitHub"; }
    if (!res.ok) { showView("home"); toast((data && data.error) || "Analysis failed. Please try again."); return null; }
    state.analysis = data;
    state.username = username;
    renderAnalysis(data);
    return data;
  }

  function renderAnalysis(data) {
    const profile = data.profile || {};
    const pcard = document.getElementById("profile-card");
    pcard.innerHTML =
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
      '      ' + Object.keys((data.stats && data.languages) || {}).map(function (l) { return '<span class="chip">' + escapeHtml(l) + '</span>'; }).join("") +
      '    </div>' +
      "  </div>" +
      "</div>";
    document.getElementById("score-card").innerHTML = SCORE_CARD_HTML;
    renderScore(document.getElementById("score-card"), data);
    renderRadar(document.getElementById("radar-wrap"), (data.graph || {}).axes || []);
    renderActivity(document.getElementById("activity-wrap"), data.stats);
    renderAuthorship(document.getElementById("authorship-wrap"), data.authorship);
    renderAxes(document.getElementById("axes-wrap"), data.graph);
    startChallenges(data);
  }

  function renderAuthorship(container, auth) {
    if (!container) return;
    if (!auth || auth.verdict === "Not enough commit history") {
      container.innerHTML = '<div class="card"><h3 style="margin-bottom:8px">AI vs human authorship</h3><p class="muted" style="font-size:.88rem">Not enough commit history to measure authorship signals.</p></div>';
      return;
    }
    const human = auth.human_pct, ai = auth.ai_pct, bot = auth.bot_pct;
    const AI_TOOL_LABELS = ["GitHub Copilot", "Copilot CLI", "GitHub Copilot CLI", "Claude Code", "Cursor Agent", "Devin", "OpenAI Codex", "Sourcegraph Amp", "Windsurf", "Gemini", "Sourcegraph Cody"];
    const tools = (auth.signals || []).filter(function (s) { return AI_TOOL_LABELS.indexOf(s.label) >= 0; })
      .map(function (s) { return '<span class="chip ai-chip">' + escapeHtml(s.label) + (s.count > 1 ? ' x' + s.count : '') + '</span>'; }).join("");
    const cfg = (auth.config_files || []).map(function (c) { return '<span class="chip cfg-chip">' + escapeHtml(c) + '</span>'; }).join("");
    const ev = (auth.evidence || []).slice(0, 5).map(function (e) { return '<li>' + escapeHtml(e) + '</li>'; }).join("");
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
    // animate the segmented bar
    setTimeout(function () {
      container.querySelectorAll(".auth-seg").forEach(function (el) {
        el.style.width = (el.getAttribute("data-w") || 0) + "%";
      });
    }, 120);
  }

  function renderScore(cardEl, payload) {
    let proof_score = (payload && payload.proof_score) != null ? payload.proof_score : ((payload && payload.graph && payload.graph.avg) || 0);
    let badge = (payload && payload.badge) || "—";
    let badge_color = (payload && payload.badge_color) || "#6fc4f2";
    let challenge_avg = (payload && payload.challenge_avg) != null ? payload.challenge_avg : null;
    if (payload && payload.proof_score != null) {
      // post-submission payload
    }
    const circ = 2 * Math.PI * 62;
    const ring = document.getElementById("ringFg");
    const ringScore = document.getElementById("ringScore");
    const badgeEl = document.getElementById("badgeEl");
    const scoreEl = document.getElementById("scoreNum");
    if (ring) { ring.style.strokeDasharray = circ; ring.style.strokeDashoffset = circ * (1 - proof_score / 100); }
    if (ringScore) ringScore.textContent = Math.round(proof_score);
    if (scoreEl) scoreEl.textContent = Math.round(proof_score);
    if (badgeEl) { badgeEl.textContent = badge; badgeEl.style.borderColor = badge_color; badgeEl.style.color = badge_color; }
    const meta = document.getElementById("scoreMeta");
    if (meta) {
      meta.innerHTML = '<div><b style="font-size:1.4rem;background:linear-gradient(90deg,#6fc4f2,#ff3b3b);-webkit-background-clip:text;background-clip:text;color:transparent">' + Math.round(proof_score) + '</b> <span class="muted" style="font-size:.8rem">PROOF SCORE</span></div>'
        + '<div class="muted" style="font-size:.8rem;margin-top:6px">Challenge average: ' + (challenge_avg == null ? "—" : challenge_avg) + " · Source: " + ((payload && payload.source) || (payload && payload.meta && payload.meta.source) || (payload && payload.analysis && payload.analysis.meta && payload.analysis.meta.source) || "unknown") + "</div>";
    }
    return proof_score;
  }

  function renderRadar(container, axes) {
    if (!axes || !axes.length) { container.innerHTML = "<div class='card'>Not enough data.</div>"; return; }
    const size = 340, cx = 170, cy = 165, R = 100;
    const n = axes.length;
    const angle = function (i) { return -Math.PI / 2 + (i * 2 * Math.PI) / n; };
    const pt = function (i, r) { return [cx + r * Math.cos(angle(i)), cy + r * Math.sin(angle(i))]; };
    let rings = "";
    for (let f = 1; f <= 4; f++) {
      const r = (R * f) / 4;
      let d = "";
      for (let i = 0; i < n; i++) { const p = pt(i, r); d += (i === 0 ? "M" : "L") + p[0].toFixed(1) + " " + p[1].toFixed(1); }
      rings += '<path d="' + d + 'Z" class="radar-ring" />';
    }
    let pts = "";
    axes.forEach(function (a, i) { const p = pt(i, (a.score / 100) * R); pts += p[0].toFixed(1) + "," + p[1].toFixed(1) + " "; });
    let labels = "";
    axes.forEach(function (a, i) {
      const p = pt(i, R + 24);
      labels += '<text x="' + Math.max(14, Math.min(size - 60, p[0])) + '" y="' + Math.max(12, Math.min(300, p[1])) + '" class="radar-label" text-anchor="middle" dominant-baseline="middle">' + escapeHtml(a.label) + '<tspan x="' + p[0] + '" dy="14" class="radar-score">' + a.score + "</tspan></text>";
    });
    container.innerHTML = '<div class="radar-box"><svg viewBox="0 0 340 310">' + rings + '<polygon points="' + pts.trim() + '" class="radar-shape" />' + labels + "</svg></div>";
    const shape = container.querySelector(".radar-shape");
    if (shape) { shape.style.transformOrigin = cx + "px " + cy + "px"; shape.style.transform = "scale(0)"; setTimeout(function () { shape.style.transform = "scale(1)"; }, 60); }
  }

  function renderActivity(container, stats) {
    const months = (stats && stats.months) || [];
    if (!months.length) { container.innerHTML = '<div class="card"><div class="activity-title">Commit activity</div><div class="muted" style="font-size:.85rem">Not enough commit data.</div></div>'; return; }
    const max = Math.max.apply(null, months.map(function (m) { return m.count; })) || 1;
    let bars = '<div class="bars">';
    months.forEach(function (m) { const h = Math.max(3, Math.round((m.count / max) * 110)); bars += '<div class="bar-col"><div class="bar" style="height:' + h + 'px"></div><span>' + m.key + '</span></div>'; });
    bars += "</div>";
    container.innerHTML = '<div class="card"><div class="activity-title">Commit activity (last 6 months)</div>' + bars + "</div>";
  }

  function renderAxes(container, graph) {
    const axes = (graph && graph.axes) || [];
    if (!axes.length) { container.innerHTML = "<div class='card'>Not enough data.</div>"; return; }
    let rows = "";
    axes.forEach(function (a) {
      rows += '<div class="axis-row"><div class="axis-head"><b>' + escapeHtml(a.label) + "</b><span>" + a.score + "/100</span></div>" +
        '<div class="bar"><i style="width:' + a.score + '%"></i></div>' +
        '<div class="axis-ev">' + escapeHtml((a.evidence || []).join(" ")) + "</div></div>";
    });
    container.innerHTML = '<div class="card"><h3 style="margin-bottom:16px">Skill axes</h3><div class="axes">' + rows + "</div></div>";
  }

  async function startChallenges() {
    const box = document.getElementById("challenges");
    box.innerHTML = '<div class="card"><div class="challenges-head"><h3>AI Micro-Challenges</h3><span class="muted">Generating from your code...</span></div><div class="loading-box" style="padding:30px 0"><div class="spinner"></div><p class="pulse">Reading your code</p></div></div>';
    const { res, data } = await api("/api/challenges", { method: "POST", body: JSON.stringify({ username: state.username }) });
    if (!res.ok) { box.innerHTML = '<div class="card"><h3>Challenges unavailable</h3><p class="muted">Run /api/analyze first, or try the live demo.</p></div>'; return; }
    state.challenges = data;
    renderChallenges(data);
  }

  function highlight(code) {
    const esc = String(code == null ? "" : code).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    const re = /(\/\/[^\n]*|#[^\n]*|\/\*[\s\S]*?\*\/)|("(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|`(?:[^`\\]|\\.)*`)|\b(\d+(?:\.\d+)?)\b|\b([A-Za-z_][\w$]*)\b/g;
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
    return out.split("\n").map(function (l) { return '<div class="code-line">' + (l || "&nbsp;") + "</div>"; }).join("");
  }

  function qCard(q) {
    const ctx = q.context ? '<div class="q-ctx">' + escapeHtml(q.context) + "</div>" : "";
    const code = q.code ? '<div class="code">' + highlight(q.code) + "</div>" : "";
    const exp = (q.expected_points || []).map(function (p) { return '<span>' + escapeHtml(p) + "</span>"; }).join("");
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
    let html = "";
    (gen.challenges || []).forEach(function (q) { html += qCard(q); });
    qlist.innerHTML = html;
  }

  async function submitAnswers() {
    const answers = {};
    document.querySelectorAll(".q-card textarea").forEach(function (ta) {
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
    const results = proof.results || [];
    let items = "";
    results.forEach(function (r) {
      items += '<div class="result-item"><div class="score-pill">' + r.score + "</div><div><b>" + escapeHtml(r.type) + "</b> <span class=\"muted\" style=\"font-size:.8rem\">Score: " + r.score + "/10</span><div class=\"muted\" style=\"font-size:.82rem;margin-top:4px\">" + escapeHtml(r.feedback) + "</div></div></div>";
    });
    let path = "";
    (proof.analysis && proof.analysis.learning_path || []).forEach(function (s) {
      path += '<li><b>' + escapeHtml(s.title) + ":</b> " + escapeHtml(s.detail) + "</li>";
    });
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

  document.addEventListener("DOMContentLoaded", async function () {
    await loadHealth();
    initAnimations();
    const form = document.getElementById("analyze-form");
    const input = document.getElementById("username");
    const demoBtn = document.getElementById("demo-btn");
    if (form) {
      form.addEventListener("submit", function (e) {
        e.preventDefault();
        const u = (input.value || "").trim().replace(/^@/, "");
        if (!u) { toast("Enter a GitHub username first."); return; }
        runAnalysis(u.toLowerCase());
      });
    }
    if (demoBtn) { demoBtn.addEventListener("click", function () { runAnalysis("demo"); }); }
  });

  // Delegated clicks: the challenge/result buttons are created dynamically.
  document.addEventListener("click", function (e) {
    const t = e.target;
    if (!t || !t.id) return;
    if (t.id === "submit-answers") { submitAnswers(); }
    else if (t.id === "copy-link") {
      navigator.clipboard.writeText(location.origin + "/p/" + state.username).then(function () { toast("Share link copied!"); });
    }
    else if (t.id === "again-btn") { location.href = "/"; }
  });

  /* ============ INTERACTION LAYER (techfest-style) ============ */
  function initAnimations() {
    // 1) Preloader
    const pre = document.getElementById("preloader");
    if (pre) {
      setTimeout(function () {
        pre.classList.add("done");
        runCounters();
        animateHero();
      }, 900);
    } else { runCounters(); }

    // 2) Custom cursor
    const dot = document.getElementById("cursor-dot");
    const ring = document.getElementById("cursor-ring");
    if (dot && ring && window.matchMedia("(hover: hover)").matches) {
      let rx = 0, ry = 0, tx = 0, ty = 0;
      document.addEventListener("mousemove", function (e) {
        tx = e.clientX; ty = e.clientY;
        dot.style.left = tx + "px"; dot.style.top = ty + "px";
      });
      (function loop() {
        rx += (tx - rx) * 0.16; ry += (ty - ry) * 0.16;
        ring.style.left = rx + "px"; ring.style.top = ry + "px";
        requestAnimationFrame(loop);
      })();
      document.addEventListener("mouseover", function (e) {
        const interactive = e.target.closest("a, button, input, textarea, .chip, .card");
        ring.classList.toggle("hover", !!interactive);
      });
    }

    // 3) Scroll reveals
    const revealEls = document.querySelectorAll(".reveal");
    if ("IntersectionObserver" in window && revealEls.length) {
      const io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
        });
      }, { threshold: 0.15 });
      revealEls.forEach(function (el) { io.observe(el); });
    } else {
      revealEls.forEach(function (el) { el.classList.add("in"); });
    }

    // 4) Nav blur on scroll
    const nav = document.getElementById("nav");
    if (nav) {
      window.addEventListener("scroll", function () {
        nav.classList.toggle("scrolled", window.scrollY > 30);
      }, { passive: true });
    }

    // 5) Hero parallax on orbs
    const orbs = document.querySelectorAll(".bg-orb");
    if (orbs.length) {
      window.addEventListener("mousemove", function (e) {
        const x = (e.clientX / window.innerWidth - 0.5);
        const y = (e.clientY / window.innerHeight - 0.5);
        orbs.forEach(function (o, i) {
          const d = (i + 1) * 14;
          o.style.transform = "translate(" + (x * d) + "px," + (y * d) + "px)";
        });
      }, { passive: true });
    }

    // 6) Cinematic scroll (techfest-style): pin, snap, reveal
    initCinematicScroll();
  }

  function initCinematicScroll() {
    const sections = document.querySelectorAll(".cinematic-section");
    const dots = document.querySelectorAll(".cdot");
    const progressBar = document.querySelector(".cinematic-progress i");
    const cinematic = document.getElementById("cinematic");
    if (!sections.length || !cinematic) return;

    let currentIdx = 0;
    let isScrolling = false;
    let scrollTimeout = null;
    const sectionHeight = window.innerHeight;

    // Smooth scroll to section
    function scrollToSection(idx) {
      if (idx < 0 || idx >= sections.length) return;
      isScrolling = true;
      const target = sections[idx];
      target.scrollIntoView({ behavior: "smooth", block: "start" });
      // Reset scroll lock after animation
      clearTimeout(scrollTimeout);
      scrollTimeout = setTimeout(function () { isScrolling = false; }, 800);
    }

    // Dot navigation
    document.querySelectorAll(".cdot").forEach(function (dot) {
      dot.addEventListener("click", function () {
        const idx = parseInt(dot.getAttribute("data-goto") || "0", 10);
        scrollToSection(idx);
      });
    });

    // Scroll progress + section detection + snap
    let ticking = false;
    function onScroll() {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function () {
        const scrollY = window.scrollY;
        const docHeight = document.documentElement.scrollHeight - window.innerHeight;
        const progress = docHeight > 0 ? Math.min(Math.max(scrollY / docHeight, 0), 1) : 0;

        // Progress bar
        if (progressBar) progressBar.style.width = (progress * 100) + "%";

        // Determine which section is most centered
        let bestIdx = 0;
        let bestDist = Infinity;
        sections.forEach(function (s, i) {
          const rect = s.getBoundingClientRect();
          const center = rect.top + rect.offsetHeight / 2;
          const dist = Math.abs(center - window.innerHeight / 2);
          if (dist < bestDist) { bestDist = dist; bestIdx = i; }
        });

        // Update visibility states
        sections.forEach(function (s, i) {
          s.classList.toggle("is-visible", i === bestIdx);
          s.classList.toggle("is-past", i < bestIdx);
          s.classList.remove("is-visible", i > bestIdx && "is-future"); // cleanup
          if (i > bestIdx) s.classList.add("is-future");
        });
        dots.forEach(function (d, i) { d.classList.toggle("active", i === bestIdx); });

        // Scroll snap: when user stops scrolling near a section boundary, snap to it
        if (!isScrolling && bestIdx !== currentIdx) {
          const currentSection = sections[currentIdx];
          const nextSection = sections[bestIdx];
          const currentRect = currentSection.getBoundingClientRect();
          const nextRect = nextSection.getBoundingClientRect();
          const viewportCenter = window.innerHeight / 2;

          // If we're close to a section boundary and moving toward it, snap
          const currentDist = Math.abs(currentRect.top + currentRect.height / 2 - viewportCenter);
          const nextDist = Math.abs(nextRect.top + nextRect.height / 2 - viewportCenter);

          if (nextDist < currentDist * 0.6 && Math.abs(scrollY - window.lastScrollY || 0) < 5) {
            // User has settled near a new section
            currentIdx = bestIdx;
          }
        }

        currentIdx = bestIdx;
        ticking = false;
      }

    // Track scroll velocity for snap detection
    let lastScrollY = window.scrollY;
    let lastScrollTime = Date.now();
    window.addEventListener("scroll", function () {
      const now = Date.now();
      const deltaY = window.scrollY - lastScrollY;
      const deltaT = now - lastScrollTime;
      window.scrollVelocity = deltaT > 0 ? Math.abs(deltaY) / deltaT : 0;
      lastScrollY = window.scrollY;
      lastScrollTime = now;
      onScroll();
    }, { passive: true });

    // Keyboard navigation
    window.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown" || e.key === "PageDown") {
        e.preventDefault();
        scrollToSection(Math.min(currentIdx + 1, sections.length - 1));
      } else if (e.key === "ArrowUp" || e.key === "PageUp") {
        e.preventDefault();
        scrollToSection(Math.max(currentIdx - 1, 0));
      }
    });

    // Parallax layers
    const layers = document.querySelectorAll(".parallax-layer[data-speed]");
    if (layers.length) {
      window.addEventListener("scroll", function () {
        const scrollY = window.scrollY;
        layers.forEach(function (layer) {
          const speed = parseFloat(layer.getAttribute("data-speed")) || 0.1;
          const y = scrollY * speed;
          layer.style.transform = "translate3d(0, " + y + "px, 0)";
        });
      }, { passive: true });
    }

    // Initial state
    onScroll();
  }

  function runCounters() {
    document.querySelectorAll("[data-count]").forEach(function (el) {
      const target = parseInt(el.getAttribute("data-count") || "0", 10);
      const suffix = el.getAttribute("data-suffix") || "";
      const dur = 1100; const t0 = performance.now();
      (function tick(now) {
        const p = Math.min(1, (now - t0) / dur);
        const eased = 1 - Math.pow(1 - p, 3);
        el.textContent = Math.round(target * eased) + suffix;
        if (p < 1) requestAnimationFrame(tick);
      })(t0);
    });
  }

  function animateHero() {
    const badge = document.querySelector(".hero-badge");
    const h1 = document.querySelector(".hero h1");
    const lede = document.querySelector(".lede");
    const form = document.querySelector(".analyze-form");
    const seq = [[badge, 0], [h1, 90], [lede, 260], [form, 380]];
    seq.forEach(function (pair) {
      const el = pair[0], delay = pair[1];
      if (!el) return;
      el.style.opacity = 0;
      el.style.transform = el === h1 ? "translateY(22px)" : "translateY(14px)";
      el.style.transition = "opacity .8s ease " + delay + "ms, transform .8s cubic-bezier(.22,1,.36,1) " + delay + "ms";
      requestAnimationFrame(function () {
        el.style.opacity = 1; el.style.transform = "none";
      });
    });
  }
})();
