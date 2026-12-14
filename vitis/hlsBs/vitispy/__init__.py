# ----------------------------------------------------------------------------
# This file is part of the 'SLAC Firmware Standard Library'. It is subject to
# the license terms in the LICENSE.txt file found in the top-level directory
# of this distribution and at:
#    https://confluence.slac.stanford.edu/display/ppareg/LICENSE.html.
# No part of the 'SLAC Firmware Standard Library', including this file, may be
# copied, modified, propagated, or distributed except according to the terms
# contained in the LICENSE.txt file.
# ----------------------------------------------------------------------------

import os

from typing import NamedTuple

class _Info(NamedTuple):
    version:   str
    author:    str
    vendor:    str
    license:   str

info = _Info(
    version   = "1.0.0",
    author    = "JJRussell",
    vendor    = "SLAC",
    license   = os.path.realpath (os.path.join (
                        os.path.dirname (
                            os.path.dirname (os.path.dirname (__file__))),
                                  'LICENSE.txt'))

)

__version__ = info.version
__author__ = info.author
__vendor__ = info.vendor
__license__ = info.license
