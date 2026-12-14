"""Declarative data contract validator and quarantine router."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

from .sketches import HyperLogLog, ReservoirSampler


@dataclass(frozen=True)
class FieldRule:
    name: str
    dtype: type
    nullable: bool = False
    min_val: float | None = None
    max_val: float | None = None
    allowed: set[Any] | None = None


@dataclass(frozen=True)
class QuarantinedRecord:
    record_index: int
    record: dict[str, Any]
    reasons: list[str]


@dataclass
class StreamSummary:
    total_records: int
    valid_records: list[dict[str, Any]]
    quarantined: list[QuarantinedRecord]
    cardinality_estimates: dict[str, int]
    numeric_quantiles: dict[str, dict[str, float]]


class DataContract:
    """Validates streaming records, tracks HLL/reservoir sketches, and routes bad rows to quarantine."""

    def __init__(self, rules: list[FieldRule], *, reservoir_size: int = 1024) -> None:
        self.rules = rules
        self.reservoir_size = reservoir_size

    def validate_stream(self, records: Iterable[dict[str, Any]]) -> StreamSummary:
        hlls = {r.name: HyperLogLog(precision=10) for r in self.rules}
        samplers = {
            r.name: ReservoirSampler(self.reservoir_size)
            for r in self.rules
            if r.dtype in (int, float)
        }
        valid: list[dict[str, Any]] = []
        quarantined: list[QuarantinedRecord] = []
        total = 0

        for idx, rec in enumerate(records):
            total += 1
            reasons: list[str] = []
            for rule in self.rules:
                if rule.name not in rec or rec[rule.name] is None:
                    if not rule.nullable:
                        reasons.append(f"{rule.name}: missing or null")
                    continue
                val = rec[rule.name]
                if rule.dtype is float and isinstance(val, int) and not isinstance(val, bool):
                    val = float(val)
                if not isinstance(val, rule.dtype) or (isinstance(val, bool) and rule.dtype is int):
                    reasons.append(f"{rule.name}: expected {rule.dtype.__name__}")
                    continue
                if rule.min_val is not None and val < rule.min_val:
                    reasons.append(f"{rule.name}: {val} < min {rule.min_val}")
                if rule.max_val is not None and val > rule.max_val:
                    reasons.append(f"{rule.name}: {val} > max {rule.max_val}")
                if rule.allowed is not None and val not in rule.allowed:
                    reasons.append(f"{rule.name}: {val!r} not in allowed set")

            if reasons:
                quarantined.append(QuarantinedRecord(idx, rec, reasons))
            else:
                valid.append(rec)
                for rule in self.rules:
                    v = rec.get(rule.name)
                    if v is not None:
                        hlls[rule.name].add(v)
                        if rule.name in samplers:
                            samplers[rule.name].add(float(v))

        quantiles = {}
        for name, samp in samplers.items():
            if samp.sample:
                quantiles[name] = {
                    "p50": samp.quantile(0.50),
                    "p95": samp.quantile(0.95),
                }

        return StreamSummary(
            total_records=total,
            valid_records=valid,
            quarantined=quarantined,
            cardinality_estimates={k: v.count() for k, v in hlls.items()},
            numeric_quantiles=quantiles,
        )
