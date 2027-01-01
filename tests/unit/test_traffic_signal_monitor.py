# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""An independent signal monitor watching the traffic simulator.

The simulator checks itself with ``conflicting_greens()``: its own table, one
tick at a time. That cannot see a wrong *sequence*, such as a green that never
came or a clearance cut short. This monitor is a second opinion. It reads only
the published signal map and keeps its own conflict table, written from the
intersection: two crossing roads and one all-way pedestrian phase.

Not checked while an emergency request is involved: how a vehicle green ends.
A request for the road that is already green drops it without a yellow (#332).
"""

import random

import pytest

from eosim.engine.native.simulators.traffic import TrafficSimulator

VEHICLES = ("north", "south", "east", "west")
CONFLICTS = [(a, b) for a in ("north", "south") for b in ("east", "west")]
CONFLICTS += [(a, "pedestrian") for a in VEHICLES]
GO = ("green", "walk")

YELLOW_S = 3
PED_CLEAR_S = 4
MIN_GREEN_S = 7


class _VM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


class Monitor:
    """Watches one signal map per tick; ``faults`` lists what it objects to."""

    def __init__(self, vehicle_changes=True):
        self.vehicle_changes = vehicle_changes
        self.faults = []
        self.greens = dict.fromkeys(VEHICLES, 0)
        self.walks = 0
        self._shown = {}
        self._ticks = {}
        self._t = 0

    def sample(self, signals):
        self._t += 1
        for a, b in CONFLICTS:
            if signals[a] in GO and signals[b] in GO:
                self._fault("conflict", a + "/" + b)
        # Going to flash is what a controller does on a fault, from any state.
        flashing = any(signals[a].startswith("flashing") for a in VEHICLES)
        for head, now in signals.items():
            if now == "green":
                self.greens[head] += 1
            before = self._shown.get(head)
            if now == before:
                self._ticks[head] += 1
                continue
            if now == "walk":
                self.walks += 1
            if before is not None and not flashing:
                self._change(head, before, now, self._ticks[head])
            self._shown[head] = now
            self._ticks[head] = 1

    def _change(self, head, before, now, ticks):
        if before == "walk" and now != "flashing_dont_walk":
            self._fault("walk without clearance", head)
        if before == "flashing_dont_walk" and ticks < PED_CLEAR_S:
            self._fault("short pedestrian clearance", head)
        if not self.vehicle_changes:
            return
        if before == "green" and now != "yellow":
            self._fault("green without yellow", head)
        if before == "green" and ticks < MIN_GREEN_S:
            self._fault("short green", head)
        if before == "yellow" and ticks < YELLOW_S:
            self._fault("short yellow", head)
        if now == "yellow" and before != "green":
            self._fault("yellow without green", head)

    def _fault(self, kind, where):
        self.faults.append((self._t, kind, where))


def _watch(ticks, drive=None, scenario=None, vehicle_changes=True):
    sim = TrafficSimulator(_VM())
    sim.setup()
    if scenario:
        sim.load_scenario(scenario)
    monitor = Monitor(vehicle_changes)
    for t in range(1, ticks + 1):
        if drive:
            drive(sim, t)
        sim.tick()
        monitor.sample(sim.get_state()["signals"])
    return monitor


@pytest.mark.parametrize("scenario", [None, *TrafficSimulator.SCENARIOS])
def test_monitor_accepts_every_scenario(scenario):
    monitor = _watch(600, scenario=scenario, vehicle_changes=scenario != "emergency_vehicle")
    assert monitor.faults == []


@pytest.mark.parametrize("second", range(11, 40))
def test_second_press_does_not_remove_a_green(second):
    """#812: the second press used to turn the next road red-yellow-red."""

    def press(sim, t):
        if t in (10, second):
            sim.request_pedestrian()

    monitor = _watch(90, press)
    assert monitor.faults == []
    assert monitor.walks >= 1
    assert min(monitor.greens.values()) >= MIN_GREEN_S


def test_stuck_button_leaves_every_road_its_green():
    """#812: with the button held down, no road was ever green again."""
    monitor = _watch(840, lambda sim, t: sim.request_pedestrian())
    assert monitor.faults == []
    # green 7, yellow 3, walk 7, clearance 4: one road is served every 21 ticks.
    assert monitor.greens == dict.fromkeys(VEHICLES, 840 // 42 * MIN_GREEN_S)


def test_press_after_the_minimum_green_is_served_at_once():
    phases = []

    def press(sim, t):
        phases.append(sim.get_state()["phase"])
        if t == 10:
            sim.request_pedestrian()

    _watch(12, press)
    assert phases[9:] == ["green_ns", "yellow_ns", "yellow_ns"]


def test_a_green_shorter_than_the_minimum_still_ends_on_time():
    def drive(sim, t):
        sim.state["green_time_s"] = 5
        sim.request_pedestrian()

    sim = TrafficSimulator(_VM())
    sim.setup()
    phases = []
    for t in range(1, 9):
        drive(sim, t)
        sim.tick()
        phases.append(sim.get_state()["phase"])
    assert phases == ["green_ns"] * 5 + ["yellow_ns"] * 3


@pytest.mark.parametrize("ring", ["ns", "ew"])
@pytest.mark.parametrize("start", range(11, 30))
@pytest.mark.parametrize("held", [1, 2, 3, 4, 6])
def test_cancelled_emergency_keeps_the_pedestrian_clearance(ring, start, held):
    """#813: cancelling dropped the rest of the clearance."""

    def drive(sim, t):
        if t == 10:
            sim.request_pedestrian()
        if t == start:
            sim.request_emergency(ring)
        if t == start + held:
            sim.clear_emergency()

    monitor = _watch(80, drive, vehicle_changes=False)
    assert monitor.faults == []
    # A press at tick 10 is served from tick 14; the emergency keeps an unserved one.
    assert monitor.walks == 1


def test_cancelled_emergency_shows_the_configured_clearance_exactly():
    sim = TrafficSimulator(_VM())
    sim.setup()
    sim.state["ped_clear_time_s"] = 6
    phases = []
    for t in range(1, 40):
        if t == 10:
            sim.request_pedestrian()
        if t == 15:  # during the walk, so the emergency shows the first tick
            sim.request_emergency("ns")
        if t == 17:
            sim.clear_emergency()
        sim.tick()
        phases.append(sim.get_state()["phase"])
    assert phases[13:23] == ["ped_walk"] + ["ped_clear"] * 6 + ["all_red"] * 2 + ["green_ns"]


@pytest.mark.parametrize("start", range(14, 26))
@pytest.mark.parametrize("held", [1, 2, 3, 30])
def test_emergency_does_not_restart_a_running_clearance(start, held):
    """The walk ends early, but the clearance is shown for its length, not longer."""
    sim = TrafficSimulator(_VM())
    sim.setup()
    phases = []
    for t in range(1, 70):
        if t == 10:
            sim.request_pedestrian()
        if t == start:
            sim.request_emergency("ns")
        if t == start + 1 and held > 1:
            sim.request_emergency("ew")  # the request changes roads on the way
        if t == start + held:
            sim.clear_emergency()
        sim.tick()
        phases.append(sim.get_state()["phase"])
    assert phases.count("ped_clear") == PED_CLEAR_S


def test_minimum_green_is_configurable():
    sim = TrafficSimulator(_VM())
    sim.setup()
    sim.state["min_green_s"] = 12
    phases = []
    for _ in range(14):
        sim.request_pedestrian()
        sim.tick()
        phases.append(sim.get_state()["phase"])
    assert phases == ["green_ns"] * 12 + ["yellow_ns"] * 2


def test_random_inputs_never_shorten_a_pedestrian_clearance():
    rng = random.Random(20261230)

    def drive(sim, t):
        r = rng.random()
        if r < 0.02:
            sim.request_emergency(rng.choice(("ns", "ew")))
        elif r < 0.07:
            sim.clear_emergency()
        elif r < 0.12:
            sim.request_pedestrian()

    monitor = _watch(20000, drive, vehicle_changes=False)
    assert monitor.faults == []
    assert monitor.walks > 0
    assert min(monitor.greens.values()) > 0


# The monitor has to be able to object. Each case is a sequence it must refuse.
_NS = {"north": "green", "south": "green", "east": "red", "west": "red", "pedestrian": "dont_walk"}
_NS_YELLOW = dict(_NS, north="yellow", south="yellow")
_RED = dict(_NS, north="red", south="red")
_WALK = dict(_RED, pedestrian="walk")
_CLEAR = dict(_RED, pedestrian="flashing_dont_walk")


@pytest.mark.parametrize(
    ("frames", "kind"),
    [
        ([dict(_NS, east="green")], "conflict"),
        ([dict(_NS, pedestrian="walk")], "conflict"),
        ([_NS] * 7 + [_RED], "green without yellow"),
        ([_NS] * 6 + [_NS_YELLOW], "short green"),
        ([_NS] * 7 + [_NS_YELLOW] * 2 + [_RED], "short yellow"),
        ([_RED, _NS_YELLOW], "yellow without green"),
        ([_WALK, _RED], "walk without clearance"),
        ([_WALK] + [_CLEAR] * 3 + [_RED], "short pedestrian clearance"),
    ],
)
def test_monitor_objects_to_a_wrong_sequence(frames, kind):
    monitor = Monitor()
    for frame in frames:
        monitor.sample(frame)
    assert {fault[1] for fault in monitor.faults} == {kind}
