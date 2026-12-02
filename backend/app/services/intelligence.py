import re

CATEGORY_RULES = [
    ("Dependency errors", ["modulenotfounderror", "cannot find module", "no module named", "package not found"]),
    ("Import errors", ["importerror", "cannot import name", "unsupported import"]),
    ("Syntax errors", ["syntaxerror", "unexpected token", "parsing error"]),
    ("Type errors", ["typeerror", "typescript error", "type mismatch"]),
    ("Memory errors", ["out of memory", "oom", "memoryerror", "heap out of memory"]),
    ("Configuration errors", ["configuration", "config error", "missing setting", "environment variable"]),
    ("Network errors", ["connection refused", "timeout", "dns", "networkerror", "econnrefused"]),
    ("Database errors", ["database", "sqlalchemy", "psycopg", "duplicate key", "relation does not exist"]),
    ("Permission errors", ["permission denied", "eacces", "unauthorized", "forbidden"]),
    ("Build errors", ["build failed", "compilation error", "compileerror", "failed to compile"]),
    ("Runtime errors", ["runtimeerror", "indexerror", "keyerror", "valueerror", "nullpointerexception", "traceback"]),
]


def classify_error(error_text: str, stack_trace: str | None = None) -> tuple[str, str]:
    text = f"{error_text}\n{stack_trace or ''}".lower()
    for category, patterns in CATEGORY_RULES:
        if any(pattern in text for pattern in patterns):
            evidence = [pattern for pattern in patterns if pattern in text][:3]
            return category, f"Matched category indicators: {', '.join(evidence)}"
    return "Unknown errors", "No reliable rule-based category indicator matched."


def redact_secrets(text: str) -> str:
    patterns = [
        (r"(?i)(api[_-]?key|token|password|secret)\s*[:=]\s*[^\s]+", r"\1=<redacted>"),
        (r"(?i)bearer\s+[A-Za-z0-9._-]+", "Bearer <redacted>"),
        (r"(?i)(postgres(?:ql)?://)[^/\s]+@", r"\1<credentials>@"),
    ]
    result = text
    for pattern, replacement in patterns:
        result = re.sub(pattern, replacement, result)
    return result


def rank_root_causes(category: str, error_text: str, stack_trace: str | None = None) -> list[dict]:
    candidates = []
    evidence = []

    if category == "Dependency errors":
        evidence = ["Missing or incompatible package import", "Package is not installed in the active environment"]
        candidates.append(("Missing dependency or incorrect environment", 0.82, evidence))
        candidates.append(("Version incompatibility", 0.68, ["Import behavior differs from the installed dependency version"]))
    elif category == "Configuration errors":
        candidates.append(("Missing or invalid configuration", 0.78, ["A required setting or environment value was referenced"]))
        candidates.append(("Environment-specific configuration drift", 0.62, ["Configuration differs from the expected runtime"]))
    elif category == "Database errors":
        candidates.append(("Schema or migration mismatch", 0.76, ["Database object or schema does not match application expectations"]))
        candidates.append(("Invalid query or connection configuration", 0.64, ["The observed database exception is outside normal application flow"]))
    elif category == "Network errors":
        candidates.append(("Unavailable remote endpoint", 0.75, ["The observed connection or timeout indicates an unreachable service"]))
        candidates.append(("DNS or firewall configuration issue", 0.58, ["Network resolution or access is blocked"]))
    elif category == "Permission errors":
        candidates.append(("Insufficient process permissions", 0.80, ["The runtime lacks access to the requested resource"]))
    else:
        candidates.append(("Issue in application control flow", 0.72, ["The stack trace identifies a runtime or application failure"]))
        candidates.append(("Environment or dependency mismatch", 0.55, ["The failure may depend on runtime, package, or system state"]))

    return [
        {"title": title, "confidence": confidence, "evidence": items}
        for title, confidence, items in candidates
    ]
