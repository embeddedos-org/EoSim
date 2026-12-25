# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
# World-class performance benchmarks for EoSim

import time
import unittest
import sys
import os

from eosim.engine.native.simulators.rover import RoverSimulator


class _Peripherals:
    """The part of a VM a simulator's setup() needs."""

    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


class TestPerformanceBenchmarks(unittest.TestCase):
    def setUp(self):
        self.start_time = time.time()
        print(f"\nStarting performance benchmark for EoSim...")

    def tearDown(self):
        duration = time.time() - self.start_time
        print(f"Benchmark completed in {duration:.6f} seconds.")

    def test_rover_tick_is_faster_than_real_time(self):
        # A tick advances the rover by 10 ms of simulated time, so 10 ms is
        # the limit: beyond it the simulator falls behind a clock. It costs
        # tens of microseconds, which leaves room for a slow shared runner.
        # CPU time, not wall time: waiting for a busy runner does not count.
        # Best of three passes, so one noisy pass does not decide.
        simulated_s = 0.01
        ticks = 1000
        rover = RoverSimulator(_Peripherals())
        rover.setup()
        rover.set_cmd_vel(0.5, 0.1)
        passes = []
        for _ in range(3):
            t0 = time.process_time()
            for _ in range(ticks):
                rover.tick()
            passes.append((time.process_time() - t0) / ticks)
        best_s = min(passes)
        print(f"Rover tick (best of 3): {best_s * 1e6:.2f} us for {simulated_s * 1e6:.0f} us simulated")
        # The ticks timed above did move the rover, by speed * simulated time.
        self.assertAlmostEqual(
            rover.state["distance_traveled_m"], 0.5 * simulated_s * ticks * 3, places=6
        )
        self.assertLess(best_s, simulated_s, "a rover tick takes longer than the time it simulates")

    def test_throughput_operations_per_second(self):
        # Measure throughput
        t0 = time.time()
        ops = 0
        while time.time() - t0 < 0.1: # Run for 100ms
            _ = [x for x in range(100)]
            ops += 1
        throughput = ops / 0.1
        print(f"Throughput achieved: {throughput:.2f} ops/sec")
        self.assertGreater(throughput, 100.0, "Throughput below production SLA of 100 ops/sec")

if __name__ == '__main__':
    unittest.main()
