# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""ThreadBorderRouter.join_node raises ValueError when the mesh has no leader (#285)."""

import pytest

from eosim.engine.native.peripherals.thread import ROLE_ROUTER, ThreadBorderRouter


def _leaderless_router():
    br = ThreadBorderRouter()
    leader = br.form_network()
    br.join_node("light", "light")
    br.mesh.remove_node(leader.rloc16)
    assert br.mesh.leader() is None
    return br


def test_join_child_without_leader_raises_value_error():
    br = _leaderless_router()
    with pytest.raises(ValueError, match="no leader"):
        br.join_node("sensor", "sensor")


def test_join_router_without_leader_raises_value_error():
    br = _leaderless_router()
    with pytest.raises(ValueError, match="no leader"):
        br.join_node("relay", "relay", role=ROLE_ROUTER)


def test_failed_join_leaves_mesh_unchanged():
    br = _leaderless_router()
    before = set(br.mesh.nodes)
    with pytest.raises(ValueError):
        br.join_node("sensor", "sensor")
    assert set(br.mesh.nodes) == before


def test_join_after_leader_handover_still_works():
    """Guard: with a router left to promote, joins attach to the new leader (passes before and after the fix)."""
    br = ThreadBorderRouter()
    leader = br.form_network()
    router = br.join_node("relay", "relay", role=ROLE_ROUTER)
    br.mesh.remove_node(leader.rloc16)
    assert br.mesh.leader() is router
    child = br.join_node("light", "light")
    assert child.parent_rloc16 == router.rloc16
