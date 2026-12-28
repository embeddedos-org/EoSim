# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""WebSocket support for live simulation data streaming."""

import asyncio


class SimulationWebSocket:
    """WebSocket handler for real-time simulation state updates."""

    def __init__(self, server):
        self.server = server
        self.clients = set()

    def register(self, app):
        try:
            from fastapi import WebSocket

            @app.websocket("/ws/simulations/{name}")
            async def websocket_endpoint(websocket: WebSocket, name: str):
                await websocket.accept()
                sim = self.server.get_simulation(name)
                if sim is None:
                    # The REST routes answer 404 here; staying open would leave
                    # the client waiting for a state that never comes.
                    await websocket.close(code=1008, reason="Simulation not found")
                    return
                self.clients.add(websocket)
                try:
                    while True:
                        data = await websocket.receive_text()
                        if data == "tick":
                            sim.tick()
                        await websocket.send_json(sim.get_state())
                        await asyncio.sleep(0.01)
                except Exception:
                    self.clients.discard(websocket)
        except ImportError:
            pass
