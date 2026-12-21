# SPDX-License-Identifier: MIT
"""The navigation radar can be given a target: range, radial velocity, bearing (#404)."""

import random

import pytest

from eosim.engine.native.peripherals.sensors_navigation import RadarSensor


def _signed32(value):
    return value - (1 << 32) if value & 0x80000000 else value


def _quiet(**kwargs):
    """A radar with no measurement noise, so readings are exact."""
    return RadarSensor(noise_m=0.0, **kwargs)


@pytest.mark.parametrize("seed", range(20))
def test_without_a_target_the_sensor_behaves_as_before(seed):
    # The legacy path: same random stream, same values, nothing detected.
    random.seed(seed)
    expected = 200.0
    s = RadarSensor()
    random.seed(seed)
    for _ in range(300):
        expected = max(0, min(200, expected + random.gauss(0, 0.2)))
    random.seed(seed)
    for _ in range(300):
        s.simulate_tick()
    assert s.distance_m == expected
    assert s.velocity_mps == 0
    assert s.read_reg(0x0C) == 0


def test_a_target_in_range_and_in_the_beam_is_detected_at_its_range():
    s = _quiet()
    s.set_target(80.0)
    s.simulate_tick()
    assert s.target_detected is True
    assert s.distance_m == 80.0
    assert s.read_reg(0x00) == 8000
    assert s.read_reg(0x08) == 1


def test_a_closing_target_closes_at_the_stated_velocity():
    s = _quiet()
    s.set_target(100.0, radial_velocity_mps=-5.0)
    ranges = []
    for _ in range(10):
        s.simulate_tick()
        ranges.append(s.distance_m)
    assert ranges == [95.0, 90.0, 85.0, 80.0, 75.0, 70.0, 65.0, 60.0, 55.0, 50.0]
    assert s.velocity_mps == -5.0
    assert _signed32(s.read_reg(0x04)) == -500


def test_an_opening_target_reads_a_positive_velocity_and_leaves_the_range():
    s = _quiet(max_range_m=100)
    s.set_target(90.0, radial_velocity_mps=4.0)
    s.simulate_tick()
    s.simulate_tick()
    assert s.target_detected is True
    assert s.distance_m == 98.0
    assert _signed32(s.read_reg(0x04)) == 400
    s.simulate_tick()  # 102 m: past the maximum range
    assert s.target_detected is False
    assert s.distance_m == 100
    assert s.read_reg(0x04) == 0
    assert s.read_reg(0x08) == 0


def test_a_target_at_exactly_the_maximum_range_is_detected():
    s = _quiet(max_range_m=100)
    s.set_target(100.0)
    s.simulate_tick()
    assert s.target_detected is True


def test_a_closing_target_stops_at_the_sensor():
    s = _quiet()
    s.set_target(7.0, radial_velocity_mps=-5.0)
    for _ in range(5):
        s.simulate_tick()
    assert s.target_range_m == 0.0
    assert s.distance_m == 0.0
    assert s.target_detected is True


@pytest.mark.parametrize(
    "angle,detected", [(0, True), (60, True), (-60, True), (60.5, False), (-90, False)]
)
def test_detection_follows_the_field_of_view(angle, detected):
    s = _quiet(fov_deg=120.0)
    s.set_target(50.0, angle_deg=angle)
    s.simulate_tick()
    assert s.target_detected is detected
    if detected:
        assert _signed32(s.read_reg(0x0C)) == int(angle * 100)
    else:
        assert s.distance_m == s.max_range_m
        assert s.read_reg(0x0C) == 0


def test_a_target_outside_the_beam_still_moves():
    # Not seen is not the same as not there: steer it back in and the range
    # is where the velocity took it.
    s = _quiet()
    s.set_target(100.0, radial_velocity_mps=-10.0, angle_deg=80.0)
    for _ in range(3):
        s.simulate_tick()
    assert s.target_detected is False
    s.target_angle_deg = 10.0
    s.simulate_tick()
    assert s.target_detected is True
    assert s.distance_m == 60.0


def test_clearing_the_target_reads_nothing_there_at_once():
    s = _quiet()
    s.set_target(40.0, radial_velocity_mps=-1.0, angle_deg=5.0)
    s.simulate_tick()
    assert s.target_detected is True
    s.clear_target()
    assert s.target_detected is False
    assert s.distance_m == s.max_range_m
    assert s.read_reg(0x04) == 0
    assert s.read_reg(0x0C) == 0


def test_a_negative_range_is_refused():
    s = _quiet()
    with pytest.raises(ValueError):
        s.set_target(-1.0)
    assert s.target_range_m is None


@pytest.mark.parametrize("seed", range(20))
def test_noise_is_on_the_measurement_and_not_on_the_target(seed):
    random.seed(seed)
    s = RadarSensor()  # default noise, 0.2 m
    s.set_target(120.0, radial_velocity_mps=-2.0)
    readings = []
    for _ in range(50):
        s.simulate_tick()
        readings.append(s.distance_m)
    # The true range is exact whatever the noise drew.
    assert s.target_range_m == 20.0
    # Each reading is near the true range of its tick, and they are not exact.
    errors = [r - (120.0 - 2.0 * (i + 1)) for i, r in enumerate(readings)]
    assert max(abs(e) for e in errors) < 2.0  # ten standard deviations
    assert any(e != 0 for e in errors)


def test_the_same_seed_gives_the_same_readings():
    def run():
        random.seed(7)
        s = RadarSensor()
        s.set_target(150.0, radial_velocity_mps=-3.0)
        out = []
        for _ in range(30):
            s.simulate_tick()
            out.append(s.read_reg(0x00))
        return out

    assert run() == run()
