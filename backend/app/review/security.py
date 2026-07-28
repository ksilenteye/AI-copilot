"""Deterministic security scanner.

A fast, offline, regex-based pass that flags common risks — hardcoded secrets,
dangerous eval/exec, shell injection, unsafe deserialization, disabled TLS
verification, and weak hashing. It complements the LLM review with cheap,
reproducible findings that don't depend on the model.
"""

import re

# Each rule: (id, severity, human message, compiled pattern).
# Patterns are intentionally conservative to keep false positives low.
_RULES = [
    (
        "hardcoded-secret",
        "high",
        "Possible hardcoded secret assigned to a variable.",
        re.compile(
            r"""(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?key|token|auth)\b\s*[:=]\s*['"][^'"]{6,}['"]"""
        ),
    ),
    (
        "aws-access-key",
        "high",
        "Hardcoded AWS access key id.",
        re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ),
    (
        "private-key",
        "high",
        "Embedded private key material.",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----"),
    ),
    (
        "github-token",
        "high",
        "Hardcoded GitHub token.",
        re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    ),
    (
        "dangerous-eval",
        "high",
        "Use of eval()/exec() can execute arbitrary code.",
        re.compile(r"\b(eval|exec)\s*\("),
    ),
    (
        "shell-injection",
        "high",
        "subprocess call with shell=True is injection-prone.",
        re.compile(r"shell\s*=\s*True"),
    ),
    (
        "os-system",
        "medium",
        "os.system() runs a shell command; prefer subprocess with a list.",
        re.compile(r"\bos\.system\s*\("),
    ),
    (
        "unsafe-deserialization",
        "high",
        "pickle/marshal deserialization of untrusted data is unsafe.",
        re.compile(r"\b(pickle|cPickle|marshal)\.loads?\s*\("),
    ),
    (
        "yaml-unsafe-load",
        "medium",
        "yaml.load without SafeLoader can execute arbitrary objects.",
        re.compile(r"\byaml\.load\s*\((?![^)]*Safe)"),
    ),
    (
        "tls-verify-disabled",
        "high",
        "TLS certificate verification disabled (verify=False).",
        re.compile(r"verify\s*=\s*False"),
    ),
    (
        "weak-hash",
        "low",
        "Weak hash algorithm (md5/sha1) — avoid for security purposes.",
        re.compile(r"\bhashlib\.(md5|sha1)\s*\("),
    ),
    (
        "sql-string-format",
        "medium",
        "SQL query built with string formatting — use parameterized queries.",
        re.compile(r"""(?i)(execute|executemany)\s*\(\s*['"].*(%s|%d|\{|\+|%\().*['"]?"""),
    ),
]


def scan_code(code: str) -> list[dict]:
    """Scan source text and return findings.

    Each finding: {rule, severity, line, snippet, message}, ordered by line.
    """
    findings = []
    for lineno, line in enumerate(code.splitlines(), start=1):
        for rule_id, severity, message, pattern in _RULES:
            if pattern.search(line):
                findings.append(
                    {
                        "rule": rule_id,
                        "severity": severity,
                        "line": lineno,
                        "snippet": line.strip()[:200],
                        "message": message,
                    }
                )
    return findings
