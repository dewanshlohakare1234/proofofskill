"""AI-vs-human authorship analysis.

Grounded in real, observable Git/GitHub conventions rather than guessing:
  - `Co-authored-by:` trailers: Copilot (copilot@github.com, added by VS Code/CLI),
    Claude Code (noreply@anthropic.com), Cursor Agent, Devin, Codex, Amp, Windsurf...
  - `Generated-By:` / `Signed-off-by:` operator trailers used by agent CLIs.
  - Bot authors (`[bot]`, dependabot, semantic-release, github-actions).
  - Commit messages that say they were AI-generated ("Generated with ...", the robot emoji).
  - AI tooling config files left in the repo (.cursorrules, CLAUDE.md, AGENTS.md,
    .github/copilot-instructions.md, llms.txt, .aider*, .windsurfrules, *.prompt.md).

We only report what we can evidence. Signals are explicit and auditable;
heuristics are labelled as such and never silently inflate the score.
"""

import re

AI_COAUTHOR_PATTERNS = [
    (r"co-authored-by:\s*github\s*copilot|copilot@github\.com", "GitHub Copilot"),
    (r"co-authored-by:\s*claude|noreply@anthropic\.com", "Claude Code"),
    (r"co-authored-by:\s*cursor|cursoragent@cursor\.com", "Cursor Agent"),
    (r"co-authored-by:\s*devin", "Devin"),
    (r"co-authored-by:\s*codex", "OpenAI Codex"),
    (r"co-authored-by:\s*amp\b|sourcegraph\s*amp", "Sourcegraph Amp"),
    (r"co-authored-by:\s*windsurf", "Windsurf"),
    (r"co-authored-by:\s*gemini", "Gemini"),
    (r"co-authored-by:\s*cody", "Sourcegraph Cody"),
    (r"co-authored-by:\s*github\s*copilot\s*cli", "Copilot CLI"),
]

BOT_AUTHOR_PATTERNS = [
    (r"\[bot\]", "GitHub App bot"),
    (r"dependabot", "Dependabot"),
    (r"renovate", "Renovate bot"),
    (r"github\s*actions", "GitHub Actions"),
    (r"semantic-release", "semantic-release bot"),
    (r" copilot$| copilot |\[copilot-cli\]", "AI CLI agent author"),
    (r"claude|devin|cursor agent|codex", "AI agent author"),
]

AI_MESSAGE_PATTERNS = [
    (r"generated-by\s*:", "Generated-By trailer"),
    (r"generated (with|by)\s+(github\s*)?(copilot|claude|cursor|codex|devin|amp|gemini|windsurf)", "Message states AI generation"),
    (r"(this\s+)?(pr|commit|pull request)\s+(description|message|body)?\s*(was\s+)?generated", "Message states AI generation"),
    (r"assisted by (ai|copilot|claude|cursor)", "Message states AI assistance"),
    (r"\U0001F916", "Robot-emoji marker"),
    (r"^\s*[🥷🤖]", "Agent emoji marker"),
]

AI_CONFIG_FILES = [
    (".cursorrules", "Cursor rules"),
    (".cursor", "Cursor config"),
    ("CLAUDE.md", "Claude Code memory"),
    ("AGENTS.md", "Agent instructions"),
    ("GEMINI.md", "Gemini instructions"),
    (".github/copilot-instructions.md", "Copilot custom instructions"),
    ("llms.txt", "llms.txt (AI crawler guide)"),
    (".aider", "Aider config/history"),
    (".windsurfrules", "Windsurf rules"),
    (".roomodes", "Roo Code modes"),
    (".continue", "Continue config"),
    (".prompt.md", "Prompt file"),
    (".codex", "Codex config"),
    ("opencode.json", "OpenCode config"),
    (".claude", "Claude config dir"),
]


def _norm(text):
    return (text or "").lower()


def analyze_authorship(signals):
    """Return an authorship breakdown with evidence for every signal."""
    commits = signals.get("commits") or []
    files = signals.get("files") or []
    tree_paths = signals.get("tree_paths") or []

    ai_commits = 0
    bot_commits = 0
    signals_found = {}  # label -> count
    examples = []

    for c in commits:
        message = c.get("message") or ""
        author = c.get("author_name") or ""
        blob = _norm(message + "\n" + author)
        is_ai = False
        for pattern, label in AI_COAUTHOR_PATTERNS:
            if re.search(pattern, blob):
                signals_found[label] = signals_found.get(label, 0) + 1
                is_ai = True
        for pattern, label in AI_MESSAGE_PATTERNS:
            if re.search(pattern, blob, re.M):
                signals_found[label] = signals_found.get(label, 0) + 1
                is_ai = True
        if is_ai:
            ai_commits += 1
            if len(examples) < 3:
                examples.append((c.get("message") or "").split("\n")[0][:80])
            continue
        # Bot check applies to the AUTHOR field only, and never re-labels an AI commit.
        author_norm = _norm(author)
        for pattern, label in BOT_AUTHOR_PATTERNS:
            if re.search(pattern, author_norm):
                signals_found[label] = signals_found.get(label, 0) + 1
                bot_commits += 1
                break

    # AI tooling files in the repo (checked against tree paths + fetched file paths)
    all_paths = set()
    for f in files:
        all_paths.add(f.get("path") or "")
    for p in tree_paths:
        all_paths.add(p)
    config_hits = []
    matched_paths = set()
    # Longest markers first so ".cursorrules" reports as Cursor rules, not both labels.
    for marker, label in sorted(AI_CONFIG_FILES, key=lambda kv: -len(kv[0])):
        for path in all_paths:
            if not path or path in matched_paths:
                continue
            if marker.lower() in path.lower():
                matched_paths.add(path)
                if label not in config_hits:
                    config_hits.append(label)
                signals_found[label] = signals_found.get(label, 0) + 1

    total = len(commits)
    ai_pct = round(ai_commits * 100 / total) if total else 0
    human_pct = max(0, 100 - ai_pct)
    if bot_commits and total:
        # Bot commits are neither hand-written nor AI-agent work; report separately.
        bot_pct = round(bot_commits * 100 / total)
    else:
        bot_pct = 0

    if total == 0:
        verdict = "Not enough commit history"
    elif ai_pct >= 50:
        verdict = "Heavily AI-assisted history"
    elif ai_pct > 0:
        verdict = "Mixed: AI-assisted with human commits"
    else:
        verdict = "Human-authored history"

    evidence = []
    if total:
        evidence.append("%d of %d sampled commits carry explicit AI authorship signals" % (ai_commits, total))
    if bot_commits:
        evidence.append("%d commits came from bots/CI (dependabot, actions, release bots)" % bot_commits)
    for label, count in sorted(signals_found.items(), key=lambda kv: -kv[1]):
        evidence.append("%s — %d hit%s" % (label, count, "" if count == 1 else "s"))
    if not evidence:
        evidence.append("No AI authorship markers found in commit trailers, messages or repo files")
    if config_hits:
        evidence.append("AI tooling config in repo: " + ", ".join(config_hits))

    return {
        "total_commits": total,
        "ai_commits": ai_commits,
        "ai_pct": ai_pct,
        "human_pct": human_pct,
        "bot_pct": bot_pct,
        "verdict": verdict,
        "signals": [{"label": k, "count": v} for k, v in sorted(signals_found.items(), key=lambda kv: -kv[1])],
        "config_files": config_hits,
        "examples": examples,
        "evidence": evidence,
        "disclaimer": "Based on explicit Git/GitHub authorship signals (co-author trailers, bot authors, AI config files). Absence of markers is not proof of human authorship; it means no markers were found.",
    }