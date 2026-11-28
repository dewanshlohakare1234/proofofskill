(function () {
  function escapeHtml(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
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
  function render() {
    const dataEl = document.getElementById("proof-data");
    const resEl = document.getElementById("proof-result");
    let data = null;
    let result = null;
    try { data = dataEl ? JSON.parse(dataEl.textContent) : null; } catch (e) { data = null; }
    try { result = resEl ? JSON.parse(resEl.textContent) : null; } catch (e) { result = null; }
    const root = document.getElementById("profile-root");
    if (!data) {
      root.innerHTML = '<div class="card" style="padding:60px;text-align:center;margin-top:40px"><h2>No public proof yet</h2><p class="muted" style="margin:12px 0 22px">This developer has not generated a verified profile yet.</p><a class="btn primary" href="/">Analyze a GitHub profile</a></div>';
      return;
    }
    const username = data.username;
    const proofScore = (result && result.proof_score) != null ? result.proof_score : ((data.graph && data.graph.avg) || 0);
    const badge = (result && result.badge) || "—";
    const badgeColor = (result && result.badge_color) || "#6fc4f2";
    const challengeAvg = (result && result.challenge_avg) != null ? result.challenge_avg : null;
    const sources = (data.files || []).map(function (f) { return f.repo + ":" + f.path; }).join(", ");

    const axesHtml = (data.graph.axes || []).map(function (a) {
      const ev = (a.evidence || []).join(" ");
      return '<div class="axis-row"><div class="axis-head"><b>' + escapeHtml(a.label) + '</b><span>' + a.score + '/100</span></div><div class="bar"><i style="width:' + a.score + '%"></i></div><div class="axis-ev">' + escapeHtml(ev) + '</div></div>';
    }).join("");

    const resultsHtml = (result && result.results) ? result.results.map(function (r) {
      const fb = escapeHtml(r.feedback);
      const ty = escapeHtml(r.type);
      const sc = r.score;
      return '<div class="result-item"><div class="score-pill">' + sc + '</div><div><b>' + ty + '</b> <span class="muted" style="font-size:.8rem">Score: ' + sc + '/10</span><div class="muted" style="font-size:.82rem;margin-top:4px">' + fb + '</div></div></div>';
    }).join("") : "";

    root.innerHTML =
      '<div class="grid-top">' +
      '<div class="card profile-card">' +
      '  <img class="avatar" src="' + ((data.profile || {}).avatar_url) + '" alt="avatar">' +
      '  <div style="flex:1;min-width:0">' +
      '    <h2>' + escapeHtml((data.profile || {}).name || username) + '</h2>' +
      '    <div class="muted">@' + escapeHtml(username) + '</div>' +
      '    <p class="bio">' + escapeHtml((data.profile || {}).bio || '') + '</p>' +
      '    <div class="chips"><span class="chip">' + ((data.profile || {}).public_repos || 0) + ' repos</span><span class="chip">' + ((data.stats || {}).commits || 0) + ' commits</span><span class="chip">' + ((data.stats || {}).prs || 0) + ' PRs</span></div>' +
      '  </div>' +
      '</div>' +
      '<div class="card score-card">' +
      '  <div class="score-num" style="font-size:3rem">' + Math.round(proofScore) + '</div>' +
      '  <div class="muted" style="font-size:0.78rem;margin-bottom:10px">PROOF SCORE</div>' +
      '  <div class="badge-big" style="border-color:' + badgeColor + ';color:' + badgeColor + ';border:1px solid">' + escapeHtml(badge) + '</div>' +
      '  <div class="muted" style="font-size:0.8rem;margin-top:10px">Challenge avg: ' + (challengeAvg == null ? '—' : challengeAvg) + ' · Verified via real code</div>' +
      '  </div>' +
      '</div>' +
      '<div class="grid-2"><div id="p-radar"></div><div id="p-activity"></div></div>' +
      '<div id="p-axes"></div>' +
      '<div class="card"><h3 style="margin-bottom:12px">Challenge evidence</h3>' + (resultsHtml || '<p class="muted">No challenges completed yet.</p>') + '</div>' +
      '<div class="card"><h3 style="margin-bottom:12px">Source code inspected</h3><div class="muted" style="font-size:0.85rem;word-break:break-all">' + escapeHtml(sources) + '</div></div>';

    renderRadar(document.getElementById("p-radar"), (data.graph || {}).axes || []);
    renderActivity(document.getElementById("p-activity"), data.stats);
    document.getElementById("p-axes").innerHTML = '<div class="card"><h3 style="margin-bottom:14px">Skill axes</h3><div class="axes">' + axesHtml + '</div></div>';
  }
  document.addEventListener("DOMContentLoaded", render);
})();
