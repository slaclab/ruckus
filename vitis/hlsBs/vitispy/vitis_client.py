# ----------------------------------------------------------------------------
# This file is part of the 'SLAC Firmware Standard Library'. It is subject to
# the license terms in the LICENSE.txt file found in the top-level directory
# of this distribution and at:
#    https://confluence.slac.stanford.edu/display/ppareg/LICENSE.html.
# No part of the 'SLAC Firmware Standard Library', including this file, may be
# copied, modified, propagated, or distributed except according to the terms
# contained in the LICENSE.txt file.
# ----------------------------------------------------------------------------
"""
Wrapper around ``vitis.create_client()`` that reuses a long-lived Vitis gRPC
server started by ``hlsServer start`` when one is available.

Each hlsBs command (hlsCfg, hlsComp, hlsWs) otherwise spawns its own
vitis-server, paying ~9 s of JVM boot plus a ~40 s first-RPC lazy init
that walks the Xilinx data/parts tree. With a shared server those costs
are paid once per shell session instead of once per command.

Public API:
    connect_vitis()   -> vitis Accelerated client, same type as
                         vitis.create_client() returns.

Fallback: if no state file is found, or the recorded port is not
reachable, this falls through to ``vitis.create_client()`` so legacy
behaviour is preserved for users who never run ``hlsServer start``.
"""

import json
import os
import socket
from pathlib import Path

# Holds a strong reference to the primed Vitis Server so it is not GC'd
# before vitis.create_client() runs.  _server.Server._instances is a
# WeakValueDictionary, so without this anchor the primed entry would
# vanish the moment _prime_singleton() returns.
_primed_server = None

# ----------------------------------------------------------------------------
# Single source of truth for where hlsServer records its state.  Both the
# server-management commands in hlsServer.py and the client-side lookup in
# connect_vitis() below import these -- do not duplicate the path anywhere.
STATE_DIR = Path (os.environ.get ('HOME', str (Path.home ()))) / '.hlsBs'

def state_file_path (version):
    """Return the hlsServer state file for a given Xilinx version."""
    return STATE_DIR / f'server-{version}.json'
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def _read_state ():
    ver = os.environ.get ('HLSBS_XILINX_VERSION', '')
    if not ver:
        return None
    p = state_file_path (ver)
    if not p.is_file ():
        return None
    try:
        return json.loads (p.read_text ())
    except (OSError, json.JSONDecodeError):
        return None
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def _unlink_state ():
    ver = os.environ.get ('HLSBS_XILINX_VERSION', '')
    if not ver:
        return
    try:
        state_file_path (ver).unlink ()
    except FileNotFoundError:
        pass
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def _port_alive (port, timeout = 0.5):
    try:
        with socket.create_connection (('localhost', port), timeout = timeout):
            return True
    except OSError:
        return False
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def _prime_singleton (port):
    """Pre-build a Vitis ``Server`` with a live gRPC channel.

    Inserts the instance into the SDK's singleton registry so the next
    ``vitis.create_client()`` call sees an already-ready channel in
    ``Server.verify()`` and skips the ``startServer()`` path that would
    otherwise spawn a fresh vitis-server subprocess.

    Setting ``cp = None`` is critical: at interpreter exit the SDK's
    atexit-registered ``vitis.dispose()`` walks into ``Server.stop()``
    whose body is wrapped entirely in ``if self.cp:``. With ``cp = None``
    the shared server is left alive for the next hlsBs command.
    """
    import grpc
    from vitis import _server

    chan = grpc.insecure_channel (f'localhost:{port}')
    grpc.channel_ready_future (chan).result (timeout = 5)

    srv            = _server.Server.__new__ (_server.Server)
    srv.channel    = chan
    srv.host       = 'localhost'
    srv.serverPort = port
    srv.workspace  = None
    srv.cp         = None

    global _primed_server
    _primed_server = srv
    _server.Server._instances [_server.Server] = srv
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def connect_vitis ():
    """Return a Vitis Accelerated client.

    If an hlsServer is recorded and reachable, connect to it. Otherwise
    fall through to ``vitis.create_client()`` which spawns a fresh,
    short-lived vitis-server (legacy behaviour).
    """
    import vitis

    state = _read_state ()
    if state is not None:
        port = state.get ('port')
        if port and _port_alive (port):
            try:
                _prime_singleton (port)
            except Exception as e:
                # Any failure priming the singleton: fall through to a
                # fresh server rather than leaving the user stuck.
                print (f"hlsServer connect failed ({e}); "
                       f"starting an ephemeral Vitis server.")
            else:
                return vitis.create_client ()
        else:
            # Stale state file: remove so the next command doesn't
            # keep paying the probe cost.
            _unlink_state ()

    return vitis.create_client ()
# ----------------------------------------------------------------------------
