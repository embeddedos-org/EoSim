# SPDX-License-Identifier: MIT
"""Regression tests: emergency_stop must hold in the industrial PLC simulator (#143)."""
from eosim.engine.native.simulators.industrial import IndustrialSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}
    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _make_sim():
    vm = FakeVM()
    sim = IndustrialSimulator(vm)
    sim.setup()
    return sim, vm


def test_reloading_a_scenario_after_estop_does_not_run_the_motor():
    """After emergency_stop, loading another scenario must not run the motor.

    Repro from #143: conveyor_sorting runs the motor to ~491 rpm, the stop
    brings it down, then loading conveyor_sorting again ran it at full speed
    while the state still read mode E_STOP / e_stop True.
    """
    sim, vm = _make_sim()
    sim.load_scenario("conveyor_sorting")
    for _ in range(100):
        sim.tick()
    assert sim.state["conveyor_speed"] > 100, (
        f"Motor never ran: conveyor_speed {sim.state['conveyor_speed']}"
    )

    sim.load_scenario("emergency_stop")
    for _ in range(60):
        sim.tick()
    assert sim.state["e_stop"] is True
    assert sim.state["mode"] == "E_STOP"

    sim.load_scenario("conveyor_sorting")
    for _ in range(50):
        sim.tick()

    motor = vm.peripherals["motor0"]
    assert motor.enabled is False, "Motor re-enabled by a scenario loaded during E_STOP"
    assert sim.state["e_stop"] is True
    assert sim.state["mode"] == "E_STOP"
    assert sim.state["conveyor_speed"] < 50, (
        f"Motor running during E_STOP: conveyor_speed {sim.state['conveyor_speed']}"
    )


def test_estop_closes_the_valve_and_releases_the_relays():
    """The stop must put every output the simulator owns into its off state.

    Repro from #143 (shortened to 50 ticks: at 150 ticks the valve reading
    is random-walk sensitive — the temperature sensor drifts, so the batch
    can cross its 65 C target and drive the valve to 0 on its own; at 50
    ticks the valve is wide open, ~78, far from that boundary).
    """
    sim, vm = _make_sim()
    sim.load_scenario("batch_mixing")
    vm.peripherals["relay0"].states[0] = True
    for _ in range(50):
        sim.tick()
    assert vm.peripherals["valve0"].positions[0] > 0, (
        f"Valve never opened during batch_mixing: {vm.peripherals['valve0'].positions}"
    )
    assert vm.peripherals["relay0"].states[0] is True

    sim.load_scenario("emergency_stop")
    for _ in range(50):
        sim.tick()

    assert sim.state["e_stop"] is True
    assert sim.state["mode"] == "E_STOP"
    assert all(p == 0.0 for p in vm.peripherals["valve0"].positions), (
        f"Valve still open during E_STOP: {vm.peripherals['valve0'].positions}"
    )
    assert vm.peripherals["relay0"].states == [False] * 8, (
        f"Relay still energised during E_STOP: {vm.peripherals['relay0'].states}"
    )
