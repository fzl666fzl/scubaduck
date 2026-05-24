from __future__ import annotations

import duckdb

from examples.create_example_data import write_example_data


def test_write_example_data_is_repeatable(tmp_path):
    output = tmp_path / "events.parquet"

    write_example_data(output)
    write_example_data(output)

    con = duckdb.connect(":memory:")
    try:
        row_count = con.execute("select count(*) from read_parquet(?)", [str(output)]).fetchone()[0]
        con.execute("select * from read_parquet(?) limit 0", [str(output)])
        columns = [column[0] for column in con.description]
    finally:
        con.close()

    assert row_count == 10
    assert {"kind", "created_at", "duration_ms", "status"}.issubset(columns)
