import json
import re
import requests
from proofskill import config
from proofskill.analyze import detect_patterns


class AiError(Exception):
    pass


def _extract_json(text):
    if not text:
        return {}
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end - start < 2:
        return {}
    try:
        return json.loads(text[start:end + 1])
    except Exception:
        return {}


WORKING_MODEL = {}


def _gemini_call(provider, prompt, timeout):
    model = provider["model"]
    url = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent?key=%s" % (model, provider["key"])
    payload = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json"}}
    r = requests.post(url, json=payload, timeout=timeout)
    if r.status_code != 200:
        raise AiError("gemini_error_%d" % r.status_code)
    data = r.json() or {}
    parts = data.get("candidates") or [{}]
    content = parts[0].get("content") or {}
    txt = content.get("parts") or [{}]
    text = txt[0].get("text") or "" if isinstance(txt, list) else str(txt)
    return _extract_json(text)


def _ai_call(provider, prompt):
    if provider["name"] == "gemini":
        # Remember the first model that worked so later requests skip the dead/overloaded ones.
        cached = WORKING_MODEL.get("gemini")
        models = [cached] if cached else (provider.get("models") or [provider["model"]])[:3]
        last = None
        for model in models:
            if not model:
                continue
            p = dict(provider)
            p["model"] = model
            try:
                out = _gemini_call(p, prompt, 20)
                WORKING_MODEL["gemini"] = model
                return out
            except AiError as e:
                last = e
                continue
            except Exception as e:
                last = e
                continue
        raise last or AiError("gemini_no_models")
    url = "https://openrouter.ai/api/v1/chat/completions"
    payload = {"model": provider["model"], "messages": [{"role": "user", "content": prompt}], "temperature": 0.2}
    r = requests.post(url, json=payload, headers={"Authorization": "Bearer " + provider["key"], "HTTP-Referer": "https://proofofskill.dev", "X-Title": "ProofOfSkill"}, timeout=60)
    if r.status_code != 200:
        raise AiError("openrouter_error_%d" % r.status_code)
    data = r.json() or {}
    choices = data.get("choices") or [{}]
    message = choices[0].get("message") or {}
    return _extract_json(message.get("content") or "")


def build_challenge_prompt(username, snippet, patterns, stats, analysis=None):
    code = snippet.get("content") or ""
    repo_ctx = ""
    if analysis:
        repos = (analysis.get("repo_names") or [])[:5]
        readme = (analysis.get("readme") or "")[:800]
        if repos:
            repo_ctx += "Repositories analyzed: %s\n" % ", ".join(repos)
        if readme:
            repo_ctx += "README excerpt:\n%s\n" % readme
    has_code = bool(code.strip())
    code_block = ("Code:\n```\n%s\n```\n" % code) if has_code else ""
    guidance = (
        "Rules for the questions:\n"
        "- EASY questions only: one concept each, answerable in 1-3 sentences by someone who wrote this code.\n"
        "- Reference the developer's OWN names: exact function/class/identifier names from the snippet (e.g. \"your `_worker` method\", \"your `submit` function\").\n"
        "- Never ask trivia that needs external knowledge (no framework history, no Big-O lectures, no 'what does HTTP stand for').\n"
        "- Ask what the code DOES and WHY, not what it's called.\n"
    )
    if not has_code:
        guidance += (
            "- This repo has no analyzable code (docs/config only). Ask about the PROJECT instead: "
            "its purpose, workflow, or design choices visible in the README excerpt.\n"
        )
    return (
        "You are ProofOfSkill. You write micro-challenges against a developer's OWN real code.\n"
        "GitHub user: " + str(username) + "\n"
        "Snippet location: " + str(snippet.get("repo")) + ":" + str(snippet.get("path")) + " (language: " + str(snippet.get("language")) + ")\n"
        "Detected patterns: " + json.dumps(patterns) + "\n"
        + repo_ctx + "\n"
        + code_block + "\n"
        "Write exactly 3 micro-challenges as strict JSON (no markdown, no extra text):\n"
        '{"challenges":[{"type":"explain","difficulty":"easy","question":"...","context":"...","code":"...","expected_points":["..."]}]}\n'
        "Types allowed: explain, find_bug, predict, improve.\n"
        + guidance
    )


