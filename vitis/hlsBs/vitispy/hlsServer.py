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
Manage a persistent Vitis gRPC server shared across hlsBs commands.

Without this, each hlsCfg/hlsComp/hlsWs invocation spawns its own
vitis-server, paying ~9 s of JVM boot plus a ~40 s one-shot lazy init
on the first create_hls_component RPC (walks the Xilinx data/parts
tree). With a persistent server, those costs amortise over the whole
shell session.

Actions (mutually exclusive, exactly one required):
    --start   Launch a detached vitis-server, record port/pid in
              ~/.hlsbs/server-<xilinx-version>.json.
    --stop    SIGTERM the recorded server and remove the state file.
    --status  Report pid/port/version/uptime and whether the port is
              reachable.

Modifier:
    --no-warmup  With --start, skip the throwaway create_hls_component
                 that pre-triggers the server's device-family init.

Companion: vitis_client.connect_vitis() reads the state file and
primes the Vitis SDK's Server singleton so that the next
``vitis.create_client()`` call attaches to this server instead of
starting a new one.
"""

# ----------------------------------------------------------------------------
import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert (0, os.path.dirname (os.path.dirname (__file__)))
from vitispy._pypaths     import add_vitis_paths
add_vitis_paths ()

# Pull the state-file path and its directory from vitis_client so the
# path is defined in exactly one place.  Both this module and
# connect_vitis() must agree on the location or they'd silently talk
# past each other.
from vitispy.vitis_client import STATE_DIR, state_file_path
from vitispy.manpage      import display_manpage
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def _require_env (name):
    v = os.environ.get (name)
    if not v:
        print (f"hlsServer: {name} is not set "
               f"(did you source setup_env.sh?)",
               file = sys.stderr)
        sys.exit (2)
    return v
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def _state_path (version = None):
    v = version or _require_env ('HLSBS_XILINX_VERSION')
    return state_file_path (v)
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def _log_path (version = None):
    v = version or _require_env ('HLSBS_XILINX_VERSION')
    return state_file_path (v).with_suffix ('.log')
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def _read_state ():
    p = _state_path ()
    if not p.is_file ():
        return None
    try:
        return json.loads (p.read_text ())
    except (OSError, json.JSONDecodeError):
        return None
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def _write_state (d):
    STATE_DIR.mkdir (parents = True, exist_ok = True)
    p   = _state_path ()
    tmp = p.with_suffix ('.tmp')
    tmp.write_text (json.dumps (d, indent = 2))
    os.replace (tmp, p)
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
def _free_port ():
    s = socket.socket ()
    try:
        s.bind (('localhost', 0))
        return s.getsockname () [1]
    finally:
        s.close ()
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def _killpg_tolerant (pid, sig):
    """Signal the process group whose id equals ``pid``.

    The server is started with ``start_new_session=True`` so its pgid
    equals the stored pid.  Using ``os.killpg(pid, ...)`` directly (not
    ``getpgid(pid)``) reaches orphan descendants even after the
    pid-leader itself has exited.
    """
    try:
        os.killpg (pid, sig)
        return True
    except (ProcessLookupError, PermissionError):
        return False
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
# Part used for the warmup component.  Any valid Xilinx part works -- the
# device-family init in vitis-server's ComponentHandler is the same path
# regardless of which part the component targets.  Picking a part that is
# already exercised by the hlsBs example projects keeps the warmup's
# resident data set in the OS page cache alongside the data the user's
# real commands will touch.
WARMUP_PART = 'xcku115-flvb2104-2-i'


# ----------------------------------------------------------------------------
def _warmup ():
    """Block until the server's background device-init completes.

    vitis-server kicks off ``DeviceManager.startBackgroundInit`` the
    moment it boots.  Any ``create_hls_component`` RPC is routed through
    ``ComponentHandler.ensureDeviceFamiliesInitialized`` which parks on
    that future, so issuing a dummy create here forces the ~40s wait to
    happen inside ``hlsServer start`` rather than inside the user's
    first hlsCfg/hlsComp.

    The throwaway component is created in ``~/.hlsbs/warmup-<ver>/ws``
    and deleted immediately after.  Failures are non-fatal: the server
    is still usable, the user just pays the warmup cost on their first
    real command.
    """
    from vitispy.vitis_client import connect_vitis

    client = connect_vitis ()

    ver = os.environ.get ('HLSBS_XILINX_VERSION', '')
    ws  = STATE_DIR / f'warmup-{ver}' / 'ws'
    ws.mkdir (parents = True, exist_ok = True)
    client.set_workspace (str (ws))

    name = '_hlsbs_warmup'
    try:
        client.create_hls_component (
            name     = name,
            part     = WARMUP_PART,
            template = 'empty_hls_component',
        )
    except Exception as e:
        return False, str (e)

    try:
        client.delete_component (name)
    except Exception:
        pass

    return True, None
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def start (do_warmup = True):
    """Launch a detached vitis-server and record it."""

    st = _read_state ()
    if st and _port_alive (st ['port']):
        print (f"hlsServer already running: "
               f"pid={st['pid']} port={st['port']} "
               f"version={st['xilinx_version']}")
        return 0
    if st:
        # Stale state file from a server that no longer answers.
        _state_path ().unlink (missing_ok = True)

    xv   = _require_env ('XILINX_VITIS')
    bin_ = Path (xv) / 'bin' / 'vitis-server'
    if not bin_.is_file ():
        print (f"hlsServer: vitis-server binary not found at {bin_}",
               file = sys.stderr)
        return 2

    port = _free_port ()
    STATE_DIR.mkdir (parents = True, exist_ok = True)
    log  = _log_path ()

    # Detach: stdin from /dev/null, stdout+stderr to the log file,
    # start_new_session so the child survives after this script exits,
    # close_fds so no inherited descriptors hold the child to this
    # process.  `-t 0` disables vitis-server's own 60s inactivity
    # watchdog so the server survives between hlsBs commands.
    with open (log, 'ab') as f:
        cp = subprocess.Popen (
            [str (bin_), '-p', str (port), '-t', '0'],
            stdin           = subprocess.DEVNULL,
            stdout          = f.fileno (),
            stderr          = subprocess.STDOUT,
            start_new_session = True,
            close_fds         = True,
        )

    # Poll for port liveness. vitis-server takes ~9 s to come up; wait
    # up to 60 s to tolerate slower NFS states.
    deadline = time.monotonic () + 60.0
    ready    = False
    while time.monotonic () < deadline:
        if _port_alive (port, timeout = 0.3):
            ready = True
            break
        if cp.poll () is not None:
            print (f"hlsServer: vitis-server exited early with "
                   f"code {cp.returncode}; see {log}",
                   file = sys.stderr)
            return 1
        time.sleep (0.2)

    if not ready:
        print (f"hlsServer: vitis-server did not accept connections "
               f"within 60s; see {log}",
               file = sys.stderr)
        _killpg_tolerant (cp.pid, signal.SIGTERM)
        return 1

    state = {
        'port':           port,
        'pid':            cp.pid,
        'xilinx_version': os.environ.get ('HLSBS_XILINX_VERSION', ''),
        'started_at':     int (time.time ()),
        'log':            str (log),
    }
    _write_state (state)

    print (f"hlsServer started: "
           f"pid={cp.pid} port={port} "
           f"version={state['xilinx_version']} "
           f"log={log}")

    if do_warmup:
        print ("hlsServer warming up: triggering the server's "
               "one-time device-family init so it is paid now "
               "rather than on your first hlsCfg/hlsComp.")
        print ("                     (~1-2 min on a cold node; "
               "use --no-warmup to skip)")
        sys.stdout.flush ()
        t0 = time.time ()
        ok, err = _warmup ()
        dt      = time.time () - t0
        if ok:
            print (f"hlsServer warmup complete ({dt:.1f}s).")
        else:
            print (f"hlsServer warmup failed after {dt:.1f}s: {err}",
                   file = sys.stderr)
            print ("Server is still up; the first hlsBs command will "
                   "pay the warmup cost.",
                   file = sys.stderr)

    return 0
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def stop ():
    """Stop the recorded Vitis server, if any."""

    st = _read_state ()
    if not st:
        print ("hlsServer: nothing to stop (no state file)")
        return 0

    pid = st ['pid']

    # SIGTERM the process group, give it ~2 s, then SIGKILL if needed.
    if _killpg_tolerant (pid, signal.SIGTERM):
        for _ in range (20):
            if not _killpg_tolerant (pid, 0):
                break
            time.sleep (0.1)
        else:
            _killpg_tolerant (pid, signal.SIGKILL)

    _state_path ().unlink (missing_ok = True)
    print (f"hlsServer stopped: pid={pid} port={st['port']}")
    return 0
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def status ():
    """Report whether a Vitis server is recorded and reachable."""

    st = _read_state ()
    if not st:
        print ("hlsServer: no server running")
        return 1

    alive  = _port_alive (st ['port'])
    uptime = max (0, int (time.time ()) - st.get ('started_at', 0))
    hrs, rem  = divmod (uptime, 3600)
    mins, sec = divmod (rem,    60)

    print ("hlsServer status:")
    print (f"  pid            : {st['pid']}")
    print (f"  port           : {st['port']}  "
           f"({'reachable' if alive else 'STALE'})")
    print (f"  xilinx_version : {st['xilinx_version']}")
    print (f"  uptime         : {hrs}h{mins:02d}m{sec:02d}s")
    print (f"  log            : {st.get('log', '<unknown>')}")
    return 0 if alive else 2
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def add_arguments (parser):

    parser.add_argument ('-h', '--help',
                         help    = 'Show custom help',
                         action  = 'store_true',
                         default = False)

    parser.add_argument ('--start',
                         help    = 'Start a Vitis server in the background.',
                         action  = 'store_true',
                         default = False)

    parser.add_argument ('--stop',
                         help    = 'Stop the running Vitis server.',
                         action  = 'store_true',
                         default = False)

    parser.add_argument ('--status',
                         help    = 'Show status of the running Vitis server.',
                         action  = 'store_true',
                         default = False)

    parser.add_argument ('--no-warmup',
                         help    = ('Skip the dummy create_hls_component '
                                    'that primes the server.  Only '
                                    'meaningful with --start.'),
                         dest    = 'no_warmup',
                         action  = 'store_true',
                         default = False)

    return
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def main ():

    parser = argparse.ArgumentParser (
        prog        = 'hlsServer',
        description = ('Manage a persistent Vitis gRPC server shared '
                       'across hlsBs commands.'),
        add_help    = False)

    add_arguments (parser)
    args = parser.parse_args ()

    if args.help:
        display_manpage (__file__)
        sys.exit (0)

    # -------------------------------------------------------------
    # Exactly one of --start / --stop / --status is required.
    # -------------------------------------------------------------
    actions = [name for name, flag in (('--start',  args.start),
                                       ('--stop',   args.stop),
                                       ('--status', args.status)) if flag]

    if   not actions:
        parser.error ('specify one of --start, --stop, --status')
    elif len (actions) > 1:
        parser.error (f'mutually exclusive: {", ".join (actions)}')

    if args.no_warmup and not args.start:
        print ('hlsServer: --no-warmup only applies to --start; ignoring',
               file = sys.stderr)

    if args.start : return start (do_warmup = not args.no_warmup)
    if args.stop  : return stop  ()
    if args.status: return status ()
    return 2
# ----------------------------------------------------------------------------


if __name__ == '__main__':
    sys.exit (main ())
