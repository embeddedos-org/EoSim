# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""MCP 2026-07-28 schema: fields a server MUST put in its results.

``Result.resultType`` is required in every result; ``CacheableResult`` (extended by
DiscoverResult and ListToolsResult) also requires ``ttlMs`` and ``cacheScope``.
"""

import pytest

from eosim.mcp.server import handle_message


def result_of(method, params=None):
    meta = {
        "io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    params = {**(params or {}), "_meta": meta}
    msg = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params, "_meta": meta}
    return handle_message(msg)["result"]


@pytest.mark.parametrize("name, is_error", [("list_platforms", False), ("no_such_tool", True)])
def test_tool_call_result_is_marked_complete(name, is_error):
    result = result_of("tools/call", {"name": name, "arguments": {}})
    assert result["resultType"] == "complete"
    assert result.get("isError", False) is is_error


def test_ping_result_is_marked_complete():
    assert result_of("ping")["resultType"] == "complete"


@pytest.mark.parametrize("method", ["server/discover", "tools/list"])
def test_cacheable_results_carry_their_cache_hints(method):
    result = result_of(method)
    assert result["resultType"] == "complete"
    assert isinstance(result["ttlMs"], int) and result["ttlMs"] >= 0
    assert result["cacheScope"] in ("public", "private")
