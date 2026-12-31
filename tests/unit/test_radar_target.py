# SPDX-License-Identifier: MIT
"""The navigation radar can be given a target: range, radial velocity, bearing (#404)."""

import math
import random

import pytest

from eosim.engine.native.peripherals.sensors import GPSModule
from eosim.engine.native.peripherals.sensors_navigation import RadarSensor

TICKS_PER_S = 100


def _signed32(value):
    return value - (1 << 32) if value & 0x80000000 else value


def _quiet(**kwargs):
    """A radar with no measurement noise, so readings are exact."""
    return RadarSensor(noise_m=0.0, **kwargs)


def _run(sensor, ticks):
    for _ in range(ticks):
        sensor.simulate_tick()


@pytest.mark.parametrize("noise_m", [0.2, 0.0, 1.5])
@pytest.mark.parametrize("seed", range(10))
def test_without_a_target_the_sensor_behaves_as_before(seed, noise_m):
    # The legacy path, replayed from master's arithmetic: same random stream,
    # same distance, same detection rule, whatever noise_m says (it belongs
    # to the target path only). A 20 m range detects within a few ticks, so
    # the detection rule is exercised both ways.
    max_range = 20
    random.seed(seed)
    s = RadarSensor(max_range_m=max_range, noise_m=noise_m)
    distance = max_range
    shadow = random.Random(seed)
    seen = set()
    for _ in range(300):
        distance = max(0, min(max_range, distance + shadow.gauss(0, 0.2)))
        detected = distance < max_range * 0.9
        s.simulate_tick()
        assert s.distance_m == distance
        assert s.target_detected is detected
        assert s.read_reg(0x00) == int(distance * 100) & 0xFFFFFFFF
        assert s.read_reg(0x08) == int(detected)
        assert s.read_reg(0x04) == 0
        assert s.read_reg(0x0C) == 0
        seen.add(detected)
    assert random.getstate() == shadow.getstate()
    assert seen == {True, False}


def test_the_tick_is_the_gps_tick():
    # The same velocity for the same ticks moves a radar target and a GPS
    # fix the same distance: the two peripherals share one time base.
    assert RadarSensor.TICK_S == 1 / TICKS_PER_S
    gps = GPSModule()
    gps.latitude = 0.0
    lat0 = gps.latitude
    gps.speed_mps = 100.0
    gps.heading_deg = 0.0
    random.seed(3)
    _run(gps, 500)
    gps_m = (gps.latitude - lat0) * 111320
    radar = _quiet(max_range_m=1000)
    radar.set_target(0.0, radial_velocity_mps=100.0)
    _run(radar, 500)
    assert radar.target_range_m == pytest.approx(500.0)
    assert gps_m == pytest.approx(500.0, abs=5.0)  # GPS position noise


def test_a_target_in_range_and_in_the_beam_is_detected_at_its_range():
    s = _quiet()
    s.set_target(80.0)
    s.simulate_tick()
    assert s.target_detected is True
    assert s.distance_m == 80.0
    assert s.read_reg(0x00) == 8000
    assert s.read_reg(0x08) == 1


def test_a_target_is_measured_from_the_next_tick_and_has_moved_by_then():
    s = _quiet()
    s.set_target(80.0, radial_velocity_mps=-5.0)
    # Nothing is read until a tick has run.
    assert s.target_detected is False
    assert s.distance_m == s.max_range_m
    assert s.read_reg(0x04) == 0
    s.simulate_tick()
    assert s.distance_m == pytest.approx(79.95)


def test_a_closing_target_closes_at_the_stated_velocity():
    s = _quiet()
    s.set_target(100.0, radial_velocity_mps=-5.0)
    ranges = []
    for _ in range(10):
        _run(s, TICKS_PER_S)
        ranges.append(s.distance_m)
    assert ranges == pytest.approx([95.0, 90.0, 85.0, 80.0, 75.0, 70.0, 65.0, 60.0, 55.0, 50.0])
    assert s.velocity_mps == -5.0
    assert _signed32(s.read_reg(0x04)) == -500


def test_an_opening_target_reads_a_positive_velocity_and_leaves_the_range():
    s = _quiet(max_range_m=100)
    s.set_target(90.0, radial_velocity_mps=4.0)
    _run(s, 2 * TICKS_PER_S)
    assert s.target_detected is True
    assert s.distance_m == pytest.approx(98.0)
    assert _signed32(s.read_reg(0x04)) == 400
    _run(s, TICKS_PER_S)  # 102 m: past the maximum range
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
    _run(s, 5 * TICKS_PER_S)
    assert s.target_range_m == 0.0
    assert s.distance_m == 0.0
    assert s.target_detected is True
    # Stopped is stopped: the velocity register does not go on closing.
    assert s.velocity_mps == 0.0
    assert s.read_reg(0x04) == 0


