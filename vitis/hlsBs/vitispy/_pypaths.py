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
Prepend the Vitis-HLS Python paths captured by hlsPythonContext to sys.path.

Expected env var:
    HLSBS_PYPATHS   colon-separated list of directories (PATH-style)
"""

import os
import sys

# ----------------------------------------------------------------------------
def add_vitis_paths(prune_missing: bool = False) :
    """Prepend $HLSBS_PYPATHS entries to sys.path, idempotently.

    Args:
        prune_missing: If True, also drop existing sys.path entries that
            no longer exist on disk. Off by default.

    Returns:
        The list of paths newly added (in order). Empty if the env var
        is unset or all entries were already present.
    """
    # ------------------------------------------------------------------------
    raw = os.environ.get("HLSBS_PYPATHS")
    if not raw:
        return []

    # --------------------------------------------------
    # Remove any paths that are not existing directories
    # --------------------------------------------------
    if prune_missing:
        sys.path[:] = [p for p in sys.path if os.path.isdir(p)]

    # --------------------------------
    # Create a set from sys.path
    # This removes any duplicate paths
    # --------------------------------
    existing = set(sys.path)

    # ----------------------------------------------
    # Create a list of paths to be added from 'raw',
    # removing any paths in 'existing'
    # --------------------------------------------
    added: list[str] = []
    for p in raw.split(os.pathsep):

        # ---------------------------------------------
        # If path already is in the exising set, ignore
        # ---------------------------------------------
        if not p or p in existing or not os.path.isdir(p):
            continue

        sys.path.insert(0, p)
        existing.add(p)
        added.append(p)
    return added
# ----------------------------------------------------------------------------
