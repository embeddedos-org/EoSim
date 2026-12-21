# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #298: job IDs must not reach files outside the storage directory."""

import json
import os

import pytest

from eosim.core.jobs import JobQueue

OUTSIDE = {"job_id": "x", "platform": "p", "engine": "eosim", "status": "pending"}


@pytest.fixture
def layout(tmp_path):
    storage = tmp_path / "jobs"
    queue = JobQueue(str(storage))
    outside = tmp_path / "outside.json"
    outside.write_text(json.dumps(OUTSIDE), encoding="utf-8")
    return queue, outside


@pytest.mark.parametrize("job_id", ["../outside", os.path.join("..", "outside")])
def test_get_rejects_relative_escape(layout, job_id):
    queue, _ = layout
    with pytest.raises(ValueError):
        queue.get(job_id)


def test_get_rejects_absolute_path(layout):
    queue, outside = layout
    with pytest.raises(ValueError):
        queue.get(str(outside)[: -len(".json")])


def test_update_does_not_overwrite_file_outside(layout):
    queue, outside = layout
    with pytest.raises(ValueError):
        queue.update("../outside", status="hacked")
    assert json.loads(outside.read_text(encoding="utf-8")) == OUTSIDE


def test_issued_ids_still_round_trip(layout):
    """Guard: IDs the queue issues (uuid4) keep working through get and update."""
    queue, _ = layout
    job = queue.submit("stm32f4")
    assert queue.get(job.job_id) == job
    assert queue.update(job.job_id, status="done").status == "done"
    assert queue.get(job.job_id).status == "done"


def test_unknown_plain_id_still_returns_none(layout):
    """Guard: an ID with no path components that names no job is still None, not an error."""
    queue, _ = layout
    assert queue.get("no-such-job") is None
    assert queue.update("no-such-job", status="done") is None
