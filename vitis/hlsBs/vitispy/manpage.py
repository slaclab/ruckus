# ----------------------------------------------------------------------------
# This file is part of the 'SLAC Firmware Standard Library'. It is subject to
# the license terms in the LICENSE.txt file found in the top-level directory
# of this distribution and at:
#    https://confluence.slac.stanford.edu/display/ppareg/LICENSE.html.
# No part of the 'SLAC Firmware Standard Library', including this file, may be
# copied, modified, propagated, or distributed except according to the terms
# contained in the LICENSE.txt file.
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
import os
import sys
import subprocess

from   vitispy.sgrseq import SgrSeq
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def display_manpage(cmd_path):

    cmd_dirnam       = os.path.splitext (cmd_path)[0]
    cmd_dir, cmd_nam = os.path.split    (cmd_dirnam)
    man_nam          = cmd_nam + '.1'
    cmd_dir          = os.path.join (os.path.dirname (cmd_dir), 'man1')
    man_path         = os.path.join (cmd_dir, man_nam)

    # Make sure the file exists
    if not os.path.isfile (man_path) :
        text = "Most likely cause is it has not yet been written"
        report (cmd_nam, text)
        sys.exit (-1)

    try:
        # Run the man command as a subprocess
        result = subprocess.run (['man', man_path])
        if result.returncode:
            text = f"{result.returncode} error code returned from the 'man' command\n"
            report (cmd_nam, text)
            sys.exit (-1)

    except subprocess.SubprocessError:
        text = "subprocess returned an exception\n"
        report (cmd_nam, text)
        sys.exit (-1)

    return

# ----------------------------------------------------------------------------

# ----------------------------------------------------------------------------
def report (cmd_nam, msg_text):

    ERROR = SgrSeq.red    + "ERROR" + SgrSeq.nrm
    nam   = SgrSeq.italic + cmd_nam + SgrSeq.nrm

    print ("\n"
           f"{ERROR}: {nam}'s man page could not be displayed\n"
            "       " + msg_text + '\n',
          file = sys.stderr)

    return
# ----------------------------------------------------------------------------
