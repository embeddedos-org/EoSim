# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""MCP 2026-07-28 schema: _meta is a member of params and of result, not of the message.

``RequestParams { _meta: RequestMetaObject }`` and ``Result { _meta?: ResultMetaObject }``.
"""

import pytest

from eosim.mcp.server import handle_message

META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientCapabilities": {},
}


@pytest.mark.parametrize(
    "method, params",
    [
        ("server/discover", {}),
        ("tools/list", {}),
        ("ping", {}),
        ("tools/call", {"name": "list_platforms", "arguments": {"limit": 1}}),
    ],
)
def test_request_and_result_carry_meta_where_the_schema_puts_it(method, params):
    msg = {"jsonrpc": "2.0", "id": 1, "method": method, "params": {**params, "_meta": META}}
    reply = handle_message(msg)
    assert "error" not in reply, reply
    assert set(reply) == {"jsonrpc", "id", "result"}
    info = reply["result"]["_meta"]["io.modelcontextprotocol/serverInfo"]
    assert info["name"] == "eosim-mcp"


@pytest.mark.parametrize("params", [{}, {"_meta": {}}, {"_meta": "x"}])
def test_incomplete_params_meta_is_still_rejected(params):
    msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": params}
    assert handle_message(msg)["error"]["code"] == -32602


def test_meta_beside_params_is_still_accepted():
    msg = {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "_meta": META}
    assert "result" in handle_message(msg)
