# SPDX-License-Identifier: MIT
"""Regression tests: a print_job ends after its last layer."""
import random

import pytest

from eosim.engine.native.simulators.printer import PrinterSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


TOTAL_LAYERS = PrinterSimulator.SCENARIOS["print_job"]["layers"]


def _run_print_job(seed, ticks):
    random.seed(seed)
    sim = PrinterSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("print_job")
    for _ in range(ticks):
        sim.tick()
    return sim


@pytest.mark.parametrize("seed", range(20))
def test_print_job_stops_after_the_last_layer(seed):
    # 200 layers at one per 10 ticks, after a warm-up of about 100 ticks:
    # 3000 ticks is well past the end of the job.
    sim = _run_print_job(seed, 3000)
    assert sim.state["layer_number"] == TOTAL_LAYERS
    assert sim.state["print_progress_pct"] == 100.0
    assert sim.state["printing"] is False

    # A finished job feeds no more filament and moves the head no more.
    snapshot = {k: sim.state[k] for k in ("filament_remaining_mm", "x_pos", "y_pos", "z_pos")}
    for _ in range(200):
        sim.tick()
    assert {k: sim.state[k] for k in snapshot} == snapshot
    assert sim.state["printing"] is False


@pytest.mark.parametrize("seed", range(5))
def test_print_job_prints_while_layers_remain(seed):
    sim = _run_print_job(seed, 1000)
    assert 0 < sim.state["layer_number"] < TOTAL_LAYERS
    assert sim.state["printing"] is True
    assert sim.state["filament_remaining_mm"] < 50000
