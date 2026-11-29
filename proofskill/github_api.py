import requests
from proofskill import config
from proofskill.langs import guess_language, is_code_path


class GithubError(Exception):
    def __init__(self, message, kind="error"):
        super().__init__(message)
        self.kind = kind


TOKEN_DISABLED = {"value": False}


def _get(url, params=None, timeout=25, _authed=True):
    try:
        headers = dict(config.GITHUB_HEADERS)
        if not _authed or TOKEN_DISABLED["value"]:
            headers.pop("Authorization", None)
        r = requests.get(url, params=params, headers=headers, timeout=timeout)
    except requests.RequestException:
        raise GithubError("Could not reach GitHub. Check your internet connection.", "network")
    if r.status_code == 401 and _authed and "Authorization" in config.GITHUB_HEADERS:
        # Token is invalid/expired — fall back to anonymous access once, globally.
        TOKEN_DISABLED["value"] = True
        return _get(url, params=params, timeout=timeout, _authed=False)
    if r.status_code == 404:
        raise GithubError("GitHub user or repository not found.", "not_found")
    if r.status_code == 409:
        raise GithubError("This repository is empty (no commits yet).", "empty")
    if r.status_code == 403:
        txt = (r.text or "").lower()
        if "rate limit" in txt or r.headers.get("X-RateLimit-Remaining") == "0":
            raise GithubError("GitHub API rate limit reached. Add a GITHUB_TOKEN in your .env file.", "rate_limit")
        raise GithubError("GitHub blocked this request.", "blocked")
    if r.status_code != 200:
        raise GithubError(f"GitHub returned an error (status {r.status_code}).", "error")
    return r.json()


def get_user(username):
    return _get(f"https://api.github.com/users/{username}")


def list_repos(username):
    return _get(f"https://api.github.com/users/{username}/repos", params={"type": "public", "per_page": 100, "sort": "updated"})


def list_commits(owner, repo, branch):
    data = _get(f"https://api.github.com/repos/{owner}/{repo}/commits", params={"sha": branch, "per_page": 100})
    out = []
    for c in data or []:
        commit = c.get("commit") or {}
        author = commit.get("author") or {}
        out.append(
            {
                "sha": c.get("sha") or "",
                "date": author.get("date") or commit.get("author", {}).get("date") or "",
                "message": commit.get("message") or "",
                "author_name": author.get("name") or commit.get("author", {}).get("name") or "",
            }
        )
    return out


def list_repo_languages(owner, repo):
    return _get(f"https://api.github.com/repos/{owner}/{repo}/languages") or {}


def count_prs(username):
    data = _get(
        "https://api.github.com/search/issues",
        params={"q": f"type:pr author:{username}", "per_page": 1},
    )
    return int((data or {}).get("total_count") or 0)


def get_tree(owner, repo, branch):
    data = _get(f"https://api.github.com/repos/{owner}/{repo}/git/trees/{branch}?recursive=1")
    tree = data.get("tree") or []
    paths = [t.get("path") for t in tree if t.get("type") == "blob"]
    return {"paths": paths or [], "truncated": bool(data.get("truncated"))}


def fetch_raw(owner, repo, branch, path):
    url = f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"
    try:
        r = requests.get(url, timeout=12)
    except requests.RequestException:
        return None
    if r.status_code != 200:
        return None
    return r.text


def count_repo_prs(owner, repo):
    try:
        data = _get(f"https://api.github.com/repos/{owner}/{repo}/pulls", params={"state": "all", "per_page": 100})
    except GithubError as e:
        # Some repos (e.g. torvalds/linux) have PRs disabled — 404 means zero PRs, not a dead repo.
        if e.kind in ("not_found", "empty"):
            return 0
        raise
    if isinstance(data, list):
        return len(data)
    return int((data or {}).get("total_count") or 0)


