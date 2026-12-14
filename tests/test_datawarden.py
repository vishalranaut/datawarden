"""Tests for DataWarden sketches, drift detectors, and contract quarantine."""
import unittest

from datawarden import (
    DataContract,
    FieldRule,
    HyperLogLog,
    ReservoirSampler,
    js_divergence,
    ks_statistic,
    psi,
)


class TestDataWarden(unittest.TestCase):
    def test_hyperloglog_accuracy(self) -> None:
        hll = HyperLogLog(precision=10)
        n = 5000
        for i in range(n):
            hll.add(f"key-{i}")
        est = hll.count()
        err = abs(est - n) / n
        self.assertLess(err, 0.08, f"HLL error too high: est={est}, actual={n}")

    def test_reservoir_quantile(self) -> None:
        rs = ReservoirSampler(capacity=500, seed=1)
        for i in range(1000):
            rs.add(float(i))
        self.assertEqual(len(rs.sample), 500)
        p50 = rs.quantile(0.5)
        self.assertTrue(420 <= p50 <= 580, f"Unexpected median: {p50}")

    def test_drift_detectors(self) -> None:
        ref = [float(i % 10) for i in range(500)]
        same = [float(i % 10) for i in range(500)]
        shifted = [float((i % 10) + 8) for i in range(500)]
        self.assertLess(psi(ref, same), 0.01)
        self.assertGreater(psi(ref, shifted), 1.0)
        self.assertGreater(js_divergence(ref, shifted), 0.3)
        self.assertGreater(ks_statistic(ref, shifted), 0.5)

    def test_contract_quarantine_routing(self) -> None:
        contract = DataContract([
            FieldRule("id", int, min_val=1),
            FieldRule("score", float, min_val=0.0, max_val=1.0),
            FieldRule("env", str, allowed={"prod", "staging"}),
        ])
        rows = [
            {"id": 1, "score": 0.9, "env": "prod"},
            {"id": 0, "score": 1.5, "env": "dev"},
            {"id": True, "score": 0.5, "env": "prod"},  # bool must not pass as int
        ]
        summary = contract.validate_stream(rows)
        self.assertEqual(len(summary.valid_records), 1)
        self.assertEqual(len(summary.quarantined), 2)
        self.assertEqual(summary.quarantined[0].record_index, 1)


if __name__ == "__main__":
    unittest.main()
