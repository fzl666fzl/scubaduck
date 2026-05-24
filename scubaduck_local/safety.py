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
_EXTERNAL_READ_FUNCTIONS = {
    "glob",
    "mysql_scan",
    "parquet_scan",
    "postgres_scan",
    "read_blob",
    "read_csv",
    "read_csv_auto",
    "read_json",
    "read_json_auto",
    "read_json_objects",
    "read_json_objects_auto",
    "read_ndjson",
    "read_ndjson_auto",
    "read_ndjson_objects",
    "read_parquet",
    "read_text",
    "sniff_csv",
    "sqlite_scan",
}
_EXTERNAL_READ_FUNCTION_PATTERN = re.compile(
    rf"(?:\b|\"+)({'|'.join(sorted(map(re.escape, _EXTERNAL_READ_FUNCTIONS)))})\"*\s*\(",
    re.IGNORECASE,
)
_PATH_TABLE_LITERAL_PATTERN = re.compile(
    r"""
    (?:\b(?:from|join)\s+|,\s*)
    (?:
        '((?:[^']|'')*)'
        |
        "((?:[^"]|"")*)"
    )
    """,
    re.IGNORECASE | re.VERBOSE,
)
_PATH_SUFFIX_PATTERN = re.compile(
    r"\.(?:csv|tsv|parquet|json|jsonl|ndjson|txt|duckdb|db)(?:\.(?:gz|zst|bz2|xz))?\Z",
    re.IGNORECASE,
)


def _strip_comments_and_strings(sql: str) -> str:
    without_comments = sqlparse.format(sql, strip_comments=True)
    return re.sub(r"'([^']|'')*'", "''", without_comments)


def _looks_like_path(value: str) -> bool:
    return (
        "/" in value
        or "\\" in value
        or re.search(r"\b[A-Za-z]:", value) is not None
        or _PATH_SUFFIX_PATTERN.search(value) is not None
    )


def _reject_external_reads(sql: str, searchable: str) -> None:
    match = _EXTERNAL_READ_FUNCTION_PATTERN.search(searchable)
    if match:
        raise ReadOnlySqlError(
            f"SQL function '{match.group(1).upper()}' is not allowed."
        )

    without_comments = sqlparse.format(sql, strip_comments=True)
    for match in _PATH_TABLE_LITERAL_PATTERN.finditer(without_comments):
        literal = match.group(1) if match.group(1) is not None else match.group(2)
        if _looks_like_path(literal):
            raise ReadOnlySqlError("SQL table path literals are not allowed.")


def _normalized_single_statement(sql: str) -> str:
    without_comments = sqlparse.format(sql, strip_comments=True).strip()
    statements = [
        statement for statement in sqlparse.parse(without_comments) if str(statement).strip()
    ]
    if len(statements) != 1:
        raise ReadOnlySqlError("Only one SQL statement is allowed.")
    return str(statements[0]).strip().rstrip(";").strip()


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

    normalized = _normalized_single_statement(sql)
    statements = sqlparse.parse(normalized)

    first = _first_keyword(statements[0])
    if first not in _ALLOWED_STARTS:
        raise ReadOnlySqlError("Only SELECT and WITH queries are allowed.")

    searchable = _strip_comments_and_strings(sql).lower()
    for word in _DANGEROUS_WORDS:
        if re.search(rf"\b{re.escape(word)}\b", searchable):
            raise ReadOnlySqlError(f"SQL keyword '{word.upper()}' is not allowed.")

    _reject_external_reads(sql, searchable)


def bounded_select(sql: str, limit: int) -> str:
    """Wrap a validated read-only query and enforce a backend result limit."""

    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError("limit must be a positive integer")

    assert_read_only_sql(sql)
    inner = _normalized_single_statement(sql)
    return f'select * from ({inner}) as "scubaduck_limited" limit {limit}'
