"""Compute end-to-end latency for simulated CDC events.

Latency = ingested_at (set by the loader) - source_ts (set by Debezium).
We filter on the simulated customer rows only, and we restrict to a time
window (--since) so that previous runs do not pollute the statistics.

Usage:
    python scripts/measure_latency.py --since "2026-12-12 11:23:59"
"""
import argparse
import statistics

import duckdb


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--since", required=True,
                        help='Only events with source_ts >= this timestamp (e.g. "2026-12-12 11:23:59")')
    args = parser.parse_args()

    con = duckdb.connect('data/warehouse.duckdb', read_only=True)

    rows = con.execute("""
        SELECT
            customer_id,
            source_ts,
            ingested_at,
            epoch(ingested_at) - epoch(source_ts) AS latency_seconds
        FROM raw_customers
        WHERE customer_id LIKE 'sim-%'
          AND source_ts >= ?
        ORDER BY kafka_offset
    """, [args.since]).fetchall()

    if not rows:
        print("No simulated rows found for this window.")
        raise SystemExit(1)

    latencies = [r[3] for r in rows if r[3] is not None]
    n = len(latencies)
    avg = statistics.mean(latencies)
    med = statistics.median(latencies)
    p95 = statistics.quantiles(latencies, n=20)[18] if n >= 20 else max(latencies)

    print(f"Samples:          {n}")
    print(f"Average latency:  {avg:.3f} s")
    print(f"Median latency:   {med:.3f} s")
    print(f"p95 latency:      {p95:.3f} s")
    print(f"Min / Max:        {min(latencies):.3f} / {max(latencies):.3f} s")
    print()
    print("Per-event detail:")
    for r in rows:
        print(f"  {r[0]}  source={r[1]}  ingested={r[2]}  latency={r[3]:.3f}s")

    con.close()


if __name__ == "__main__":
    main()