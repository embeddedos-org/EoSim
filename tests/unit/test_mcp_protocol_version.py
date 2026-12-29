# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""MCP 2026-07-28: a request for an unsupported protocol version MUST be refused."""

import pytest

from eosim.mcp.server import handle_message


def request(version, method="tools/list"):
    meta = {
        "io.modelcontextprotocol/protocolVersion": version,
        "io.modelcontextprotocol/clientCapabilities": {},
    }
    params = {"_meta": meta}
    return handle_message(
        {"jsonrpc": "2.0", "id": 5, "method": method, "params": params, "_meta": meta}
    )


@pytest.mark.parametrize("version", ["2025-06-18", "1999-01-01", "", 20260728, None])
@pytest.mark.parametrize("method", ["tools/list", "server/discover", "tools/call"])
def test_other_versions_are_refused_with_the_supported_list(version, method):
    reply = request(version, method)
    assert "result" not in reply
    assert reply["id"] == 5
    assert reply["error"]["code"] == -32022
    assert reply["error"]["data"] == {"supported": ["2026-07-28"], "requested": version}


def test_declared_version_is_served():
    assert request("2026-07-28")["result"]["tools"]