def local_generate(username, snippet, patterns, stats):
    code = snippet.get("content") or ""
    challenges = []
    counter = [0]
    def add(t, d, q, ctx, pts):
        counter[0] += 1
        challenges.append({"id": counter[0], "type": t, "difficulty": d, "question": q, "context": ctx, "code": code, "expected_points": pts})
    if patterns.get("async"):
        add("explain", "easy", "Why did this developer choose async/await here? What problem does it solve?", "Snippet from %s:%s" % (snippet.get("repo"), snippet.get("path")), ["event loop", "non-blocking", "io bound", "ordering"])
    if patterns.get("testing"):
        add("improve", "medium", "How would you safely unit test this behavior, including edge cases?", "Snippet from %s:%s" % (snippet.get("repo"), snippet.get("path")), ["unit test", "mock", "edge case", "fixture"])
    if patterns.get("error_handling"):
        add("find_bug", "medium", "Where could unhandled errors crash this code, and how would you recover from it?", "Snippet from %s:%s" % (snippet.get("repo"), snippet.get("path")), ["try/except", "error handling", "logging", "retry"])
    if len(challenges) < 3:
        add("predict", "easy", "Predict what this code returns for empty or malformed input, and why.", "Snippet from %s:%s" % (snippet.get("repo"), snippet.get("path")), ["edge cases", "validation", "defaults"])
    if len(challenges) < 3:
        add("improve", "medium", "Suggest one concrete improvement to this implementation.", "Snippet from %s:%s" % (snippet.get("repo"), snippet.get("path")), ["performance", "readability", "abstraction"])
    return {"challenges": challenges, "engine": "local", "source": {"repo": snippet.get("repo"), "path": snippet.get("path")}, "snippet_code": code}


ALLOWED_TYPES = ("explain", "find_bug", "predict", "improve")


def normalize_ai_challenges(raw, snippet, patterns):
    """Give AI-generated challenges the same shape (ids, defaults) the local engine produces."""
    code = snippet.get("content") or ""
    out = []
    for i, ch in enumerate(raw, start=1):
        if not isinstance(ch, dict):
            continue
        q = (ch.get("question") or "").strip()
        if not q:
            continue
        ctype = (ch.get("type") or "explain").strip()
        if ctype not in ALLOWED_TYPES:
            ctype = "explain"
        pts = ch.get("expected_points") or []
        if not isinstance(pts, list):
            pts = []
        pts = [str(p) for p in pts][:6]
        ch_code = (ch.get("code") or code) or ""
        out.append({
            "id": i,
            "type": ctype,
            "difficulty": (ch.get("difficulty") or "medium").strip(),
            "question": q[:400],
            "context": str(ch.get("context") or "Snippet from %s:%s" % (snippet.get("repo"), snippet.get("path")))[:400],
            "code": ch_code[:8000],
            "expected_points": pts,
        })
        if len(out) >= 5:
            break
    if len(out) < 3:
        return local_generate("", snippet, patterns, {})["challenges"]
    return out


def generate(username, analysis):
    snippet = analysis.get("snippet") or {}
    patterns = analysis.get("patterns") or {}
    stats = analysis.get("stats") or {}
    data = None
    engine = "local"
    prompt = build_challenge_prompt(username, snippet, patterns, stats, analysis)
    if config.AI_PROVIDERS:
        for p in config.AI_PROVIDERS:
            try:
                data = _ai_call(p, prompt)
                engine = p["name"]
                break
            except Exception:
                continue
    chs = data.get("challenges") if isinstance(data, dict) else None
    if isinstance(chs, list) and len(chs) >= 1:
        challenges_list = normalize_ai_challenges(chs, snippet, patterns)
    else:
        challenges_list = local_generate(username, snippet, patterns, stats)["challenges"]
    return {"challenges": challenges_list, "engine": engine, "source": {"repo": snippet.get("repo"), "path": snippet.get("path")}, "snippet_code": snippet.get("content") or ""}


def _heuristic_score(ch, answer):
    expected = ch.get("expected_points") or []
    text = (answer or "").lower()
    hits = 0
    for p in expected:
        toks = {t for t in re.split(r"[^a-z0-9]+", (p or "").lower()) if len(t) > 2}
        if toks and any(t in text for t in toks):
            hits += 1
    base = (hits / max(1, len(expected))) * 7 if expected else 5
    score = max(1, min(10, round(base + min(3, len((answer or "").strip()) / 30))))
    return score


def _feedback(ch, answer, score):
    if score >= 8:
        fb = "Strong answer - it names the key concepts well."
    elif score >= 6:
        fb = "Decent answer, but it missed some important points. Re-read the snippet."
    elif score >= 4:
        fb = "Partial answer. Focus on the core reasoning."
    else:
        fb = "Weak answer for now - look closely at the code and try again."
    return fb


def score(challenges_list, answers, analysis=None):
    results = []
    for ch in challenges_list:
        cid = str(ch.get("id"))
        ans = (answers or {}).get(cid) or (answers or {}).get(ch.get("id")) or ""
        ans = ans or ""
        sc = _heuristic_score(ch, ans)
        results.append({"id": ch.get("id"), "type": ch.get("type"), "difficulty": ch.get("difficulty"), "score": sc, "answer": ans, "feedback": _feedback(ch, ans, sc)})
    avg = round(sum(r["score"] for r in results) / max(1, len(results)), 1) if results else 0
    return {"results": results, "challenge_avg": avg, "verified": True}
