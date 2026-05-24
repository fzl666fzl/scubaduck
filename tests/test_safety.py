import pytest

from scubaduck_local.safety import ReadOnlySqlError, assert_read_only_sql, bounded_select


@pytest.mark.parametrize(
    "sql",
    [
        "select * from events",
        " SELECT count(*) FROM events ",
        "with recent as (select * from events) select * from recent",
        "select 'drop table users' as harmless_text",
        "-- comment containing drop table\nselect * from events",
    ],
)
def test_read_only_sql_is_allowed(sql):
    assert_read_only_sql(sql)


@pytest.mark.parametrize(
    "sql",
    [
        "",
        "   ",
        "insert into events values (1)",
        "update events set value = 1",
        "delete from events",
        "drop table events",
        "create table x as select 1",
        "alter table events add column x int",
        "copy events to 'out.parquet'",
        "attach 'other.duckdb'",
        "detach other",
        "install sqlite",
        "load sqlite",
        "pragma version",
        "select * from events; drop table events",
    ],
)
def test_non_read_only_sql_is_rejected(sql):
    with pytest.raises(ReadOnlySqlError):
        assert_read_only_sql(sql)


def test_bounded_select_wraps_query_with_limit():
    wrapped = bounded_select("select * from events", limit=25)

    assert wrapped == 'select * from (select * from events) as "scubaduck_limited" limit 25'


@pytest.mark.parametrize(
    "sql",
    [
        "select 1; -- trailing",
        "select 1; /* trailing */",
    ],
)
def test_bounded_select_removes_trailing_semicolon_and_comments(sql):
    wrapped = bounded_select(sql, limit=5)

    assert wrapped == 'select * from (select 1) as "scubaduck_limited" limit 5'


def test_bounded_select_rejects_invalid_limit():
    with pytest.raises(ValueError):
        bounded_select("select * from events", limit=0)


@pytest.mark.parametrize("limit", [True, 1.5, "2"])
def test_bounded_select_rejects_non_integer_limit(limit):
    with pytest.raises(ValueError):
        bounded_select("select * from events", limit=limit)
