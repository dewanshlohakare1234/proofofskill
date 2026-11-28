import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

GITHUB_TOKEN = (os.environ.get("GITHUB_TOKEN") or "").strip() or None
GEMINI_API_KEY = (os.environ.get("GEMINI_API_KEY") or "").strip() or None
GEMINI_MODEL = (os.environ.get("GEMINI_MODEL") or "gemini-2.5-flash").strip()
OPENROUTER_API_KEY = (os.environ.get("OPENROUTER_API_KEY") or "").strip() or None
OPENROUTER_MODEL = (os.environ.get("OPENROUTER_MODEL") or "meta-llama/llama-3.3-70b-instruct:free").strip()
SECRET_KEY = (os.environ.get("SECRET_KEY") or "dev-secret-change-me").strip()
PORT = int(os.environ.get("PORT") or 5000)

GITHUB_HEADERS = {"Accept": "application/vnd.github+json", "User-Agent": "ProofOfSkill/1.0"}
if GITHUB_TOKEN:
    GITHUB_HEADERS["Authorization"] = f"token {GITHUB_TOKEN}"

AI_PROVIDERS = []
if GEMINI_API_KEY:
    # Ordered fallback chain: if the primary model is retired/overloaded, the next one is tried.
    _gemini_models = [GEMINI_MODEL] + [m for m in [
        "gemini-3.8-flash", "gemini-flash-lite-latest", "gemini-flash-latest",
        "gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.7-flash",
    ] if m != GEMINI_MODEL]
    AI_PROVIDERS.append({"name": "gemini", "key": GEMINI_API_KEY, "model": GEMINI_MODEL, "models": _gemini_models})
if OPENROUTER_API_KEY:
    AI_PROVIDERS.append({"name": "openrouter", "key": OPENROUTER_API_KEY, "model": OPENROUTER_MODEL})
