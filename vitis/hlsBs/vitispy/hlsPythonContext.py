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
Extract the Vitis HLS python run-time environment/context so the hls*
scripts can run uniformly across all VITIS versions >= 2023.2.

Usage:
    eval `python3 .../hlsPythonContext.py get`

Mode 'get' (called from the user's shell):
    Re-launches this script via `vitis -s` so the next invocation runs
    inside the Vitis-embedded Python interpreter, then prints the
    extracted env to stdout as bash `export` statements.

Mode 'extract' (called by `vitis -s` from the 'get' step):
    Reads sys.executable and sys.path from inside Vitis Python and
    emits:
        hlsPython       interpreter path (used for all hls* commands)
        HLSBS_PYPATHS   colon-separated list of Vitis-side sys.path entries,
                        with the vitispy/ dir rewritten to its parent so
                        `import vitispy.*` works when the user's Python
                        picks up those paths
        HLSBS_LD_LIBRARY_PATH  original LD_LIBRARY_PATH, if any
"""

import os
import subprocess
import sys
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def _extract() -> None:
    """Run inside Vitis's Python; print bash `export` lines on stdout."""

    vitis_root_vitispy = os.path.realpath(os.path.dirname(__file__))
    vitis_root         = os.path.dirname(vitis_root_vitispy)

    #print (f"file       = {__file__}")
    #print (f"vitis_root = {vitis_root}")
    #print (f"sys.path   = {sys.path}")

    pypaths = sys.path
    for p in pypaths:
        if p == vitis_root_vitispy :
            pypaths.insert (0, vitis_root)
            break

    ld = os.environ.get("LD_LIBRARY_PATH", "")

    exports = [
        f"export hlsPython={sys.executable}",
        f"export HLSBS_LD_LIBRARY_PATH='{ld}'",
        f"export HLSBS_PYPATHS='{os.pathsep.join(pypaths)}'",
    ]
    print("; ".join(exports))

    return
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def _get() -> None:
    """Called from the user's shell; drives `vitis -s` and filters stdout."""
    result = subprocess.run(
        ["vitis", "-s", __file__, "extract"],
        capture_output=True,
        text=True,
    )
    out = result.stdout.find("export")
    if out >= 0:
        print(result.stdout[out:])
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def main() :
    argv = sys.argv # if argv is None else argv
    if len(argv) < 2:
        print("usage: hlsPythonContext.py {get|extract}", file=sys.stderr)
        return 2

    mode = argv[1]
    if mode == "get":
        _get()
    elif mode == "extract":
        _extract()
    else:
        print(f"hlsPythonContext.py: unknown mode {mode!r}", file=sys.stderr)
        return 2
    return 0
# ----------------------------------------------------------------------------

# ----------------------------------------------------------------------------
if __name__ == "__main__":
    status = main ()
    sys.exit(status)
# ----------------------------------------------------------------------------
