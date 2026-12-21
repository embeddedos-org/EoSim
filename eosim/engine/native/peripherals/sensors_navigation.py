# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Navigation sensor peripherals for EoSim simulation."""

import math
import random

from eosim.engine.native.peripherals.sensors import SensorBase


class RadarSensor(SensorBase):
    """Radar distance/velocity sensor.

    With no target set (the default) the sensor behaves as it always has: the
    distance wanders just under the maximum range, the velocity reads 0, and
    a detection needs the distance to wander below 90 % of the maximum range.

    ``set_target()`` gives it one point target. One tick is ``TICK_S`` seconds
    (0.01, the step the GPS peripheral moves by): each tick the target's range
    moves by its radial velocity times ``TICK_S`` (negative closes, positive
    opens); a closing target stops at 0 and its velocity becomes 0 there. The target moves before it is measured, so the
    first reading after ``set_target()`` is one step on from the range given.
    The target is detected while its range is within ``max_range_m`` and its
    bearing within half of ``fov_deg`` either side of boresight. Detected, the
    registers read the measured range (true range plus Gaussian noise of
    ``noise_m``), the radial velocity and the bearing. Not detected, they read
    "nothing there": maximum range, 0, 0.

    Registers (little-endian, signed values in two's complement):
    0x00 range, cm; 0x04 radial velocity, cm/s; 0x08 detected, 0 or 1;
    0x0C bearing, 0.01 degree.
    """

    TICK_S = 0.01

    def __init__(
        self,
        name="radar0",
        base_addr=0x40130000,
        max_range_m=200,
        fov_deg=120.0,
        noise_m=0.2,
    ):
        super().__init__(name, base_addr)
        self.distance_m = max_range_m
        self.velocity_mps = 0
        self.angle_deg = 0.0
        self.max_range_m = max_range_m
        self.fov_deg = fov_deg
        self.noise_m = noise_m
        self.target_detected = False
        # The target's true state; None until set_target().
        self.target_range_m = None
        self.target_velocity_mps = 0.0
        self.target_angle_deg = 0.0

    def set_target(self, range_m, radial_velocity_mps=0.0, angle_deg=0.0):
        """Place one point target. It is measured from the next tick on.

        All three values must be finite numbers and the range 0 or more;
        otherwise ValueError (or TypeError) is raised and nothing changes.
        """
        range_m = float(range_m)
        radial_velocity_mps = float(radial_velocity_mps)
        angle_deg = float(angle_deg)
        if not all(math.isfinite(v) for v in (range_m, radial_velocity_mps, angle_deg)):
            raise ValueError("range, radial velocity and angle must be finite")
        if range_m < 0:
            raise ValueError("range_m must be 0 or more")
        self.target_range_m = range_m
        self.target_velocity_mps = radial_velocity_mps
        self.target_angle_deg = angle_deg

    def clear_target(self):
        """Remove the target. The registers read "nothing there" at once."""
        self.target_range_m = None
        self.target_velocity_mps = 0.0
        self.target_angle_deg = 0.0
        self._nothing_there()

    def _nothing_there(self):
        self.distance_m = self.max_range_m
        self.velocity_mps = 0
        self.angle_deg = 0.0
        self.target_detected = False

    def simulate_tick(self):
        super().simulate_tick()
        if self.target_range_m is None:
            self.distance_m += random.gauss(0, 0.2)
            self.distance_m = max(0, min(self.max_range_m, self.distance_m))
            self.target_detected = self.distance_m < self.max_range_m * 0.9
            return
        # A target cannot pass through the sensor: it stops at 0, and a
        # stopped target has no closing velocity left to report.
        step_m = self.target_velocity_mps * self.TICK_S
        self.target_range_m += step_m
        if self.target_range_m <= 0.0:
            self.target_range_m = 0.0
            self.target_velocity_mps = 0.0
        in_range = self.target_range_m <= self.max_range_m
        in_beam = abs(self.target_angle_deg) <= self.fov_deg / 2
        if not (in_range and in_beam):
            self._nothing_there()
            return
        measured = self.target_range_m + random.gauss(0, self.noise_m)
        self.distance_m = max(0.0, min(self.max_range_m, measured))
        self.velocity_mps = self.target_velocity_mps
        self.angle_deg = self.target_angle_deg
        self.target_detected = True

    def read_reg(self, offset):
        if offset == 0x00:
            return int(self.distance_m * 100) & 0xFFFFFFFF
        if offset == 0x04:
            return int(self.velocity_mps * 100) & 0xFFFFFFFF
        if offset == 0x08:
            return int(self.target_detected)
        if offset == 0x0C:
            return round(self.angle_deg * 100) & 0xFFFFFFFF
        return 0


class LidarSensor(SensorBase):
    """LiDAR time-of-flight sensor."""

    def __init__(self, name="lidar0", base_addr=0x40130100, max_range_m=100):
        super().__init__(name, base_addr)
        self.distance_m = 50.0
        self.max_range_m = max_range_m
        self.points_per_sec = 100000

    def simulate_tick(self):
        super().simulate_tick()
        self.distance_m += random.gauss(0, 0.1)
        self.distance_m = max(0.1, min(self.max_range_m, self.distance_m))

    def read_reg(self, offset):
        if offset == 0x00:
            return int(self.distance_m * 1000) & 0xFFFFFFFF
        return 0


class DepthSounder(SensorBase):
    """Marine depth sounder / echo sounder."""

    def __init__(self, name="depth0", base_addr=0x40130200, max_depth_m=500):
        super().__init__(name, base_addr)
        self.depth_m = 50.0
        self.max_depth_m = max_depth_m

    def simulate_tick(self):
        super().simulate_tick()
        self.depth_m += random.gauss(0, 0.2)
        self.depth_m = max(0.5, min(self.max_depth_m, self.depth_m))

    def read_reg(self, offset):
        if offset == 0x00:
            return int(self.depth_m * 100) & 0xFFFFFFFF
        return 0


class SonarSensor(SensorBase):
    """Active/passive sonar sensor."""

    def __init__(self, name="sonar0", base_addr=0x40130300, max_range_m=1000):
        super().__init__(name, base_addr)
        self.range_m = 0
        self.bearing_deg = 0
        self.max_range_m = max_range_m
        self.contacts = 0

    def simulate_tick(self):
        super().simulate_tick()
        self.contacts = max(0, int(random.gauss(2, 1)))

    def read_reg(self, offset):
        if offset == 0x00:
            return int(self.range_m) & 0xFFFFFFFF
        if offset == 0x04:
            return int(self.bearing_deg * 10) & 0xFFFFFFFF
        if offset == 0x08:
            return self.contacts
        return 0


class CompassSensor(SensorBase):
    """Digital compass / magnetometer heading sensor."""

    def __init__(self, name="compass0", base_addr=0x40130400):
        super().__init__(name, base_addr)
        self.heading_deg = 0.0

    def simulate_tick(self):
        super().simulate_tick()
        self.heading_deg += random.gauss(0, 0.1)
        self.heading_deg = self.heading_deg % 360

    def read_reg(self, offset):
        if offset == 0x00:
            return int(self.heading_deg * 10) & 0xFFFFFFFF
        return 0
