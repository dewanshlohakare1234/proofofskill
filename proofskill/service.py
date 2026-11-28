import re
import datetime
from proofskill import github_api, analyze, store, challenges, demo, authorship


BADGES = [
    {"name": "Platinum", "min": 85, "color": "#6fc4f2"},
    {"name": "Gold", "min": 70, "color": "#ffd166"},
    {"name": "Silver", "min": 55, "color": "#a0aec0"},
    {"name": "Bronze", "min": 0, "color": "#ff8a5c"},
]


def normalize_username(raw):
    s = (raw or "").strip().lstrip("@")
    rest = s
    if "://" in rest:
        rest = rest.split("://", 1)[1]
    # Drop URL fragments (#readme) and query strings (?tab=readme) — not part of the path.
    rest = rest.split("#", 1)[0].split("?", 1)[0]
    if rest.lower().startswith("www."):
        rest = rest[4:]
    if rest.lower().startswith("github.com"):
        parts = [p for p in rest[len("github.com"):].split("/") if p]
        if parts and parts[0].lower() not in ("orgs", "sponsors", "settings", "notifications"):
            if len(parts) >= 2 and parts[1]:
                # removesuffix eats the whole ".git" only; rstrip(".git") would eat trailing letters like the 't' in "react".
                return parts[0].lower() + "/" + parts[1].removesuffix(".git")
            return parts[0].lower()
    return s.lower()


def pick_snippet(files, patterns):
    # Prefer Python (readable, AST-analyzable, and what challenges are grounded in),
    # then the richest patterns, then bigger files.
    LANG_PRIORITY = {"python": 10, "go": 7, "java": 6, "typescript": 4, "javascript": 3}
    candidates = [f for f in files if f.get("content") and f.get("language") in LANG_PRIORITY]
    scored = []
    for f in candidates:
        score = LANG_PRIORITY.get(f.get("language"), 0)
        content = (f.get("content") or "").lower()
        if patterns.get("async") and any(k in content for k in ("async", "await", "mutex", "lock", "goroutine", "promise")):
            score += 4
        if patterns.get("testing") and "test" in (f.get("path") or "").lower():
            score += 2
        if patterns.get("error_handling") and ("try" in content or "except" in content or "catch" in content):
            score += 2
        score += min(3, len(f.get("content") or "") / 4000)
        scored.append((score, f))
    scored.sort(key=lambda x: -x[0])
    return scored[0][1] if scored else None


def build_stats(signals):
    commits = signals.get("commits") or []
    months = []
    buckets = {}
    now = datetime.datetime.now(datetime.timezone.utc)
    for c in commits:
        d = c.get("date") or ""
        try:
            dt = datetime.datetime.fromisoformat((d or "").replace("Z", "+00:00"))
            key = (dt.year, dt.month)
            buckets[key] = buckets.get(key, 0) + 1
        except Exception:
            pass
    base_m = now.year * 12 + (now.month - 1)
    for i in range(5, -1, -1):
        m = base_m - i
        months.append({"key": "%04d-%02d" % (m // 12, (m % 12) + 1), "count": buckets.get((m // 12, (m % 12) + 1), 0)})
    return {
        "commits": len(commits),
        "prs": int(signals.get("prs") or 0),
        "languages": signals.get("languages") or {},
        "active_days": len({c.get("date")[:10] for c in commits if c.get("date")}),
        "months": months,
    }


def run(username):
    username = normalize_username(username)
    if username.lower() == "demo":
        signals = demo.build_signals()
        source = "demo"
    elif "/" in username:
        owner, repo = username.split("/", 1)
        signals = github_api.collect_repo(owner, repo)
        source = "repo"
    else:
        signals = github_api.collect(username)
        source = "github"
    graph = analyze.build_graph(signals)
    snippet = pick_snippet(signals.get("files") or [], graph.get("patterns") or {})
    auth = authorship.analyze_authorship(signals)
    analysis = {
        "username": username,
        "profile": signals.get("profile") or {},
        "stats": build_stats(signals),
        "graph": graph,
        "gaps": graph.get("gaps") or [],
        "learning_path": graph.get("learning_path") or [],
        "strengths": graph.get("strengths") or [],
        "patterns": graph.get("patterns") or {},
        "snippet": snippet,
        "authorship": auth,
        "repo_names": signals.get("repo_names") or [],
        "readme": signals.get("readme") or "",
        "warnings": signals.get("warnings") or [],
        "meta": {"source": source, "analyzed_at": datetime.datetime.now(datetime.timezone.utc).isoformat()},
    }
    return analysis


def build_proof(analysis, sub):
    graph_avg = analysis.get("graph", {}).get("avg") or 0
    ch_avg = sub.get("challenge_avg") or 0
    ch_norm = ch_avg / 10.0 if ch_avg else 0
    graph_norm = graph_avg / 100.0 if graph_avg else 0
    proof = int(round(100 * (0.65 * graph_norm + 0.35 * ch_norm)))
    badge = "Platinum"
    color = "#6fc4f2"
    for b in BADGES:
        if proof >= b["min"]:
            badge, color = b["name"], b["color"]
    return {
        "proof_score": proof,
        "badge": badge,
        "badge_color": color,
        "challenge_avg": ch_avg,
        "results": sub.get("results") or [],
        "verified": True,
        "commit_verified": True,
        "strengths": analysis.get("strengths") or [],
        "gaps": analysis.get("gaps") or [],
        "authorship": analysis.get("authorship") or {},
        "analysis": analysis,
    }
