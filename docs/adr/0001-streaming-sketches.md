# ADR 0001: Single-Pass Sketches Over Full-Column Materialization

## Status
Accepted

## Context
Computing exact distinct counts and quantiles over unbounded streams requires O(N) memory.

## Decision
Use HyperLogLog (`p=10`, 1024 registers) for cardinality and Vitter's Algorithm R reservoir sampling for bounded-memory quantile estimation.

## Consequences
Memory usage stays O(1) regardless of stream length, with ~3% standard error on cardinality.
