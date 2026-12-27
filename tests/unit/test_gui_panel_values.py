# SPDX-License-Identifier: MIT
"""The domain panels show the values the simulators publish.

The panel's label writer is replaced by a dict, so these tests need no display.
"""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from eosim.gui.simulator_app import SimulatorApp


def running(product):
    app = SimulatorApp()
    app.build_and_run(product)
    return app


def shown(update, app):
    """Run one of TkPeripheralPanel's _update_* methods; return label -> text."""
    pytest.importorskip("tkinter")
    from eosim.gui.tk_app import TkPeripheralPanel

    labels = {}
    panel = SimpleNamespace(
        _joint_bars=[], _domain_widgets={}, _set_kv=lambda key, value: labels.update({key: str(value)})
    )
    args = [app.vm] if update == "_update_industrial" else []
    getattr(TkPeripheralPanel, update)(panel, app.get_state(), *args)
    return labels


def test_robot_panel_shows_the_gripper():
    app = running("robot_controller")
    app.simulator.load_scenario("pick_and_place")
    seen = set()
    for _ in range(2000):
        app.tick()
        text = shown("_update_robot", app)["Gripper"]
        assert text == ("open" if app.get_state()["gripper_open"] else "closed")
        seen.add(text)
    assert seen == {"open", "closed"}


def test_robot_panel_shows_obstacle_and_mode():
    app = running("robot_controller")
    app.simulator.load_scenario("obstacle_avoidance")
    app.tick()
    labels = shown("_update_robot", app)
    state = app.get_state()
    assert state["obstacle_dist_cm"] > 0
    assert labels["Obstacle (cm)"] == f"{state['obstacle_dist_cm']:.0f}"
    assert labels["Op Mode"] == state["mode"] != "IDLE"


def test_robot_3d_title_shows_the_mode():
    from eosim.gui.renderers.robot import RobotRenderer

    app = running("robot_controller")
    app.simulator.load_scenario("home_calibration")
    ax = MagicMock()
    RobotRenderer().update(ax, app.get_state())
    assert "CALIBRATING" in ax.set_title.call_args.args[0]


def test_aircraft_panel_shows_gear_down_on_the_ground():
    app = running("fixed_wing")
    assert app.get_state()["gear_down"] is True
    assert shown("_update_aircraft", app)["Gear"] == "DOWN"


def test_aircraft_panel_shows_gear_and_flaps():
    app = running("fixed_wing")
    app.simulator.load_scenario("approach")
    labels = shown("_update_aircraft", app)
    assert labels["Gear"] == "DOWN"
    assert labels["Flaps"] == "20\u00b0"
    app.simulator.state["gear_down"] = False
    assert shown("_update_aircraft", app)["Gear"] == "UP"


def test_plc_panel_shows_the_motor():
    app = running("industrial_plc")
    assert shown("_update_industrial", app)["Motor Status"] == "off"
    app.simulator.load_scenario("conveyor_sorting")
    assert shown("_update_industrial", app)["Motor Status"] == "on"
    app.simulator.load_scenario("emergency_stop")
    assert shown("_update_industrial", app)["Motor Status"] == "off"
