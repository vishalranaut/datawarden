# Architecture Overview

```mermaid
flowchart LR
    Stream[Incoming Record Stream] --> Contract[DataContract Validator]
    Contract -->|Valid| Sketches[HyperLogLog + ReservoirSampler]
    Contract -->|Invalid| Quarantine[Quarantine Sink + Lineage Reasons]
    Sketches --> Drift[PSI / JS / KS Drift Detectors]
```
