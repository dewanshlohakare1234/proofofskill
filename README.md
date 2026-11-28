# ProofOfSkill

**Portfolios that prove themselves.** Paste a GitHub username and get a verified skill profile backed by real code, live AI micro-challenges and time-stamped evidence. Themed after techfest.org: black canvas, Space Grotesk, sky-blue and red accents.

**Made by Team Init to Win It** — CodeVerse Hackathon.

## What it does

1. **GitHub analysis** - scans public repos, commit history, languages, architecture and code quality signals.
2. **Skill graph** - radar of 7 axes (Code Quality, Testing, Concurrency, Architecture, Documentation, Consistency, Breadth) with evidence ("strong in async patterns, weak in testing").
3. **AI micro-challenges** - generated from *your own code snippets* by Gemini: explain, find the bug, predict, improve. Answers are scored against the exact challenge set you answered.
4. **Verified proof score** - answer challenges, get a badge (Bronze to Platinum) + proof score + a targeted learning path, on a shareable public profile at `/p/<username>`.

AI runs on **Google Gemini (free)** with a model fallback chain and an **OpenRouter** fallback, plus a fully local engine when no key is set (so the demo always works). A dead `GITHUB_TOKEN` auto-falls-back to anonymous GitHub API access instead of breaking.

## Run locally (Python, no Docker)

```bash
git clone <your-repo>
cd ProofOfSkill

python -m venv venv
# Windows: venv\Scripts\activate
# Mac/Linux: source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env
# Fill in: GITHUB_TOKEN=... , GEMINI_API_KEY=... , OPENROUTER_API_KEY=... (all optional)

python app.py
```

Open **http://localhost:5000**

Demo mode: click **"Try the live demo"** or analyze `demo` - no keys needed.

## API

- `POST /api/analyze` - `{ "username": "torvalds" }` - full analysis (accepts `user`, `owner/repo`, or a full github.com URL)
- `POST /api/challenges` - `{ "username": "torvalds" }` - AI micro-challenges (cached so scoring matches)
- `POST /api/submit` - `{ "username": "...", "answers": { "1": "...", "2": "..." } }` - verified proof
- `GET /api/health` - AI provider status
- `GET /p/<username>` - shareable verified profile page

## Test

```bash
python smoke_test.py   # end-to-end: analyze, challenges, submit, profile page
```

## Deploy (free)

1. Push to GitHub.
2. Render - **New** - Web Service - connect repo.
3. Build: `pip install -r requirements.txt`
4. Start: `gunicorn app:app --bind 0.0.0.0:$PORT --timeout 120`
5. Add env vars: `GITHUB_TOKEN`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY` (all optional).

## Free stack

- Backend: Python + Flask
- AI: Google Gemini free tier (model fallback chain) / OpenRouter / local engine
- GitHub: public REST API (auto anonymous fallback)
- Storage: SQLite (stdlib)
- Frontend: server-rendered HTML + vanilla JS
- No Docker. No paid services. One file run process.