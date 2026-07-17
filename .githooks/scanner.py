#!/usr/bin/env python3
"""Shared filename/PHI-PII checks used by pre-commit, commit-msg, and pre-push."""
import fnmatch
import re
import subprocess
from pathlib import Path

ALLOWLIST_PATH = Path(__file__).resolve().parent / "allowlist.txt"

FILENAME_DENYLIST = [
    "*.env", ".env.*", "*.pem", "*.key", "*.p12", "*.pfx", "*.ppk", "*.jks",
    "*.keystore", "id_rsa*", "id_ed25519*", "id_dsa*", "credentials.*",
    "*.csv", "*.xlsx", "*.sql", "*.dump", "*.sqlite", "*.db",
    "*dump*", "*export*", "*backup*", "*.bak", "*.har",
]

SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
CREDIT_CARD_RE = re.compile(r"\b(?:\d[ -]?){13,19}\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
IPV4_RE = re.compile(r"\b(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})\b")
PHONE_RE = re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b")
PHI_KEYWORDS_RE = re.compile(
    r"\b(patient|member[_\s]?id|mrn|date[_\s]?of[_\s]?birth|dob|diagnosis|"
    r"policy[_\s]?number|beneficiary|insured|social[_\s]?security)\b",
    re.IGNORECASE,
)
DIGIT_RUN_RE = re.compile(r"\d{4,}")


def _luhn_valid(digits):
    total = 0
    for i, d in enumerate(reversed(digits)):
        d = int(d)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def load_allowlist():
    if not ALLOWLIST_PATH.exists():
        return []
    return [
        line.strip()
        for line in ALLOWLIST_PATH.read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]


def is_allowlisted(text, allowlist):
    return any(entry in text for entry in allowlist)


def check_filenames(paths):
    hits = []
    for path in paths:
        name = Path(path).name
        for pattern in FILENAME_DENYLIST:
            if fnmatch.fnmatch(name, pattern):
                hits.append((path, pattern))
                break
    return hits


def scan_line(line):
    findings = []
    if SSN_RE.search(line):
        findings.append("SSN-shaped value")
    for match in CREDIT_CARD_RE.finditer(line):
        digits = re.sub(r"[ -]", "", match.group())
        if 13 <= len(digits) <= 19 and _luhn_valid(digits):
            findings.append("credit-card-shaped value (Luhn-valid)")
            break
    if EMAIL_RE.search(line):
        findings.append("email address")
    for match in IPV4_RE.finditer(line):
        if all(0 <= int(g) <= 255 for g in match.groups()):
            findings.append("IPv4 address")
            break
    if PHONE_RE.search(line):
        findings.append("phone-number-shaped value")
    if PHI_KEYWORDS_RE.search(line) and DIGIT_RUN_RE.search(line):
        findings.append("PHI-suggestive keyword near a number sequence")
    return findings


def iter_added_lines(diff_text):
    current_file = None
    for raw in diff_text.splitlines():
        if raw.startswith("+++ "):
            path = raw[4:]
            current_file = path[2:] if path.startswith("b/") else path
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            yield current_file, raw[1:]


def scan_diff(diff_text):
    allowlist = load_allowlist()
    violations = []
    for filename, line in iter_added_lines(diff_text):
        if is_allowlisted(line, allowlist):
            continue
        for finding in scan_line(line):
            violations.append((filename, finding, line.strip()[:120]))
    return violations


def gitleaks_available():
    return subprocess.run(["which", "gitleaks"], capture_output=True).returncode == 0


def run_gitleaks(args):
    return subprocess.run(["gitleaks", *args], capture_output=True, text=True)


def merge_base_or_root(sha):
    for base_ref in ("origin/main", "main"):
        result = subprocess.run(
            ["git", "merge-base", base_ref, sha],
            capture_output=True, text=True,
        )
        if result.returncode == 0:
            return result.stdout.strip()
    result = subprocess.run(
        ["git", "rev-list", "--max-parents=0", sha],
        capture_output=True, text=True,
    )
    lines = result.stdout.strip().splitlines()
    return lines[0] if lines else sha


def range_filenames(range_spec):
    out = subprocess.run(
        ["git", "diff", "--name-only", range_spec],
        capture_output=True, text=True,
    ).stdout
    return [line for line in out.splitlines() if line]


def range_diff(range_spec):
    return subprocess.run(
        ["git", "diff", range_spec, "-U0", "--", ".", ":(exclude).githooks/allowlist.txt"],
        capture_output=True, text=True,
    ).stdout
