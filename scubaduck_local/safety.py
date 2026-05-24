from __future__ import annotations

import re

import sqlparse


class ReadOnlySqlError(ValueError):
    """Raised when a freeform SQL statement is not safe to run as read-only."""


_ALLOWED_STARTS = {"select", "with"}
_DANGEROUS_WORDS = {
    "alter",
    "attach",
    "call",
    "copy",
    "create",
    "delete",
    "detach",
    "drop",
    "export",
    "import",
    "insert",
    "install",
    "load",
    "pragma",
    "replace",
    "truncate",
    "update",
    "vacuum",
}


def _strip_comments_and_strings(sql: str) -> str:
    without_comments = sqlparse.format(sql, strip_comments=True)
    return re.sub(r"('([^']|'')*'|\"([^\"]|\"\")*\")", "''", without_comments)


def _first_keyword(statement: sqlparse.sql.Statement) -> str:
    cleaned = sqlparse.format(str(statement), strip_comments=True).strip()
    cleaned_statements = sqlparse.parse(cleaned)
    if not cleaned_statements:
        return ""
    for token in cleaned_statements[0].flatten():
        if token.is_whitespace:
            continue
        value = token.value.strip().lower()
        if value:
            return value
    return ""


def assert_read_only_sql(sql: str) -> None:
    """Validate that SQL is a single read-only SELECT/WITH statement."""

    if not sql or not sql.strip():
        raise ReadOnlySqlError("SQL query is empty.")

    statements = [statement for statement in sqlparse.parse(sql) if str(statement).strip()]
    if len(statements) != 1:
        raise ReadOnlySqlError("Only one SQL statement is allowed.")

    first = _first_keyword(statements[0])
    if first not in _ALLOWED_STARTS:
        raise ReadOnlySqlError("Only SELECT and WITH queries are allowed.")

    searchable = _strip_comments_and_strings(sql).lower()
    for word in _DANGEROUS_WORDS:
        if re.search(rf"\b{re.escape(word)}\b", searchable):
            raise ReadOnlySqlError(f"SQL keyword '{word.upper()}' is not allowed.")


def bounded_select(sql: str, limit: int) -> str:
    """Wrap a validated read-only query and enforce a backend result limit."""

    if limit < 1:
        raise ValueError("limit must be positive")

    assert_read_only_sql(sql)
    inner = sql.strip().rstrip(";")
    return f'select * from ({inner}) as "scubaduck_limited" limit {int(limit)}'
