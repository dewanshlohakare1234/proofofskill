import re
import ast
from proofskill.langs import guess_language


def _comment_lines(lines):
    n = 0
    starts = ("//", "#", "/*", "*", "///", "--", "<!--")
    for l in lines:
        s = l.strip()
        if not s:
            continue
        if s.startswith(starts):
            n += 1
    return n


def _generic_metrics(content, lang):
    lines = content.splitlines()
    comment_lines = _comment_lines(lines)
    code_lines = sum(1 for l in lines if l.strip() and not l.strip().startswith(("//", "#", "/*", "*", "///", "--", "<!--")))
    func_count = 0
    func_count += len(re.findall(r"\bfunction\s+[\w$]+", content))
    func_count += len(re.findall(r"=>", content))
    func_count += len(re.findall(r"\bfunc\s+[\w$]+", content))
    func_count += len(re.findall(r"\bdef\s+[\w$]+", content))
    func_count += len(re.findall(r"\bclass\s+[\w$]+", content))
    func_count = max(1, func_count)
    avg_func_lines = round(len(lines) / func_count, 1) if func_count else 0
    doc_count = len(re.findall(r'"""', content)) + len(re.findall(r"'''", content))
    doc_ratio = min(1.0, doc_count / max(2, func_count))
    error_handling = len(re.findall(r"\btry\b|\bexcept\b|\bcatch\b|\bpanic\b|\bthrows\b|\.catch\(", content, re.I))
    async_count = len(re.findall(r"\basync\b|\bawait\b|Promise|setTimeout|threading|Lock|Mutex|goroutine|asyncio|spawn|EventLoop|disposable", content, re.I))
    typing_count = len(re.findall(r"\binterface\b|\btype\s+\w+\s*=|generics|<[A-Z]\w*>|->\s*[A-Z]\w*|:\s*[A-Z]\w*", content))
    imports = len(re.findall(r"^\s*(import|from|require)\s", content, re.M))
    return {
        "repo": None, "path": None, "language": lang, "lines": len(lines),
        "code_lines": code_lines, "comment_lines": comment_lines, "function_count": func_count,
        "class_count": len(re.findall(r"\bclass\s+[\w$]+", content)), "avg_function_lines": avg_func_lines,
        "doc_ratio": doc_ratio, "type_hint_ratio": min(1.0, typing_count / max(1, func_count * 2)),
        "async_count": async_count, "error_handling": error_handling, "import_count": imports, "is_test": False,
    }


def _python_metrics(content):
    lines = content.splitlines()
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return _generic_metrics(content, "python")
    funcs = []
    doc_count = 0
    type_hints = 0
    async_fns = 0
    error_handling = 0
    imports = 0
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            funcs.append(node)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                body = node.body
                if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
                    doc_count += 1
                args = node.args
                type_hints += len(args.args) + len(args.kwonlyargs) + len(args.posonlyargs)
                if args.vararg is not None or args.kwarg is not None:
                    type_hints += 1
                if isinstance(node, ast.AsyncFunctionDef):
                    async_fns += 1
            elif node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str):
                doc_count += 1
        if isinstance(node, ast.Try):
            error_handling += 1
        elif isinstance(node, ast.ExceptHandler):
            error_handling += 1
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            imports += 1
    func_count = len(funcs)
    total_fl = sum((getattr(n, "end_lineno", None) or getattr(n, "lineno", 1)) - (getattr(n, "lineno", 1) - 1) for n in funcs)
    avg_func_lines = round(total_fl / max(1, func_count), 1) if func_count else 0
    doc_ratio = doc_count / max(1, func_count)
    comment_lines = _comment_lines(lines)
    comment_ratio = comment_lines / max(1, len([l for l in lines if l.strip()]))
    return {
        "repo": None, "path": None, "language": "python", "lines": len(lines),
        "code_lines": max(1, len(lines) - comment_lines), "comment_lines": comment_lines,
        "function_count": func_count, "class_count": sum(1 for n in ast.walk(tree) if isinstance(n, ast.ClassDef)),
        "avg_function_lines": avg_func_lines, "doc_ratio": round(doc_ratio, 2), "type_hint_ratio": round(min(1.0, type_hints / max(1, func_count * 4)), 2),
        "async_count": async_fns, "error_handling": error_handling, "import_count": imports, "is_test": False,
    }


def analyze_file(f):
    content = f.get("content") or ""
    path = f.get("path") or ""
    lang = f.get("language") or guess_language(path)
    is_test = bool(re.search(r"(test|spec)", path, re.I)) or bool(re.search(r"\b(assert|it\(|test\(|describe\(|def test_|@Test)\b", content, re.I))
    m = _python_metrics(content) if lang == "python" else _generic_metrics(content, lang)
    m["repo"] = f.get("repo")
    m["path"] = path
    m["is_test"] = is_test
    return m


