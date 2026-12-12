# SPDX-License-Identifier: MIT
"""EoSim MCP server — Model Context Protocol tool surface for simulations.

Exposes EoSim's platform registry and simulation launch as MCP tools over
JSON-RPC 2.0 on stdio, per the MCP spec (rev 2026-07-28). This lets coding
agents drive simulations directly: list platforms, launch, build and flash
(dry-run by default), check status, read console output, queue GPIO changes and
summarize recorded packet captures.

Shipped tools (8, as returned by ``tools/list``): ``list_platforms``,
``sim_launch``, ``sim_build``, ``sim_flash``, ``sim_status``, ``console_tail``,
``gpio_poke``, ``net_capture``.
Not implemented: ``i2c_poke``, ``spi_poke``.
"""

from eosim.mcp.server import McpServer, main
from eosim.mcp.tools import TOOLS, call_tool, list_tools

__all__ = ["McpServer", "main", "TOOLS", "call_tool", "list_tools"]
