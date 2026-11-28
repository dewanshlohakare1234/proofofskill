CODE_EXTS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs", ".cpp", ".c", ".h", ".hpp",
    ".rb", ".php", ".cs", ".kt", ".swift", ".scala", ".m", ".mm", ".sh", ".sql", ".lua", ".r", ".ex", ".exs",
}


def guess_language(path):
    if not path:
        return "unknown"
    lower = path.lower()
    if ".py" in lower or lower.endswith("_test.py") or lower.endswith("test.py"):
        return "python"
    if ".tsx" in lower or ".jsx" in lower or ".ts" in lower or ".js" in lower:
        return "typescript"
    if ".go" in lower:
        return "go"
    if ".rs" in lower:
        return "rust"
    if ".java" in lower:
        return "java"
    if ".cpp" in lower or ".cc" in lower or ".h" in lower or ".hpp" in lower:
        return "cpp"
    if ".rb" in lower:
        return "ruby"
    if ".php" in lower:
        return "php"
    if ".cs" in lower:
        return "csharp"
    if ".kt" in lower:
        return "kotlin"
    if ".swift" in lower:
        return "swift"
    if ".scala" in lower:
        return "scala"
    if ".m" in lower or ".mm" in lower:
        return "objectivec"
    if ".sh" in lower or lower.endswith(".bash") or lower.endswith(".zsh"):
        return "bash"
    if ".sql" in lower:
        return "sql"
    if ".lua" in lower:
        return "lua"
    if ".r" in lower:
        return "r"
    if ".ex" in lower or ".exs" in lower:
        return "elixir"
    if ".html" in lower or ".css" in lower or ".scss" in lower or ".vue" in lower or ".svelte" in lower:
        return "web"
    return "unknown"


def is_code_path(path):
    if not path:
        return False
    lower = path.lower()
    if "/" in lower and (lower.split("/")[-1].startswith("readme") or lower.split("/")[-1].startswith("license") or lower.split("/")[-1].startswith("changelog") or lower.split("/")[-1].startswith("contributing")):
        return False
    if "/" in lower and lower.split("/")[-2] in ("docs", "doc", "documentation", "examples", "test", "tests", "__tests__", "__mocks__", "mocks", "stories", "scripts"):
        if "test" in lower or "spec" in lower or "story" in lower or "mock" in lower or "script" in lower:
            return False
    ext = lower[lower.rfind("."):] if "." in lower else ""
    return ext in CODE_EXTS
