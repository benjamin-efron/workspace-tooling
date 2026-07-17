#!/usr/bin/env python3
"""Server-side PHI/PII + filename scan for CI, mirroring pre-commit/pre-push locally."""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scanner


def resolve_range():
    head = os.environ["GITHUB_SHA"]

    if os.environ.get("GITHUB_EVENT_NAME") == "pull_request":
        base_ref = os.environ["GITHUB_BASE_REF"]
        subprocess.run(["git", "fetch", "origin", base_ref], check=True, capture_output=True)
        return f"origin/{base_ref}...{head}"

    before = os.environ.get("GITHUB_EVENT_BEFORE", "0" * 40)
    if before and before != "0" * 40:
        return f"{before}..{head}"
    return f"{scanner.merge_base_or_root(head)}..{head}"


def main():
    range_spec = resolve_range()
    errors = []

    for path, pattern in scanner.check_filenames(scanner.range_filenames(range_spec)):
        errors.append(f"blocked filename: {path} (matches {pattern!r})")

    for filename, finding, snippet in scanner.scan_diff(scanner.range_diff(range_spec)):
        errors.append(f"{filename}: {finding} -> {snippet}")

    if errors:
        print("PHI/PII scan failed:\n")
        for error in errors:
            print(f"  - {error}")
        print("\nIf this is a false positive, add the exact matching substring to .githooks/allowlist.txt")
        sys.exit(1)

    print("PHI/PII scan passed.")


if __name__ == "__main__":
    main()