def _clamp(v, lo=5, hi=98):
    return int(max(lo, min(hi, round(v))))


def detect_patterns(signals):
    files = signals.get("files") or []
    text = "\n".join((f.get("content") or "") for f in files).lower()
    def has(rx):
        return bool(re.search(rx, text, re.I))
    return {
        "async": bool(has(r"\basync\b|\bawait\b|promise|settimeout|threading|lock|mutex|goroutine|asyncio|event loop|spawn|disposable")),
        "testing": bool(has(r"\bassert\b|\bdef test_|@test|@it\(|describe\(|test\.|spec\b")) or any(f.get("is_test") for f in files),
        "error_handling": bool(has(r"\btry\b|\bexcept\b|\bcatch\b|\bpanic\b|\bthrows\b|\.catch\(|Result|Exception")),
        "typing": bool(has(r"\binterface\b|\btype\s+\w+\s*=|generics|<[A-Z]\w*>|->\s*[A-Z]\w*|:\s*[A-Z]\w*")),
        "oop": bool(has(r"\bclass\s+")),
        "functional": bool(has(r"=>|lambda|map\(|filter\(|reduce\(|higher")),
    }


LEARNING_PATH = {
    "testing": [
        {"step": 1, "title": "Write your first unit test", "detail": "Pick one critical function in your codebase and cover its happy path with a test whose name describes behavior, not implementation."},
        {"step": 2, "title": "Cover edge cases", "detail": "Add tests for empty inputs, error paths and boundary conditions before polishing the happy path."},
        {"step": 3, "title": "Automate it", "detail": "Run the suite on every push so regressions become visible immediately."},
    ],
    "quality": [
        {"step": 1, "title": "Shrink long functions", "detail": "Split functions longer than ~30 lines into small, single-purpose units."},
        {"step": 2, "title": "Document intent", "detail": "Add docstrings or comments explaining why, not what."},
        {"step": 3, "title": "Set a style baseline", "detail": "Adopt a formatter and linter so quality signals stay consistent."},
    ],
    "consistency": [
        {"step": 1, "title": "Commit with intent", "detail": "Use conventional commits (feat:, fix:, refactor:) so history tells a readable story."},
        {"step": 2, "title": "Stay regular", "detail": "Small, frequent commits beat rare heroic ones."},
        {"step": 3, "title": "Automate checks", "detail": "Add CI to keep the bar high."},
    ],
    "concurrency": [
        {"step": 1, "title": "Understand the bottleneck", "detail": "Decide between async, threads or processes for your workload before refactoring."},
        {"step": 2, "title": "Protect shared state", "detail": "Use proper synchronization (locks, channels, queues) to avoid race conditions."},
        {"step": 3, "title": "Add concurrency tests", "detail": "Stress-test with parallel workloads to prove safety."},
    ],
    "documentation": [
        {"step": 1, "title": "Start the README", "detail": "Write what the project does, how to run it and how to contribute."},
        {"step": 2, "title": "Document public APIs", "detail": "Add docstrings or annotations to exported functions."},
        {"step": 3, "title": "Keep docs current", "detail": "Treat docs as code - update them in the same PR as behavior changes."},
    ],
    "architecture": [
        {"step": 1, "title": "Map the modules", "detail": "Group related code into clear modules with single responsibilities."},
        {"step": 2, "title": "Thin boundaries", "detail": "Keep infrastructure details out of core logic."},
        {"step": 3, "title": "Split large services", "detail": "Break god-modules into focused services and ports."},
    ],
    "breadth": [
        {"step": 1, "title": "Go deep in one domain", "detail": "Master one language or stack before adding another."},
        {"step": 2, "title": "Cross-pollinate", "detail": "Apply patterns from your strongest language to the new one."},
        {"step": 3, "title": "Build in public", "detail": "Ship small projects in the new stack to build depth quickly."},
    ],
}


