import pytest

from scubaduck_local.query import QueryBuildError, build_aggregate_sql, build_timeseries_sql, quote_identifier


def test_quote_identifier_escapes_double_quotes():
    assert quote_identifier('a"b') == '"a""b"'


def test_quote_identifier_keeps_injection_text_inside_identifier():
    assert (
        quote_identifier('events"; drop table events; --')
        == '"events""; drop table events; --"'
    )


@pytest.mark.parametrize("identifier", [123, None, "   "])
def test_quote_identifier_rejects_invalid_identifiers(identifier):
    with pytest.raises(QueryBuildError):
        quote_identifier(identifier)


def test_build_aggregate_sql_for_count_by_group():
    sql = build_aggregate_sql(
        table="events",
        metric=None,
        aggregate="count",
        group_by="kind",
        limit=50,
    )

    assert sql == (
        'select "kind", count(*) as "value" '
        'from "events" group by "kind" order by "value" desc limit 50'
    )


def test_build_aggregate_sql_for_average_metric():
    sql = build_aggregate_sql(
        table="events",
        metric="duration_ms",
        aggregate="avg",
        group_by=None,
        limit=20,
    )

    assert sql == 'select avg("duration_ms") as "value" from "events" limit 20'


def test_build_timeseries_sql_with_daily_bucket_and_group():
    sql = build_timeseries_sql(
        table="events",
        time_column="created_at",
        metric="duration_ms",
        aggregate="avg",
        bucket="day",
        group_by="kind",
        limit=100,
    )

    assert sql == (
        "select date_trunc('day', \"created_at\") as \"time\", "
        '"kind", avg("duration_ms") as "value" '
        'from "events" group by "time", "kind" order by "time" asc limit 100'
    )


@pytest.mark.parametrize("aggregate", ["median", "delete", ""])
def test_rejects_unknown_aggregate(aggregate):
    with pytest.raises(QueryBuildError):
        build_aggregate_sql("events", "duration_ms", aggregate, None, 100)


def test_rejects_metricless_non_count():
    with pytest.raises(QueryBuildError):
        build_aggregate_sql("events", None, "avg", None, 100)


def test_rejects_unknown_bucket():
    with pytest.raises(QueryBuildError):
        build_timeseries_sql("events", "created_at", None, "count", "decade", None, 100)


@pytest.mark.parametrize("limit", [True, 10.9, "abc"])
def test_rejects_invalid_limit_types(limit):
    with pytest.raises(QueryBuildError):
        build_aggregate_sql("events", None, "count", None, limit)


def test_rejects_non_string_aggregate():
    with pytest.raises(QueryBuildError):
        build_aggregate_sql("events", None, None, None, 10)


def test_rejects_non_string_bucket():
    with pytest.raises(QueryBuildError):
        build_timeseries_sql("events", "created_at", None, "count", None, None, 10)
