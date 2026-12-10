# ----------------------------------------------------------------------------
# This file is part of the 'SLAC Firmware Standard Library'. It is subject to
# the license terms in the LICENSE.txt file found in the top-level directory
# of this distribution and at:
#    https://confluence.slac.stanford.edu/display/ppareg/LICENSE.html.
# No part of the 'SLAC Firmware Standard Library', including this file, may be
# copied, modified, propagated, or distributed except according to the terms
# contained in the LICENSE.txt file.
# ----------------------------------------------------------------------------

# ------------------------------------------------------------------------------
'''
Starts the HLS Gui with the specified workspace or no workspace
'''
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
import sys
import os
import subprocess
import argparse

sys.path.insert (0, os.path.dirname (os.path.dirname (__file__)))
from vitispy._pypaths import add_vitis_paths
add_vitis_paths ()

from vitispy.manpage   import display_manpage
from vitispy.project   import Project
from vitispy.workspace import Workspace
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
def nonExistentWorkspace (workspace):
    # -----------------------------------------------------------
    # Add a specialized GUI message to the standard error message
    # -----------------------------------------------------------
    Workspace.nonexistent_msg (workspace,
          "or specify --no-workspace to start the HLS Gui/Ide without "
          "a workspace\n\n")
    return -1
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
def add_arguments (parser):

    parser.add_argument ('-h', '--help',
                         help    = 'Show custom help',
                         action  = 'store_true',
                         default =  False)

    parser.add_argument ('--no-workspace',
                         help    = 'Start the HLS Gui/IDE without a workspace',
                         dest    = 'no_workspace',
                         action  = 'store_true',
                         default =  False)

    parser.add_argument ('--verbose',
                         help    = 'Verbose output',
                         action  = 'store_true',
                         default =  False)

    Project  .add_arguments (parser)
    Workspace.add_arguments (parser)
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
def startGui ():

    # ------------------------------------------
    # Specify and get the command line parameters
    # -------------------------------------------
    parser = argparse.ArgumentParser (add_help=False,
                                      fromfile_prefix_chars='@')

    add_arguments (parser)

    args = parser.parse_args ()

    if args.help:
        display_manpage (__file__)
        return 0

    # ----------------------------------------------------------------------
    # Have explicitly asked for no workspace
    # --------------------------------------
    if args.no_workspace:

        if args.verbose:
            print ("Starting GUI with no workspace")
        cmd = ['vitis']

    else:

        project = Project (Project.Need.Workspace,
                           args.project,
                           args.package_root,
                           args.project_root,
                           args.products_root,
                           args.build_root,
                           args.workspace,
                           None,
                           None)
        workspace = Workspace.get (project.workspace)

        # Check existence
        if workspace:
            exists = Workspace.exists (workspace)
            if not exists:
                return nonExistentWorkspace (workspace)

            valid = Workspace.isvalid (project.workspace)
            if not valid :
                return Workspace.invalid_msg (workspace)

            if args.verbose:
                print (f"Starting GUI in {workspace}")
            cmd = ['vitis', '-w', workspace]
    # ----------------------------------------------------------------------

    # Execute the cmd command
    with subprocess.Popen (cmd,
                           stdout=subprocess.PIPE,
                           text=True,
                           bufsize=1) as process:
        for line in process.stdout:
            if args.verbose:
                print (line, end='')
            else:
                pass

        # Wait for the process to fully complete and get the return code
        status = process.wait ()

        return status

# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
main = startGui
# ------------------------------------------------------------------------------

# ------------------------------------------------------------------------------
if __name__ == "__main__":
    status = main ()
    sys.exit (status)
# ------------------------------------------------------------------------------
