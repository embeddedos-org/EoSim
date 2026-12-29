# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #322: a request whose method is not a string is -32600."""

import pytest

from eosim.mcp.server import handle_message

META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientCapabilities": {},
}


@pytest.mark.parametrize("extra", [{}, {"method": None}, {"method": 42}, {"method": ["ping"]}])
def test_missing_or_non_string_method_is_an_invalid_request(extra):
    reply = handle_message({"jsonrpc": "2.0", "id": 7, "_meta": META, **extra})
    assert reply["error"]["code"] == -32600
    assert reply["id"] == 7


def test_unknown_method_name_is_still_method_not_found():
    reply = handle_message({"jsonrpc": "2.0", "id": 8, "method": "no/such", "_meta": META})
    assert reply["error"]["code"] == -32601


def test_notification_still_gets_no_reply():
    assert handle_message({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
