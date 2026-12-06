# SPDX-License-Identifier: MIT
"""Regression tests: E_STOP in the robot-arm simulator must stop the joints (#141)."""
from eosim.engine.native.simulators.robot import RobotSimulator

START_DEG = 60.0         # off the home pose (90 deg), so the arm has a move to make
INSIDE_SAFE_CM = 5.0     # obstacle_avoidance stops below 30 cm
OUTSIDE_SAFE_CM = 200.0
STEP_DEG = 0.6           # one servo step per tick at the default speed limit


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _arm_with_a_move_in_progress():
    """An arm in obstacle_avoidance that starts off-home and is travelling home."""
    vm = FakeVM()
    sim = RobotSimulator(vm)
    sim.setup()
    servo = vm.peripherals["servo0"]
    servo.positions = [START_DEG] * servo.channels
    sim.load_scenario("obstacle_avoidance")
    return sim, servo, vm.peripherals["prox0"]


def _tick(sim, prox, distance_cm, n):
    """Tick n times with the proximity reading held (the sensor adds noise each tick)."""
    for _ in range(n):
        prox.set_value(distance_cm)
        sim.tick()


def test_joints_move_while_the_way_is_clear():
    """The control case: without an obstacle the move makes steady progress."""
    sim, servo, prox = _arm_with_a_move_in_progress()
    _tick(sim, prox, OUTSIDE_SAFE_CM, 20)
    assert sim.state["mode"] == "RUNNING"
    assert all(abs(p - (START_DEG + 20 * STEP_DEG)) < 1e-6 for p in servo.positions[:6])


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
    _tick(sim, prox, INSIDE_SAFE_CM, 1)
    held = list(servo.positions[:6])
    _tick(sim, prox, INSIDE_SAFE_CM, 10)
    assert sim.state["mode"] == "E_STOP"         # the arm did stop first
    assert list(servo.positions[:6]) == held

    _tick(sim, prox, OUTSIDE_SAFE_CM, 10)
    assert sim.state["mode"] == "RUNNING"
    # The move was not discarded: the joints travel on toward home again.
    assert all(now > before + 5 * STEP_DEG for now, before in zip(servo.positions[:6], held))


def test_estop_holds_against_a_target_written_to_the_servo_register():
    """Firmware writes targets through the register; a stop has to hold against that too."""
    sim, servo, prox = _arm_with_a_move_in_progress()
    _tick(sim, prox, INSIDE_SAFE_CM, 1)
    held = list(servo.positions[:6])

    for _ in range(50):
        prox.set_value(INSIDE_SAFE_CM)
        servo.write_reg(0, 18000)                # channel 0 target: 180 deg
        sim.tick()
    assert sim.state["mode"] == "E_STOP"
    assert list(servo.positions[:6]) == held

    _tick(sim, prox, OUTSIDE_SAFE_CM, 10)        # and the hold is released with the stop
    assert sim.state["mode"] == "RUNNING"
    assert all(now > before + 5 * STEP_DEG for now, before in zip(servo.positions[:6], held))


def test_reset_during_estop_releases_the_servo():
    """The hold lives on the servo peripheral; a reset must not leave it set."""
    sim, servo, prox = _arm_with_a_move_in_progress()
    _tick(sim, prox, INSIDE_SAFE_CM, 3)
    assert servo.holding is True

    sim.reset()
    assert servo.holding is False
    before = servo.positions[0]
    servo.write_reg(0, 18000)
    servo.simulate_tick()
    assert servo.positions[0] > before           # the servo steps again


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
