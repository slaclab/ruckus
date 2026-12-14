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
# Cheap cover to export the XILINX VERSION to a script
# ----------------------------------------------------------------------------

import sys
import  os

sys.path.insert (0, os.path.dirname (os.path.dirname (__file__)))
from vitispy import version
# ----------------------------------------------------------------------------

# ----------------------------------------------------------------------------
print("export HLS_XILINX_VERSION=" + version.Version.version)
# ----------------------------------------------------------------------------
