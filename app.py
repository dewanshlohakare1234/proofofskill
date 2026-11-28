import os
from flask import Flask, request, jsonify, render_template, send_from_directory
from proofskill import config, store, service, challenges
from proofskill.github_api import GithubError

app = Flask(__name__, static_folder="static", template_folder="templates")
store.init_db()  # ensure the SQLite tables exist under gunicorn too, not only under `python app.py`
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.jinja_env.auto_reload = True
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0


@app.errorhandler(GithubError)
def github_error(e):
    status = 404 if e.kind == "not_found" else 429
    return jsonify({"error": str(e), "kind": e.kind}), status


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/analyze")
def api_analyze():
    body = request.get_json(silent=True) or {}
    username = service.normalize_username(body.get("username"))
    if not username:
        return jsonify({"error": "Please enter a GitHub username or repo link."}), 400
    if "/" not in username:
        username = username[:39]
    try:
        analysis = service.run(username)
    except GithubError as e:
        return jsonify({"error": str(e), "kind": e.kind, "username": username}), 404 if e.kind == "not_found" else 429
    except Exception as e:
        return jsonify({"error": "Analysis failed: %s" % e, "username": username}), 500
    store.save_analysis(username, analysis)
    return jsonify(analysis)


@app.get("/api/analysis/<username>")
def api_analysis(username):
    a = store.get_analysis(username)
    if a is None:
        return jsonify({"error": "No analysis found for this user yet.", "username": username}), 404
    return jsonify(a)


@app.post("/api/challenges")
def api_challenges():
    body = request.get_json(silent=True) or {}
    username = service.normalize_username(body.get("username") or "demo")
    analysis = store.get_analysis(username)
    if analysis is None:
        try:
            analysis = service.run(username)
        except Exception:
            return jsonify({"error": "Run /api/analyze first."}), 404
    result = challenges.generate(username, analysis)
    store.save_challenges(username, result)
    return jsonify(result)


@app.post("/api/submit")
def api_submit():
    body = request.get_json(silent=True) or {}
    username = service.normalize_username(body.get("username") or "demo")
    answers = body.get("answers") or {}
    analysis = store.get_analysis(username)
    if analysis is None:
        try:
            analysis = service.run(username)
        except Exception:
            return jsonify({"error": "Run /api/analyze first."}), 404
    # Score against the SAME challenges the user actually answered (cached at generation time).
    gen = store.get_challenges(username)
    if not gen or not (gen.get("challenges") or []):
        gen = challenges.generate(username, analysis)
        store.save_challenges(username, gen)
    sub = challenges.score(gen.get("challenges") or [], answers, analysis)
    proof = service.build_proof(analysis, sub)
    store.save_result(username, proof)
    return jsonify(proof)


@app.get("/api/result/<username>")
def api_result(username):
    r = store.get_result(username)
    if r is None:
        return jsonify({"error": "No challenge result yet.", "username": username}), 404
    return jsonify(r)


@app.get("/api/health")
def api_health():
    return jsonify({
        "github": True,
        "gemini": bool(config.GEMINI_API_KEY),
        "openrouter": bool(config.OPENROUTER_API_KEY),
        "ai_providers": [p["name"] for p in config.AI_PROVIDERS],
        "demo_user": "demo",
    })


@app.get("/p/<username>")
def public_profile(username):
    username = username[:39].lower()
    analysis = store.get_analysis(username)
    result = store.get_result(username)
    if not analysis and username != "demo":
        return render_template("profile.html", data=None, result=None, username=username)
    return render_template("profile.html", data=analysis, result=result, username=username)


@app.get("/static/<path:filename>")
def static_files(filename):
    return send_from_directory(app.static_folder, filename)


@app.get("/<path:filename>")
def spa_fallback(filename):
    if filename.startswith("static/"):
        return static_files(filename)
    return render_template("index.html")


if __name__ == "__main__":
    store.init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT") or 5000), debug=False, use_reloader=False)
