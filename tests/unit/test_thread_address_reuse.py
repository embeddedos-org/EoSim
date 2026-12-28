# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Thread RLOC16 addresses of nodes that left the mesh can be used again."""

import pytest

from eosim.engine.native.peripherals.thread import (
    MAX_CHILDREN_PER_ROUTER,
    MAX_ROUTERS,
    ROLE_CHILD,
    ROLE_ROUTER,
    ThreadBorderRouter,
)

LIMITS = [(ROLE_CHILD, MAX_CHILDREN_PER_ROUTER), (ROLE_ROUTER, MAX_ROUTERS - 1)]


@pytest.fixture
def br():
    br = ThreadBorderRouter()
    br.form_network()  # the border router itself is router 1
    return br


@pytest.mark.parametrize("role, limit", LIMITS)
def test_a_device_can_rejoin_more_often_than_the_table_is_long(br, role, limit):
    for _ in range(2 * limit + 5):
        node = br.join_node("sensor", role=role)
        assert br.mesh.route_to(node.rloc16)
        br.mesh.remove_node(node.rloc16)
    assert len(br.mesh.nodes) == 1


@pytest.mark.parametrize("role, limit", LIMITS)
def test_the_limit_counts_nodes_in_the_mesh(br, role, limit):
    nodes = [br.join_node("n", role=role) for _ in range(limit)]
    assert len({n.rloc16 for n in nodes}) == limit
    assert [n.rloc16 for n in nodes] == sorted(n.rloc16 for n in nodes)
    with pytest.raises(ValueError, match="table full"):
        br.join_node("one too many", role=role)
    gone = nodes[7].rloc16
    br.mesh.remove_node(gone)
    assert br.join_node("replacement", role=role).rloc16 == gone


def test_a_freed_address_is_not_reused_at_once(br):
    first = br.join_node("a").rloc16
    br.mesh.remove_node(first)
    assert br.join_node("b").rloc16 == first + 1
