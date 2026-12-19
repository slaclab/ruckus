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
    vitis -s <path_to>/hlsPythonCtx fd fd>&1 1>/dev/null


    Reads sys.executable and sys.path from inside Vitis Python and
    on the specified fd emits a command string that exports the following
    environment variables::
        hlsPython       interpreter path (used for all hls* commands)
        HLSBS_PYPATHS   colon-separated list of Vitis-side sys.path entries,
                        with the vitispy/ dir rewritten to its parent so
                        `import vitispy.*` works when the user's Python
                        picks up those paths
        HLSBS_LD_LIBRARY_PATH  original LD_LIBRARY_PATH, if any

Example:
   $cmd=$(vitis -s <path_to>/hlsPythonCtx 3 3>&1 1>dev/null)
   ${cmd}
"""
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
import os
import sys
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def _extract(fd : int) -> None:
    """DESCRIPTION:
       Gets the runtime context of code executing in the Vitis context
       and form the export commands so that the calling code can
       reproduce the Vitis runtime context.
    """

    vitispy_path = os.path.realpath (os.path.dirname(__file__))
    vitispy_root = os.path.dirname  (vitispy_path)

    # Copy python path being used, remoting the path to this file
    pypaths = sys.path
    sys.path.remove (vitispy_path)

    # Insert the root path
    pypaths.insert (0, vitispy_root)

    # Get LD_LIBRARY_PATH value
    ld = os.environ.get("LD_LIBRARY_PATH", "")

    # Form the export commands
    exports = [ f"export hlsPython={sys.executable}",
              f"export HLSBS_LD_LIBRARY_PATH='{ld}'",
              f"export HLSBS_PYPATHS='{os.pathsep.join(pypaths)}'"]


    # Write the exports on to the specified file descriptor
    stream = os.fdopen (fd, 'w')
    print("; ".join(exports), file = stream)
    stream.flush ()
    stream.close ()
    return
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def main() :

    if len (sys.argv) < 2:
        print ("usage: hlsPythonCtx  fd")
        return -1

    try:
        fd = int(sys.argv[1])

    except ValueError:
        print ("ERROR  : hlsPythonCtx takes 1 integer argument\n"
              f"         {sys.argv[1]} is not an integer\n"
               "Example:\n"
               "  $ vitis -s <path_to>/hlsPythonCtx.py 3 3>&1 1>/dev/null\n"
               " where :\n"
               "   3 is the file descriptor to write the command string to\n",
                file=sys.stderr)
        return -1

    _extract(fd)

    return 0
# ----------------------------------------------------------------------------

# ----------------------------------------------------------------------------
if __name__ == "__main__":
    status = main ()
    sys.exit(status)
# ----------------------------------------------------------------------------
