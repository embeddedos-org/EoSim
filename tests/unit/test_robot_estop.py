# SPDX-License-Identifier: MIT
"""Regression tests: E_STOP in the robot-arm simulator must stop the joints (#141)."""
from eosim.engine.native.simulators.robot import RobotSimulator

MOVE_TARGET = [45.0] * 6
INSIDE_SAFE_CM = 5.0     # obstacle_avoidance stops below 30 cm
OUTSIDE_SAFE_CM = 200.0


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _arm_with_a_move_in_progress():
    vm = FakeVM()
    sim = RobotSimulator(vm)
    sim.setup()
    sim.load_scenario("obstacle_avoidance")
    sim._target_joints = list(MOVE_TARGET)
    return sim, vm.peripherals["servo0"], vm.peripherals["prox0"]


def _tick(sim, prox, distance_cm, n):
    """Tick n times with the proximity reading held (the sensor adds noise each tick)."""
    for _ in range(n):
        prox.set_value(distance_cm)
        sim.tick()


def test_joints_move_while_the_way_is_clear():
    """The control case: without an obstacle the move makes progress."""
    sim, servo, prox = _arm_with_a_move_in_progress()
    _tick(sim, prox, OUTSIDE_SAFE_CM, 20)
    assert sim.state["mode"] == "RUNNING"
    assert all(p < 90.0 for p in servo.positions[:6])


def test_estop_holds_every_joint_where_it_is():
    sim, servo, prox = _arm_with_a_move_in_progress()
    _tick(sim, prox, OUTSIDE_SAFE_CM, 5)

    _tick(sim, prox, INSIDE_SAFE_CM, 1)          # the tick that detects the obstacle
    assert sim.state["mode"] == "E_STOP"
    held = list(servo.positions[:6])
    held_state = list(sim.state["joint_angles"])

    _tick(sim, prox, INSIDE_SAFE_CM, 20)
    assert sim.state["mode"] == "E_STOP"
    assert list(servo.positions[:6]) == held, "a joint moved while the mode was E_STOP"
    assert sim.state["joint_angles"] == held_state
    assert sim.state["joint_torques"] == [0.0] * 6


def test_estop_keeps_the_move_and_resumes_it_when_the_obstacle_clears():
    sim, servo, prox = _arm_with_a_move_in_progress()
    _tick(sim, prox, INSIDE_SAFE_CM, 10)
    held = list(servo.positions[:6])
    assert sim._target_joints == MOVE_TARGET     # the stop does not discard the move

    _tick(sim, prox, OUTSIDE_SAFE_CM, 10)
    assert sim.state["mode"] == "RUNNING"
    assert all(now < before for now, before in zip(servo.positions[:6], held))


def test_a_mode_other_than_estop_does_not_hold_the_joints():
    """Only E_STOP holds: a calibration move from an off-home pose still runs."""
    vm = FakeVM()
    sim = RobotSimulator(vm)
    sim.setup()
    servo = vm.peripherals["servo0"]
    servo.positions = [60.0] * servo.channels
    sim.load_scenario("home_calibration")
    assert sim.state["mode"] == "CALIBRATING"
    sim.tick()                       # the servo steps once before any command is applied
    after_first = list(servo.positions[:6])
    for _ in range(10):
        sim.tick()
    assert all(now > before for now, before in zip(servo.positions[:6], after_first))
