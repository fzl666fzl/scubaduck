from __future__ import annotations


class QueryBuildError(ValueError):
    """Raised when structured query parameters cannot produce safe SQL."""


_AGGREGATES = {"count", "sum", "avg", "min", "max"}
_BUCKETS = {"minute", "hour", "day", "week", "month"}


def quote_identifier(identifier: str) -> str:
    if not isinstance(identifier, str) or not identifier.strip():
        raise QueryBuildError("Identifier cannot be empty.")
    return '"' + identifier.replace('"', '""') + '"'


def _validate_limit(limit: int) -> int:
    if not isinstance(limit, int) or isinstance(limit, bool):
        raise QueryBuildError("Limit must be an integer.")
    if limit < 1:
        raise QueryBuildError("Limit must be positive.")
    return limit


def _aggregate_expr(metric: str | None, aggregate: str) -> str:
    if not isinstance(aggregate, str) or not aggregate:
        raise QueryBuildError("Aggregate must be a non-empty string.")
    aggregate = aggregate.lower()
    if aggregate not in _AGGREGATES:
        raise QueryBuildError(f"Unsupported aggregate: {aggregate}")
    if aggregate == "count":
        return 'count(*) as "value"'
    if not metric:
        raise QueryBuildError(f"Aggregate '{aggregate}' requires a metric column.")
    return f"{aggregate}({quote_identifier(metric)}) as \"value\""


def build_aggregate_sql(
    table: str,
    metric: str | None,
    aggregate: str,
    group_by: str | None,
    limit: int,
) -> str:
    limit = _validate_limit(limit)
    table_sql = quote_identifier(table)
    value_sql = _aggregate_expr(metric, aggregate)

    if group_by:
        group_sql = quote_identifier(group_by)
        return (
            f"select {group_sql}, {value_sql} "
            f"from {table_sql} group by {group_sql} order by \"value\" desc limit {limit}"
        )

    return f"select {value_sql} from {table_sql} limit {limit}"


def build_timeseries_sql(
    table: str,
    time_column: str,
    metric: str | None,
    aggregate: str,
    bucket: str,
    group_by: str | None,
    limit: int,
) -> str:
    limit = _validate_limit(limit)
    if not isinstance(bucket, str) or not bucket:
        raise QueryBuildError("Time bucket must be a non-empty string.")
    bucket = bucket.lower()
    if bucket not in _BUCKETS:
        raise QueryBuildError(f"Unsupported time bucket: {bucket}")

    table_sql = quote_identifier(table)
    time_sql = quote_identifier(time_column)
    value_sql = _aggregate_expr(metric, aggregate)
    bucket_sql = f"date_trunc('{bucket}', {time_sql})"

    if group_by:
        group_sql = quote_identifier(group_by)
        return (
            f"select {bucket_sql} as \"time\", {group_sql}, {value_sql} "
            f"from {table_sql} group by \"time\", {group_sql} order by \"time\" asc limit {limit}"
        )

    return (
        f"select {bucket_sql} as \"time\", {value_sql} "
        f"from {table_sql} group by \"time\" order by \"time\" asc limit {limit}"
    )
