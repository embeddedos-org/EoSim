# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""QMP (QEMU Machine Protocol) client — JSON-over-socket control of QEMU VMs.

Protocol: https://www.qemu.org/docs/master/interop/qmp-spec.html
Supports TCP and Unix socket connections.
"""

import json
import logging
import select
import socket
import threading
import time
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)

logger = logging.getLogger(__name__)


class QMPError(Exception):
    """QMP protocol or communication error."""


class QMPClient:
    """Client for QEMU Machine Protocol (QMP).

    Provides VM control (pause/resume/reset), device queries,
    and memory inspection via HMP passthrough.
    """

    def __init__(self):
        self._sock: Optional[socket.socket] = None
        self._connected = False
        self._event_thread: Optional[threading.Thread] = None
        self._event_handlers: dict[str, list[Callable]] = {}
        self._lock = threading.Lock()
        self._recv_buffer = b""

    def connect_tcp(self, host: str = "localhost", port: int = 4444, timeout: float = 5.0):
        """Connect to QMP via TCP.

        WARNING: QMP does not support authentication. Ensure the QMP port is
        bound to localhost or protected by firewall rules. Never expose QMP
        on a public network interface.
        """
        if host not in ("localhost", "127.0.0.1", "::1"):
            logger.warning(
                "QMP connection to non-localhost host %s:%d — QMP has NO "
                "authentication. Ensure the network is trusted and firewalled.",
                host,
                port,
            )
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.settimeout(timeout)
        self._sock.connect((host, port))
        self._negotiate()

    def connect_unix(self, path: str, timeout: float = 5.0):
        """Connect to QMP via Unix domain socket."""
        self._sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self._sock.settimeout(timeout)
        self._sock.connect(path)
        self._negotiate()

    def _negotiate(self):
        """Read QMP greeting and send qmp_capabilities."""
        greeting = self._recv_json()
        if "QMP" not in greeting:
            raise QMPError(f"Invalid QMP greeting: {greeting}")
        resp = self.execute("qmp_capabilities")
        if "error" in resp:
            raise QMPError(f"Capability negotiation failed: {resp}")
        self._connected = True

    def execute(self, command: str, arguments: dict[str, Any] = None) -> dict:
        """Execute a QMP command and return the response."""
        msg = {"execute": command}
        if arguments:
            msg["arguments"] = arguments
        with self._lock:
            self._send_json(msg)
            return self._recv_response()

    def _send_json(self, obj):
        data = json.dumps(obj).encode("utf-8") + b"\r\n"
        self._sock.sendall(data)

    def _recv_json(self) -> dict:
        while True:
            if b"\n" in self._recv_buffer:
                line, self._recv_buffer = self._recv_buffer.split(b"\n", 1)
                line = line.strip()
                if line:
                    return json.loads(line)
            chunk = self._sock.recv(4096)
            if not chunk:
                raise QMPError("Connection closed")
            self._recv_buffer += chunk

    def _recv_response(self) -> dict:
        while True:
            msg = self._recv_json()
            if "event" in msg:
                self._dispatch_event(msg)
                continue
            return msg

    # --- VM control commands ---

    def stop(self) -> dict:
        """Pause the VM."""
        return self.execute("stop")

    def cont(self) -> dict:
        """Resume the VM."""
        return self.execute("cont")

    def system_reset(self) -> dict:
        """Reset the VM."""
        return self.execute("system_reset")

    def system_powerdown(self) -> dict:
        """Graceful powerdown."""
        return self.execute("system_powerdown")

    def quit(self) -> dict:
        """Terminate QEMU."""
        return self.execute("quit")

    # --- Query commands ---

    def query_status(self) -> dict:
        """Get VM run state."""
        resp = self.execute("query-status")
        return resp.get("return", {})

    def query_cpus(self) -> list:
        """Get CPU info."""
        resp = self.execute("query-cpus-fast")
        return resp.get("return", [])

    def query_block(self) -> list:
        """Get block device info."""
        resp = self.execute("query-block")
        return resp.get("return", [])

    def query_chardev(self) -> list:
        """Get character device info."""
        resp = self.execute("query-chardev")
        return resp.get("return", [])

    # --- HMP passthrough for memory/register access ---

    def hmp_command(self, command: str) -> str:
        """Execute an HMP (Human Monitor Protocol) command."""
        resp = self.execute("human-monitor-command", {"command-line": command})
        return resp.get("return", "")

    def read_memory(self, addr: int, size: int = 64, fmt: str = "x") -> str:
        """Read physical memory using HMP xp command."""
        count = size // 4
        return self.hmp_command(f"xp /{count}{fmt} 0x{addr:x}")

    def read_registers(self) -> str:
        """Read CPU registers using HMP info registers."""
        return self.hmp_command("info registers")

    # --- Event handling ---

    def on_event(self, event_name: str, handler: Callable):
        """Register an event handler."""
        self._event_handlers.setdefault(event_name, []).append(handler)

    def _dispatch_event(self, event: dict):
        name = event.get("event", "")
        handlers = self._event_handlers.get(name, [])
        for h in handlers:
            try:
                h(event)
            except Exception:
                logger.exception("Event handler %s failed for event %s", h, name)

    def start_event_listener(self):
        """Start background thread for async QEMU events."""
        if self._event_thread and self._event_thread.is_alive():
            return
        self._event_thread = threading.Thread(
            target=self._event_loop, daemon=True, name="qmp-events"
        )
        self._event_thread.start()

    def _has_input(self, timeout: float) -> bool:
        """Whether a message is buffered or arrives within ``timeout`` seconds."""
        if b"\n" in self._recv_buffer:
            return True
        return bool(select.select([self._sock], [], [], timeout)[0])

    def _event_loop(self):
        while self._connected:
            try:
                if not self._has_input(0.1):
                    continue
                # execute() holds the lock from its command to its reply, so a
                # reply is never read here. Look again once the lock is ours:
                # execute() may have consumed what made the socket readable.
                with self._lock:
                    msg = self._recv_json() if self._has_input(0) else {}
                # Outside the lock, so that a handler can call execute().
                if "event" in msg:
                    self._dispatch_event(msg)
            except (socket.timeout, OSError):
                time.sleep(0.1)
            except Exception:
                break

    # --- Lifecycle ---

    @property
    def connected(self) -> bool:
        return self._connected

    def disconnect(self):
        """Close QMP connection."""
        self._connected = False
        if self._sock:
            try:
                self._sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                self._sock.close()
            except Exception:
                logger.debug("Error closing QMP socket", exc_info=True)
            self._sock = None