def test_a_target_at_the_sensor_can_open_again():
    s = _quiet()
    s.set_target(0.0, radial_velocity_mps=3.0)
    _run(s, TICKS_PER_S)
    assert s.distance_m == pytest.approx(3.0)
    assert _signed32(s.read_reg(0x04)) == 300


@pytest.mark.parametrize(
    "angle,register,detected",
    [
        (0, 0, True),
        (60, 6000, True),
        (-60, -6000, True),
        (1.15, 115, True),  # 1.15 * 100 is 114.99999999999999: rounded, not cut
        (-0.29, -29, True),
        (60.5, 0, False),
        (-90, 0, False),
    ],
)
def test_detection_and_the_bearing_register_follow_the_field_of_view(angle, register, detected):
    s = _quiet(fov_deg=120.0)
    s.set_target(50.0, angle_deg=angle)
    s.simulate_tick()
    assert s.target_detected is detected
    assert _signed32(s.read_reg(0x0C)) == register
    if not detected:
        assert s.distance_m == s.max_range_m


def test_a_target_outside_the_beam_still_moves():
    # Not seen is not the same as not there: steer it back in and the range
    # is where the velocity took it.
    s = _quiet()
    s.set_target(100.0, radial_velocity_mps=-10.0, angle_deg=80.0)
    random.seed(11)
    before = random.getstate()
    _run(s, 3 * TICKS_PER_S)
    assert s.target_detected is False
    assert random.getstate() == before  # no measurement, no noise drawn
    s.target_angle_deg = 10.0
    _run(s, TICKS_PER_S)
    assert s.target_detected is True
    assert s.distance_m == pytest.approx(60.0)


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


@pytest.mark.parametrize(
    "args",
    [
        (-1.0,),
        (math.nan,),
        (math.inf,),
        (50.0, math.nan),
        (50.0, -math.inf),
        (50.0, 0.0, math.nan),
        (5.0, None),
        ("far",),
    ],
)
def test_a_target_that_is_not_a_finite_range_velocity_and_angle_is_refused_whole(args):
    s = _quiet()
    s.set_target(30.0, radial_velocity_mps=-1.0, angle_deg=2.0)
    with pytest.raises((ValueError, TypeError)):
        s.set_target(*args)
    # The target that was there is untouched: nothing was half-applied.
    assert (s.target_range_m, s.target_velocity_mps, s.target_angle_deg) == (30.0, -1.0, 2.0)
    s.simulate_tick()
    assert s.read_reg(0x00) == 2999
    assert _signed32(s.read_reg(0x04)) == -100


@pytest.mark.parametrize("seed", range(20))
def test_noise_is_on_the_measurement_and_not_on_the_target(seed):
    random.seed(seed)
    s = RadarSensor()  # default noise, 0.2 m
    s.set_target(120.0, radial_velocity_mps=-200.0)
    errors = []
    for i in range(50):
        s.simulate_tick()
        errors.append(s.distance_m - (120.0 - 2.0 * (i + 1)))
    # The true range is exact whatever the noise drew.
    assert s.target_range_m == pytest.approx(20.0)
    # The readings scatter by the stated 0.2 m, one draw for each tick.
    assert max(abs(e) for e in errors) < 1.0  # five standard deviations
    spread = math.sqrt(sum(e * e for e in errors) / len(errors))
    assert 0.1 < spread < 0.3
    shadow = random.Random(seed)
    for _ in range(50):
        shadow.gauss(0, 0.2)
    assert random.getstate() == shadow.getstate()


@pytest.mark.parametrize("seed", range(20))
def test_a_noisy_reading_stays_inside_the_range_scale(seed):
    random.seed(seed)
    near = RadarSensor(max_range_m=100, noise_m=5.0)
    near.set_target(0.0)
    far = RadarSensor(max_range_m=100, noise_m=5.0)
    far.set_target(100.0)
    for _ in range(100):
        near.simulate_tick()
        far.simulate_tick()
        assert 0.0 <= near.distance_m <= 100
        assert 0.0 <= far.distance_m <= 100
        assert far.target_detected is True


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
