"""Throughput benchmark for DataWarden streaming validation + HLL + Reservoir."""
import time

from datawarden import DataContract, FieldRule


def main() -> None:
    n = 20000
    rows = [{"id": i, "val": float(i % 100), "env": "prod"} for i in range(n)]
    contract = DataContract([
        FieldRule("id", int, min_val=0),
        FieldRule("val", float, min_val=0.0, max_val=100.0),
        FieldRule("env", str, allowed={"prod", "staging"}),
    ])
    t0 = time.perf_counter()
    summary = contract.validate_stream(rows)
    dt = time.perf_counter() - t0
    print(f"Validated {summary.total_records} records in {dt*1000:.2f} ms ({n/dt:.0f} rec/s) | HLL={summary.cardinality_estimates['id']}")


if __name__ == "__main__":
    main()