def collect_repo(owner, repo):
    info = _get(f"https://api.github.com/repos/{owner}/{repo}")
    branch = info.get("default_branch") or "main"
    try:
        all_commits = list_commits(owner, repo, branch) or []
    except GithubError as e:
        if e.kind != "empty":
            raise
        all_commits = []
    commits_by_repo = {f"{owner}/{repo}": all_commits}
    langs = list_repo_languages(owner, repo) or {}
    total = sum(langs.values()) or 1
    languages = {lang: (size / total) * 100 for lang, size in langs.items()}
    try:
        tree = get_tree(owner, repo, branch) or {"paths": [], "truncated": False}
    except GithubError:
        # Empty repo: no tree to walk, still fine to analyze commits.
        tree = {"paths": [], "truncated": False}
    files = []
    for path in tree.get("paths") or []:
        if len(files) >= 10:
            break
        if not is_code_path(path):
            continue
        content = fetch_raw(owner, repo, branch, path)
        if content is None or len(content) < 300 or len(content) > 60000:
            continue
        files.append({"repo": f"{owner}/{repo}", "path": path, "language": guess_language(path), "content": content})
    readme = fetch_raw(owner, repo, branch, "README.md")
    all_commits = commits_by_repo[f"{owner}/{repo}"]
    return {
        "profile": {
            "login": f"{owner}/{repo}",
            "name": info.get("full_name") or f"{owner}/{repo}",
            "avatar_url": (info.get("owner") or {}).get("avatar_url") or f"https://github.com/{owner}.png",
            "bio": info.get("description") or "",
            "public_repos": int(info.get("stargazers_count") or 0),
            "followers": 0,
            "created_at": "",
        },
        "warnings": [],
        "tree_paths": (tree.get("paths") or [])[:500],
        "languages": languages,
        "commits": all_commits,
        "commits_by_repo": commits_by_repo,
        "prs": count_repo_prs(owner, repo),
        "files": files,
        "readme": readme,
    }


def collect(username):
    import time as _time
    _T0 = _time.time()
    TIME_BUDGET = 80  # seconds — guarantees a bounded response time

    profile = get_user(username)
    repos = list_repos(username) or []
    if not repos:
        raise GithubError("No public repositories found for this GitHub user.", "not_found")

    warnings = []
    non_fork = [r for r in repos if not r.get("fork")]
    top = sorted(non_fork, key=lambda r: (r.get("stargazers_count") or 0))[:6]

    commits_by_repo = {}
    languages = {}
    files = []
    analyzed = []
    all_tree_paths = []

    # Scan most-starred repos, skipping empty ones, until we have data from up to 3.
    for r in top:
        if _time.time() - _T0 > TIME_BUDGET:
            warnings.append("Analysis time budget reached — results are based on partial data.")
            break
        if len(analyzed) >= 3 and len(files) >= 3:
            break
        owner = (r.get("owner") or {}).get("login") or username
        name = r.get("name") or "repo"
        branch = r.get("default_branch") or "main"
        full = f"{owner}/{name}"
        try:
            repo_commits = list_commits(owner, name, branch) or []
            langs = list_repo_languages(owner, name) or {}
        except GithubError as e:
            if e.kind == "empty":
                warnings.append("Skipped %s — repository is empty." % full)
                continue
            raise
        try:
            tree = get_tree(owner, name, branch) or {"paths": [], "truncated": False}
        except GithubError:
            # Empty or PR-disabled repo: no code tree to walk, not a failure.
            tree = {"paths": [], "truncated": False}
        commits_by_repo[full] = repo_commits
        analyzed.append(full)
        all_tree_paths.extend((tree.get("paths") or [])[:300])
        total = sum(langs.values()) or 1
        for lang, size in langs.items():
            languages[lang] = languages.get(lang, 0) + (size / total) * 100
        for path in tree.get("paths") or []:
            if len(files) >= 8:
                break
            if _time.time() - _T0 > TIME_BUDGET:
                warnings.append("Analysis time budget reached — results are based on partial data.")
                break
            if not is_code_path(path):
                continue
            content = fetch_raw(owner, name, branch, path)
            if content is None or len(content) < 300 or len(content) > 60000:
                continue
            files.append({"repo": full, "path": path, "language": guess_language(path), "content": content})

    readme = None
    if analyzed:
        readme = fetch_raw(username, analyzed[0].split("/", 1)[1], "main", "README.md")

    all_commits = []
    for lst in commits_by_repo.values():
        all_commits.extend(lst)

    if not all_commits and not files:
        raise GithubError("No analyzable code found — the public repositories are empty.", "empty")

    return {
        "profile": {
            "login": username,
            "name": profile.get("name") or username,
            "avatar_url": profile.get("avatar_url") or f"https://github.com/{username}.png",
            "bio": profile.get("bio") or "",
            "public_repos": int(profile.get("public_repos") or 0),
            "followers": int(profile.get("followers") or 0),
            "created_at": profile.get("created_at") or "",
        },
        "warnings": warnings,
        "tree_paths": all_tree_paths[:500],
        "languages": languages,
        "commits": all_commits,
        "commits_by_repo": commits_by_repo,
        "prs": count_prs(username),
        "files": files,
        "readme": readme,
    }
