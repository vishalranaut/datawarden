# datawarden

Streaming data quality and distribution-drift engine using single-pass probabilistic sketches.

## Problem Statement

Silent schema drift, type corruption, and distribution shift degrade downstream analytics and ML models long before batch reports fail. Loading entire datasets into memory to compute distinct counts or quantiles breaks on large streams.

## Why This Project Exists

`datawarden` validates records in a single O(1)-memory pass using HyperLogLog cardinality sketches, Algorithm R reservoir sampling, declarative `DataContract` rules with quarantine routing, and PSI / Jensen-Shannon / Kolmogorov-Smirnov drift detectors.

## Key Features

- **Single-Pass Sketches**: `HyperLogLog` (BLAKE2b 64-bit hashing + small-range linear counting) and `ReservoirSampler` (Algorithm R).
- **Distribution Drift**: `psi()`, `js_divergence()`, and `ks_statistic()`.
- **Quarantine Routing**: Separates valid records from rule-violating rows with per-field failure reasons.

## Architecture Diagram

```mermaid
flowchart LR
    Stream[Incoming Record Stream] --> Contract[DataContract Validator]
    Contract -->|Valid| Sketches[HyperLogLog + ReservoirSampler]
    Contract -->|Invalid| Quarantine[Quarantine Sink + Lineage Reasons]
    Sketches --> Drift[PSI / JS / KS Drift Detectors]
```

## How It Works Internally

1. `DataContract.validate_stream()` checks each record against `FieldRule` constraints (type, nullability, bounds, allowed values).
2. Valid records update per-column `HyperLogLog` and `ReservoirSampler` instances in O(1) memory; invalid records are routed to `StreamSummary.quarantined`.
3. `psi()`, `js_divergence()`, and `ks_statistic()` compare reference vs current distributions.

## Technology Stack

- Python 3.12+ (zero external runtime dependencies)

## Quick Start

```bash
PYTHONPATH=src python -m datawarden.cli demo
```

## Installation

```bash
pip install -e .
```

## Configuration

See [`.env.example`](.env.example).

## Usage Examples

```python
from datawarden import DataContract, FieldRule, psi

contract = DataContract([FieldRule("amount", float, min_val=0.0)])
summary = contract.validate_stream([{"amount": 12.5}, {"amount": -1.0}])
print(len(summary.valid_records), len(summary.quarantined))
```

## API Reference

- `DataContract(rules, reservoir_size=1024).validate_stream(records) -> StreamSummary`
- `HyperLogLog(precision=10).add(value)` / `.count()`
- `ReservoirSampler(capacity, seed=42).add(value)` / `.quantile(q)`
- `psi(reference, current, bins=10)`, `js_divergence(reference, current, bins=10)`, `ks_statistic(reference, current)`

## Testing Instructions

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Performance Benchmarks

Measured locally on Python 3.12 (`benchmarks/bench_datawarden.py`, 20,000 records with 3-field contract + HLL + reservoir):

- **Throughput**: `20,000` records in `144.88 ms` (`138,047 rec/s`)

## Design Decisions & Engineering Trade-offs

- **Single-pass sketches** ([ADR 0001](docs/adr/0001-streaming-sketches.md)): Trades ~3% cardinality estimation error for bounded O(1) memory.

## Known Limitations

- Histogram-based PSI assumes numeric distributions; categorical drift uses frequency tables.

## Roadmap

- Parquet/Arrow streaming reader
- Prometheus metrics exporter

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
