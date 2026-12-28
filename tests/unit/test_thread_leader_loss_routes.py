# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Routers stay reachable when a Thread mesh loses its leader."""

from eosim.engine.native.peripherals.thread import (
    ROLE_ROUTER,
    ThreadBorderRouter,
    ThreadNode,
)


def _mesh(routers):
    br = ThreadBorderRouter()
    br.form_network()
    for i in range(routers):
        br.join_node("router-%d" % i, role=ROLE_ROUTER)
    return br.mesh


def test_remaining_routers_route_through_the_new_leader():
    mesh = _mesh(3)  # leader 0x0400, routers 0x0800, 0x0c00, 0x1000
    mesh.remove_node(0x0400)
    assert mesh.leader().rloc16 == 0x0800
    assert mesh.interrogate()["routes"] == {
        "0x0800": ["0x0800"],
        "0x0c00": ["0x0800", "0x0c00"],
        "0x1000": ["0x0800", "0x1000"],
    }


def test_a_second_leader_loss_is_survived_too():
    mesh = _mesh(3)
    mesh.remove_node(0x0400)
    mesh.remove_node(0x0800)
    assert mesh.leader().rloc16 == 0x0C00
    assert mesh.route_to(0x1000) == ["0x0c00", "0x1000"]


def test_router_with_a_surviving_parent_keeps_it():
    mesh = _mesh(2)
    mesh.add_node(ThreadNode(0x1000, "far", role=ROLE_ROUTER, parent_rloc16=0x0C00))
    mesh.remove_node(0x0400)
    assert mesh.route_to(0x1000) == ["0x0800", "0x0c00", "0x1000"]


def test_removing_an_ordinary_router_changes_no_other_router():
    mesh = _mesh(3)
    mesh.remove_node(0x0800)
    assert mesh.leader().rloc16 == 0x0400
    assert mesh.route_to(0x0C00) == ["0x0400", "0x0c00"]
