"""WCETAnalyzer.schedulable() honours task deadlines."""

import math
import random
from functools import reduce

from eosim.analysis.timing import WCETAnalyzer


def _misses_deadline(tasks):
    """Preemptive deadline-monotonic schedule, synchronous release, unit time steps."""
    hyper = reduce(lambda a, b: a * b // math.gcd(a, b), (t["period_us"] for t in tasks))
    order = sorted(range(len(tasks)), key=lambda i: (tasks[i]["deadline_us"], i))
    remaining = [0] * len(tasks)
    due = [0] * len(tasks)
    for now in range(hyper + 1):
        for i, t in enumerate(tasks):
            if remaining[i] and now >= due[i]:
                return True
            if now % t["period_us"] == 0 and now < hyper:
                if remaining[i]:
                    return True
                remaining[i] = t["wcet_us"]
                due[i] = now + t["deadline_us"]
        for i in order:
            if remaining[i]:
                remaining[i] -= 1
                break
    return False


def test_deadline_shorter_than_wcet_is_not_schedulable():
    wa = WCETAnalyzer(clock_mhz=1)
    wa.add_task("t", cycles=10, period_us=100, deadline_us=5)
    assert wa.utilization() == 0.1
    assert wa.schedulable() is False


def test_deadline_defaults_to_the_period():
    wa = WCETAnalyzer(clock_mhz=168)
    wa.add_task("sensor_read", cycles=5000, period_us=1000)
    assert wa.tasks["sensor_read"]["deadline_us"] == 1000


def test_documented_example_still_schedulable():
    wa = WCETAnalyzer(clock_mhz=168)
    wa.add_task("sensor_read", cycles=5000, period_us=1000)
    wa.add_task("can_tx", cycles=2000, period_us=500)
    wa.add_task("pid_control", cycles=10000, period_us=5000)
    assert wa.schedulable() is True


def test_random_task_sets_never_claimed_schedulable_when_a_deadline_is_missed():
    claimed = 0
    for seed in range(1000):
        rng = random.Random(seed)
        wa = WCETAnalyzer(clock_mhz=1)
        for i in range(rng.randint(1, 4)):
            period = rng.choice([4, 5, 6, 8, 10, 12, 15, 20])
            wcet = rng.randint(1, max(1, period // 3))
            deadline = rng.choice([0, rng.randint(1, period)])
            wa.add_task(f"t{i}", cycles=wcet, period_us=period, deadline_us=deadline)
        tasks = [
            {
                "wcet_us": int(t["wcet_us"]),
                "period_us": int(t["period_us"]),
                "deadline_us": int(t["deadline_us"]),
            }
            for t in wa.tasks.values()
        ]
        if wa.schedulable():
            claimed += 1
            assert not _misses_deadline(tasks), (seed, tasks)
    assert claimed > 50
