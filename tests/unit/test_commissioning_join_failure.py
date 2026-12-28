# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""A commissioning window ends as failed when the device cannot join the mesh."""

from eosim.engine.native.peripherals.thread import MatterCommissioning, ThreadBorderRouter
from eosim.engine.native.peripherals.wireless import BLEModule

PASSCODE = 20202021


def _failed_join():
    ble, br = BLEModule(), ThreadBorderRouter()  # no network formed
    comm = MatterCommissioning(ble, br)
    comm.open_window(3840, PASSCODE, label="lock")
    return ble, br, comm, comm.pase_exchange(PASSCODE)


def test_join_failure_ends_the_window_as_failed():
    ble, br, comm, status = _failed_join()
    assert status["state"] == comm.state == "failed"
    assert "has not formed a network" in status["last_error"]
    assert status["commissioned_rloc16"] is None
    assert ble.advertising is False
    assert ble.connected is False
    assert ble.services == []
    assert br.forwarded_packets == 0


def test_commissioning_works_once_the_network_exists():
    _, br, comm, _ = _failed_join()
    br.form_network()
    comm.open_window(3840, PASSCODE, label="lock")
    status = comm.pase_exchange(PASSCODE)
    assert status["state"] == "commissioned"
    assert status["last_error"] == ""
    assert br.mesh.get_node(0x0401).label == "lock"
