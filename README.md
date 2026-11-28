<div align="center">

#  ProofOfSkill
### *Portfolios that prove themselves.*

![Badge](https://img.shields.io/badge/CodeVerse-Hackathon-ff3b3b?style=for-the-badge&logo=codeforces&logoColor=white)
![Badge](https://img.shields.io/badge/Python-3.11+-6fc4f2?style=for-the-badge&logo=python&logoColor=black)
![Badge](https://img.shields.io/badge/Flask-3.x-000000?style=for-the-badge&logo=flask&logoColor=white)
![Badge](https://img.shields.io/badge/AI-Gemini%20%2B%20fallbacks-4285F4?style=for-the-badge&logo=google&logoColor=white)
![Badge](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)
![Badge](https://img.shields.io/badge/Cost-%240%20forever-ffd166?style=for-the-badge)

**Resumes are fake. Your commits aren't.**

<sub>Built by **Team Init to Win It** · CodeVerse Hackathon 2026</sub>

</div>

---

## 🎯 The Problem

Resumes and GitHub profiles are easy to fake or inflate. A recruiter sees *"Expert in async patterns"* on a CV and has **no way to verify it** — anyone can fork a repo, paste a polished README, or let an AI write the whole thing.

##  The Idea

**ProofOfSkill turns real GitHub activity into a verified, evidence-backed skill profile.**

Paste a GitHub username or repo link. The system:

1. **Analyzes real code** — commits, PRs, languages, architecture and code-quality signals (AST-level for Python)
2. **Builds a skill graph** — 7 scored axes with written evidence per axis
3. **Measures AI vs human authorship** — reads the co-author trailers, bot authors and AI-config markers Git actually records
4. **Generates micro-challenges from your own code** — AI reads your actual snippets and asks *you* about *your* functions
5. **Scores the answers** into a **Proof Score + badge + targeted learning path** on a shareable public profile

> *"Explain why you used a mutex here."* If you wrote it, you can answer it. If you can't — the score says so.

---

##  Live Demo

| | |
|---|---|
|  **Production** | **https://proofofskill-by-inittowinit.onrender.com** |
|  **Sample verified profile** | https://proofofskill-by-inittowinit.onrender.com/p/dewanshlohakare1234 |
|  **Instant demo (no keys)** | Click **"Live demo"** on the homepage — fully offline demo data |

---

##  How Scoring Works

The **Proof Score** blends two verifiable signals:

| Component | Weight | What it measures |
|---|---|---|
| **Skill graph** | 65% | Code quality, testing, concurrency, architecture, documentation, consistency, breadth — each backed by evidence strings |
| **Challenge answers** | 35% | AI-scored answers to micro-challenges generated from *your own code* |

Badges: **Bronze → Silver → Gold → Platinum** (55 / 70 / 85).

###  AI vs Human Authorship (what makes this different)

We don't guess. We read what Git and GitHub actually record:

- `Co-authored-by: GitHub Copilot / Claude / Cursor Agent / Devin / Codex / Amp` commit trailers
- `Generated-By:` operator trailers from agent CLIs
- Bot authors (`dependabot`, `renovate`, `semantic-release`, `github-actions`)
- AI tooling left in the repo: `.cursorrules`, `CLAUDE.md`, `AGENTS.md`, `.github/copilot-instructions.md`, `llms.txt`, `.aider*`

Every signal ships with its evidence, and the panel keeps a disclaimer: *absence of markers is not proof of human authorship.*

---

##  Architecture

```mermaid
flowchart LR
    A[GitHub username / repo link] --> B[github_api<br/>commits · tree · files · languages]
    B --> C[analyze.py<br/>AST + regex metrics]
    B --> D[authorship.py<br/>AI/human signal engine]
    C --> E[service.py<br/>skill graph · proof score · badges]
    D --> E
    E --> F[(SQLite)]
    E --> G[challenges.py<br/>Gemini → OpenRouter → local fallback]
    G --> H[Verified profile<br/>/p/username]
    H --> I[Recruiter]
```

**Stack:** Python · Flask · SQLite (stdlib) · vanilla JS · Google Gemini (free) · GitHub REST API. **Zero cost, no Docker, one process.**

---

##  Run It Locally (60 seconds)

```bash
git clone https://github.com/dewanshlohakare1234/proofofskill
cd proofofskill
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                # all keys OPTIONAL
python app.py                                      # → http://localhost:5000
```

No keys? Everything still works: demo mode is fully offline, and the AI falls back to a local challenge engine. Optional keys unlock real GitHub analysis at full rate and AI-generated challenges.

<details>
<summary> API keys (all optional — the app degrades gracefully)</summary>

- `GITHUB_TOKEN` — classic PAT, **no scopes needed** (5,000 req/hr vs 60 anonymous)
- `GEMINI_API_KEY` — free tier at aistudio.google.com
- `OPENROUTER_API_KEY` — free-tier backup provider
</details>

---

## 📡 API

| Endpoint | Method | Description |
|---|---|---|
| `/api/analyze` | POST | `{"username": "torvalds"}` → full analysis (accepts `user`, `owner/repo`, full URLs, URL fragments) |
| `/api/challenges` | POST | `{"username": "..."}` → AI micro-challenges from your own code |
| `/api/submit` | POST | `{"username": "...", "answers": {"1": "..."}}` → verified proof score + badge |
| `/api/result/<user>` | GET | stored verification result |
| `/api/health` | GET | AI provider + service status |
| `/p/<username>` | GET | shareable verified public profile |

---

## ✨ What's in the UI

- Dark theme (black canvas, Space Grotesk, sky-blue/red accents)
- Preloader, custom cursor, scroll reveals, count-up stats, marquee strip
- 7-axis skill radar · commit-activity chart · proof-score ring
- Authorship panel with segmented human/AI bar and full evidence trail
- Learning path generated from your weakest axes

---

##  Tests

```bash
python smoke_test.py   # end-to-end: analyze → challenges → submit → profile page
```

---

<div align="center">

##  Team Init to Win It

**Dewansh Dilip Lohakare 26BCY10109**\
**Chaitanya Agarwal 26BAI10232**\
**Puneet Sharma 26BAI10550**\
**Aarush Sharma 26BCE10060**\
\
"Codeverse Hackthon 2.0 2026"\
*Resumes are fake. Your commits aren't.*

</div>