def build_graph(signals):
    files = signals.get("files") or []
    commits = signals.get("commits") or []
    readme = signals.get("readme") or ""
    file_metrics = [analyze_file(f) for f in files]
    patterns = detect_patterns(signals)

    def axis(key):
        ev = []
        if key == "quality":
            if not file_metrics:
                return 35, ["No source files could be read for analysis."]
            avg_func = sum(m["avg_function_lines"] for m in file_metrics) / max(1, len(file_metrics))
            py_files = [m for m in file_metrics if m.get("language") == "python"]
            doc_avg = sum((m["doc_ratio"] for m in py_files)) / max(1, len(py_files)) if py_files else 0.35
            comments = sum(m["comment_lines"] for m in file_metrics) / max(1, sum(m["lines"] for m in file_metrics))
            score = 100.0
            if avg_func > 40:
                score -= 22
                ev.append("Average function length is %.0f lines (target under ~25)." % avg_func)
            if doc_avg < 0.15:
                score -= 18
                ev.append("Docstrings found in only %.0f%% of functions." % int(doc_avg * 100))
            if comments < 0.02:
                score -= 12
                ev.append("Sparse commenting detected.")
            return _clamp(score), ev
        if key == "testing":
            tests = [m for m in file_metrics if m.get("is_test")]
            if not tests:
                return 12, ["No test files or test patterns were detected in analyzed repositories."]
            ratio = len(tests) / max(1, len(file_metrics))
            return _clamp(60 + ratio * 100), ["%.0f of %d analyzed files are tests (%.0f%%)." % (len(tests), len(file_metrics), ratio * 100)]
        if key == "concurrency":
            ok = bool(patterns.get("async"))
            return (90 if ok else 14), (["Uses async/await or concurrency primitives (events, threads, locks, queues)." if ok else "No async, threading, event-loop or synchronization patterns detected."],)[0]
        if key == "architecture":
            modules = len({"/".join((m.get("path") or "").split("/")[:-1]) for m in file_metrics if m.get("path")})
            avg_file = sum(m["lines"] for m in file_metrics) / max(1, len(file_metrics))
            score = _clamp(25 + modules * 10 + min(len(file_metrics), 12) * 2.2)
            ev = ["Analyzed %d source files across ~%d module groups (avg file ~%d lines)." % (len(file_metrics), modules, int(avg_file))]
            if avg_file > 400:
                score = _clamp(score - 12)
                ev.append("Some files are large (avg ~%d lines) - consider splitting." % int(avg_file))
            return score, ev
        if key == "documentation":
            readme_len = len(readme or "")
            py_files = [m for m in file_metrics if m.get("language") == "python"]
            doc_avg = sum((m["doc_ratio"] for m in py_files)) / max(1, len(py_files)) if py_files else 0.35
            score = 0.0
            if readme_len > 400:
                score += 35
            elif readme_len > 120:
                score += 18
            for m in file_metrics:
                score += min(8, m["doc_ratio"] * 30)
            score += min(20, sum(m["comment_lines"] for m in file_metrics) / max(1, sum(m["lines"] for m in file_metrics)) * 400)
            score = _clamp(score, 5, 99)
            ev = []
            if readme_len < 120:
                ev.append("README is missing or very short.")
            if doc_avg < 0.15:
                ev.append("Low docstring coverage (%d%%)." % int(doc_avg * 100))
            return score, ev
        if key == "consistency":
            total = len(commits)
            days = len({c.get("date")[:10] for c in commits if c.get("date")})
            import datetime as _dt
            ds = sorted({c.get("date")[:10] for c in commits if c.get("date")})
            streak = 0
            run = 0
            prev_d = None
            for d in ds:
                if prev_d is None:
                    run = 1
                else:
                    delta = (_dt.date.fromisoformat(d) - _dt.date.fromisoformat(prev_d)).days
                    run = run + 1 if delta == 1 else 1
                prev_d = d
                streak = max(streak, run)
            conv = sum(1 for c in commits if re.match(r"^(feat|fix|chore|docs|refactor|test|perf|style|ci|build|revert)(\(.+\))?:", c.get("message") or "", re.I)) / max(1, len(commits))
            score = 0.0
            if total:
                score += min(35, total / 8)
                score += min(30, days * 1.5)
                score += min(20, conv * 20)
                score += min(15, streak * 2)
            return _clamp(score, 5, 98), ["%d commits across %d active days; best streak of %d days." % (total, days, streak)] if commits else ["No commit history available."]
        if key == "breadth":
            lang_map = {}
            for m in file_metrics:
                lk = m.get("language") or "unknown"
                lang_map[lk] = lang_map.get(lk, 0) + 1
            distinct = len(lang_map)
            score = _clamp(25 + distinct * 20 + min(len(lang_map), 5) * 3)
            return score, ["%d distinct languages detected: %s." % (distinct, ", ".join(sorted(lang_map)) or "none")]
        return 50, ["No signal available."]

    axes = []
    axis_defs = [
        ("quality", "Code Quality"), ("testing", "Testing"), ("concurrency", "Concurrency & Async"),
        ("architecture", "Architecture"), ("documentation", "Documentation"), ("consistency", "Consistency"),
        ("breadth", "Language Breadth"),
    ]
    for key, label in axis_defs:
        score, ev = axis(key)
        axes.append({"key": key, "label": label, "score": score, "evidence": ev})

    avg = round(sum(a["score"] for a in axes) / len(axes), 1)
    strengths = [a for a in axes if a["score"] >= 70]
    gaps = [a for a in axes if a["score"] < 55]
    learning_path = []
    for g in gaps:
        learning_path.extend(LEARNING_PATH.get(g["key"], LEARNING_PATH.get("quality", [])))
    return {"axes": axes, "avg": avg, "strengths": strengths, "gaps": gaps, "patterns": patterns, "learning_path": learning_path}
