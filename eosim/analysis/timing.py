# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Worst-case execution time (WCET) analysis."""


class WCETAnalyzer:
    """Static WCET estimation for embedded tasks."""

    def __init__(self, clock_mhz=100):
        self.clock_mhz = clock_mhz
        self.tasks = {}

    def add_task(self, name, cycles, period_us=0, deadline_us=0):
        period_us = period_us or cycles / self.clock_mhz * 2
        self.tasks[name] = {
            "cycles": cycles,
            "wcet_us": cycles / self.clock_mhz,
            "period_us": period_us,
            # An implicit deadline is the end of the period.
            "deadline_us": deadline_us or period_us,
        }

    def utilization(self):
        total = 0
        for t in self.tasks.values():
            if t["period_us"] > 0:
                total += t["wcet_us"] / t["period_us"]
        return total

    def density(self):
        """Sum of wcet / min(deadline, period): utilization when deadlines are implicit."""
        total = 0
        for t in self.tasks.values():
            window = min(t["deadline_us"], t["period_us"])
            if window > 0:
                total += t["wcet_us"] / window
        return total

    def schedulable(self):
        """Liu & Layland test, on density so that a deadline shorter than the period counts."""
        n = len(self.tasks)
        if n == 0:
            return True
        bound = n * (2 ** (1 / n) - 1)
        return self.density() <= bound

    def report(self):
        return {
            "tasks": self.tasks,
            "utilization": self.utilization(),
            "schedulable": self.schedulable(),
            "clock_mhz": self.clock_mhz,
        }
