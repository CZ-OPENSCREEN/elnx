#!/usr/bin/env python3
"""Convert Pyrefly JSON on stdin to GitLab Code Quality JSON on stdout."""

# ruff: noqa: T201

import hashlib
import json
import os
import sys


SEVERITY = {
    "info": "info",
    "warn": "minor",
    "warning": "minor",
    "error": "major",
}


def get_source_line(path: str, line_number: int) -> str | None:
    try:
        with open(path, encoding="utf-8", errors="replace") as source:
            for number, line in enumerate(source, 1):
                if number == line_number:
                    return line.strip()
            return None
    except OSError:
        return None


def convert(error):
    path = os.path.normpath(error["path"])
    line = error["line"]
    column = error.get("column", 1)
    name = error["name"]
    message = error["description"]
    source_line = get_source_line(path, line)

    fingerprint_text = "\0".join(
        (path, name, message, source_line or str(line), str(column))
    )

    return {
        "type": "issue",
        "check_name": f"pyrefly/{name}",
        "description": message,
        "severity": SEVERITY.get(error.get("severity"), "major"),
        "fingerprint": hashlib.sha256(fingerprint_text.encode()).hexdigest()[:24],
        "location": {
            "path": path,
            "positions": {
                "begin": {"line": line, "column": column},
                "end": {
                    "line": error.get("stop_line", line),
                    "column": error.get("stop_column", column + 1),
                },
            },
        },
    }


def main():
    report = json.load(sys.stdin)
    json.dump([convert(error) for error in report["errors"]], sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
