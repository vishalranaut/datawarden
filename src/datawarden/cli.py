"""CLI for DataWarden."""
from __future__ import annotations

import argparse
import json
import sys

from .drift import js_divergence, ks_statistic, psi
from .validator import DataContract, FieldRule


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="datawarden")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("health")
    sub.add_parser("demo")
    args = parser.parse_args(argv)
    if args.cmd == "health":
        print(json.dumps({"status": "ok", "service": "datawarden"}))
        return 0
    if args.cmd == "demo":
        contract = DataContract([
            FieldRule("user_id", str),
            FieldRule("amount", float, min_val=0.0, max_val=10000.0),
            FieldRule("tier", str, allowed={"free", "pro"}),
        ])
        rows = [
            {"user_id": f"u{i}", "amount": 10.0 + i, "tier": "pro" if i % 2 == 0 else "free"}
            for i in range(50)
        ] + [{"user_id": "bad", "amount": -5.0, "tier": "unknown"}]
        summary = contract.validate_stream(rows)
        ref = [float(i) for i in range(50)]
        cur = [float(i + 20) for i in range(50)]
        print(json.dumps({
            "total": summary.total_records,
            "valid": len(summary.valid_records),
            "quarantined": len(summary.quarantined),
            "user_id_hll": summary.cardinality_estimates["user_id"],
            "psi": round(psi(ref, cur), 4),
            "js_div": round(js_divergence(ref, cur), 4),
            "ks": round(ks_statistic(ref, cur), 4),
        }, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
