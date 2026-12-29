# SPDX-License-Identifier: MIT
"""Each product gets the 3D view of its own kind of machine.

Tk widgets and the matplotlib axes are mocks, so these tests need no display.
"""
from unittest.mock import MagicMock, patch

import pytest

from eosim.engine.native.simulators.drone import DroneSimulator
from eosim.gui.renderers import get_renderer
from eosim.gui.renderers.drone import DroneRenderer
from eosim.gui.renderers.satellite import SatelliteRenderer

WIDGETS = [
    "_build_panel", "periph_panel", "viewer_3d", "gpio_panel", "cpu_panel",
    "uart_terminal", "memory_view", "_toolbar_product_var", "_scenario_combo",
    "_btn_build", "_btn_pause", "_btn_step", "_btn_stop", "_btn_reset",
    "_btn_load_scenario", "_status_arch", "_status_product", "_status_mode",
    "_status_cycles", "_status_elapsed", "_schedule_update",
]


def view_after_build(product):
    """Press Build & Run for *product* and return the 3D view it selects."""
    pytest.importorskip("tkinter")
    from eosim.gui.simulator_app import SimulatorApp
    from eosim.gui.tk_app import TkSimulatorApp

    window = TkSimulatorApp.__new__(TkSimulatorApp)
    window._app = SimulatorApp()
    for name in WIDGETS:
        setattr(window, name, MagicMock())
    window._build_panel.get_selected_product_name.return_value = product
    window._build_panel.get_build_config.return_value = {"arch": "arm", "ram_mb": 8}
    window._on_build()
    (domain,), _ = window.viewer_3d.set_domain.call_args
    return get_renderer(domain).DISPLAY_NAME


@pytest.mark.parametrize(
    "product, view",
    [
        ("cubesat", "Satellite"),
        ("drone_controller", "Drone"),
        ("ag_drone", "Drone"),
        ("fixed_wing", "Aircraft"),
        ("robot_controller", "Robot Arm"),
        ("weather_station_sim", "Weather System"),
    ],
)
def test_product_gets_its_own_view(product, view):
    assert view_after_build(product) == view


def test_satellite_moves_around_its_orbit():
    renderer = SatelliteRenderer()
    ax = MagicMock()
    for _ in range(100):
        renderer.update(ax, {"orbit_alt_km": 550})
    positions = {call.args[:2] for call in ax.quiver.call_args_list}
    assert len(positions) == 100


def test_satellite_eclipse_shading_is_one_artist():
    ax = MagicMock()
    SatelliteRenderer().update(ax, {"in_eclipse": True})
    assert ax.scatter.call_count == 1


def test_satellite_eclipse_shades_only_the_minus_x_half():
    ax = MagicMock()
    SatelliteRenderer().update(ax, {"in_eclipse": True})
    xs = [x for call in ax.scatter.call_args_list for x in call.args[0]]
    assert max(xs) < 1e-9
    assert min(xs) == pytest.approx(-SatelliteRenderer._EARTH_R)


@pytest.fixture
def viewer():
    """The 3D panel with mock axes and canvas."""
    pytest.importorskip("tkinter")
    from eosim.gui.widgets import viewer_3d

    panel = viewer_3d.Viewer3DPanel.__new__(viewer_3d.Viewer3DPanel)
    panel._ax = MagicMock()
    panel._canvas = MagicMock()
    with patch.object(viewer_3d, "HAS_MATPLOTLIB", True):
        yield panel


def drone_trail(ax):
    """Heights of the last altitude trail drawn on *ax*."""
    trails = [c for c in ax.plot.call_args_list if c.kwargs["color"] == "#aaaaaa"]
    return list(trails[-1].args[2])


@pytest.mark.parametrize(
    "selected", [["robotics_drone"], ["robotics", "robotics_drone"]], ids=["rebuild", "switch"]
)
def test_selecting_the_drone_view_starts_a_new_trail(viewer, selected):
    viewer.set_domain("robotics_drone")
    for _ in range(50):
        viewer.update_3d({"altitude_m": 10.0})
    for domain in selected:
        viewer.set_domain(domain)
    for _ in range(3):
        viewer.update_3d({"altitude_m": 0.0})
    assert drone_trail(viewer._ax) == [0.0, 0.0, 0.0]


def test_selecting_the_satellite_view_restarts_the_orbit(viewer):
    viewer.set_domain("aerospace_sat")
    viewer.update_3d({})
    first = viewer._ax.quiver.call_args.args[:2]
    viewer.update_3d({})
    assert viewer._ax.quiver.call_args.args[:2] != first
    viewer.set_domain("aerospace_sat")
    viewer.update_3d({})
    assert viewer._ax.quiver.call_args.args[:2] == first


def test_drone_view_grows_with_a_high_flight():
    renderer = DroneRenderer()
    ax = MagicMock()
    renderer.update(ax, {"altitude_m": 5.0})
    assert ax.set_zlim.call_args.args == (0, 20)
    renderer.update(ax, {"altitude_m": 41.0})
    renderer.update(ax, {"altitude_m": 30.0})
    assert ax.set_zlim.call_args.args[1] > 41


def test_drone_view_has_a_colour_for_every_flight_mode():
    assert set(DroneRenderer._FLIGHT_COLORS) == set(DroneSimulator.FLIGHT_MODES)


@pytest.mark.parametrize("frames", [50, 200, 1000])
def test_drone_trail_stays_in_view_and_ends_at_the_drone(frames):
    renderer = DroneRenderer()
    for _ in range(frames):
        ax = MagicMock()
        renderer.update(ax, {"altitude_m": 5.0})
    trail = next(c for c in ax.plot.call_args_list if c.kwargs["color"] == "#aaaaaa")
    xs = trail.args[0]
    assert xs[-1] == 0.0
    assert -2 <= xs[0] < 0
    assert len(set(xs)) == len(xs)
