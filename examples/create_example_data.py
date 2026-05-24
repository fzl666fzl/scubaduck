from __future__ import annotations

from pathlib import Path

import duckdb


def write_example_data(output: Path | None = None) -> Path:
    if output is None:
        output = Path(__file__).with_name("events.parquet")

    if output.exists():
        output.unlink()

    con = duckdb.connect(":memory:")
    try:
        con.execute(
            """
            create table events as
            select
              row_number() over () as id,
              kind,
              timestamp '2026-01-01 00:00:00' + hour_offset * interval '1 hour' as created_at,
              duration_ms,
              status
            from (
              values
                ('build', 0, 120.5, 'ok'),
                ('build', 2, 180.0, 'ok'),
                ('test', 4, 75.0, 'ok'),
                ('deploy', 6, 260.0, 'failed'),
                ('build', 24, 210.0, 'ok'),
                ('test', 26, 95.5, 'ok'),
                ('deploy', 30, 320.0, 'ok'),
                ('build', 48, 150.0, 'ok'),
                ('test', 52, 110.0, 'failed'),
                ('deploy', 54, 280.0, 'ok')
            ) as t(kind, hour_offset, duration_ms, status)
            """
        )
        con.execute("copy events to ? (format parquet)", [str(output)])
    finally:
        con.close()

    return output


def main() -> None:
    output = write_example_data()
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
