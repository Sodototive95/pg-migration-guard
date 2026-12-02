"""Static PostgreSQL migration safety analyzer for zero-downtime deployments."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


class Severity(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: Severity
    line: int
    message: str
    suggestion: str


_RULES: list[tuple[str, Severity, re.Pattern[str], str, str]] = [
    (
        "PG001",
        Severity.HIGH,
        re.compile(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\s+(?!CONCURRENTLY\b)", re.IGNORECASE),
        "CREATE INDEX without CONCURRENTLY acquires a SHARE lock, blocking writes.",
        "Use CREATE INDEX CONCURRENTLY (outside a transaction block).",
    ),
    (
        "PG002",
        Severity.HIGH,
        re.compile(r"\bDROP\s+INDEX\s+(?!CONCURRENTLY\b)", re.IGNORECASE),
        "DROP INDEX without CONCURRENTLY acquires an ACCESS EXCLUSIVE lock.",
        "Use DROP INDEX CONCURRENTLY.",
    ),
    (
        "PG003",
        Severity.HIGH,
        re.compile(r"\bALTER\s+TABLE\b[^;]*\bALTER\s+COLUMN\b[^;]*\bTYPE\b", re.IGNORECASE | re.DOTALL),
        "ALTER COLUMN ... TYPE rewrites the table under an ACCESS EXCLUSIVE lock.",
        "Add a new column, backfill in batches, and swap via view or rename.",
    ),
    (
        "PG004",
        Severity.MEDIUM,
        re.compile(r"\bADD\s+CONSTRAINT\b[^;]*\b(?:FOREIGN\s+KEY|CHECK)\b(?![^;]*\bNOT\s+VALID\b)", re.IGNORECASE | re.DOTALL),
        "Adding a CHECK or FOREIGN KEY constraint without NOT VALID scans the whole table under a lock.",
        "Add with NOT VALID first, then run VALIDATE CONSTRAINT separately.",
    ),
    (
        "PG005",
        Severity.MEDIUM,
        re.compile(r"\bSET\s+NOT\s+NULL\b", re.IGNORECASE),
        "SET NOT NULL acquires an ACCESS EXCLUSIVE lock while scanning the table.",
        "Add a CHECK (col IS NOT NULL) NOT VALID constraint, validate it, then SET NOT NULL (PG 12+).",
    ),
]


def analyze_sql(sql: str) -> list[Finding]:
    """Analyze a SQL migration string and return lock-safety findings."""
    findings: list[Finding] = []
    # Strip single-line comments for cleaner matching while preserving line numbers
    cleaned_lines = [re.sub(r"--.*$", "", line) for line in sql.splitlines()]
    cleaned_sql = "\n".join(cleaned_lines)

    for rule_id, severity, pattern, message, suggestion in _RULES:
        for match in pattern.finditer(cleaned_sql):
            line_no = cleaned_sql[: match.start()].count("\n") + 1
            findings.append(
                Finding(
                    rule=rule_id,
                    severity=severity,
                    line=line_no,
                    message=message,
                    suggestion=suggestion,
                )
            )

    return sorted(findings, key=lambda f: (f.line, f.rule))
