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
  Renames the generically named .dcp files to something unique

'''
# ------------------------------------------------------------------------------


import os
import sys
import subprocess

from   pathlib   import Path
from   string    import Template
from   types     import SimpleNamespace

from   vitispy.directory import Directory
from   vitispy.version   import Version


# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
class Dcp:
    """
    Renames the generically named .dcp files to something unique
    """

    # --------------------------------------------------------------------------
    @staticmethod
    def get_file (dcp_file, def_dir, def_nam, def_ext):

        if dcp_file:
            dcp_dir, namext  = os.path.split    (dcp_file)
            dcp_nam, dcp_ext = os.path.splitext (namext)

            if not dcp_dir:
                dcp_dir = def_dir

            if not dcp_nam:
                dcp_nam = def_nam

            if not dcp_ext:
                dcp_ext = def_ext

        else:
            dcp_dir = def_dir
            dcp_nam = def_nam
            dcp_ext = def_ext

        dcp_file = os.path.expandvars (os.path.join(dcp_dir, dcp_nam) + dcp_ext)

        # -------------------------------------------------------------
        # If have a relative path, tack on the def_dir to make absolute
        # -------------------------------------------------------------
        if not os.path.isabs (dcp_file):
            dcp_file = os.path.expandvars (os.path.join(def_dir, dcp_file))

        return dcp_file
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def __init__ (self,
                  dcp_dir,
                  dcp_rename,
                  dcp_file,
                  cmp_dir,
                  cmp_name,
                  dgn_dir,
                  jou_file,
                  log_file):
        """
        The DCP creator's constructor

        Args:
             dcp_dir:          The output directory
             dcp_rename:       The new name
             dcp_file          The output dcp file's name
             cmp_dir:          The component directory
             cmp_name:         The component name
             dgn_dir           Directory for the journal and log files
             jou_file:         Journal file name
             log_file:         Log file name

        """
        dcp_ns = SimpleNamespace (file = cmp_name)

        fmt_map = { 'vitis' : SimpleNamespace (version = Version.version),
                    'cmp'   : SimpleNamespace (name    =        cmp_name),
                    'dcp'   : dcp_ns }

        # -----------------------------------------------------
        # Expand any environment variables in the file name and
        # the new dcp name
        # -----------------------------------------------------
        dcp_dir      = os.path.expandvars (dcp_dir)
        dcp_dir      = dcp_dir.format_map (fmt_map)
        self.dcp_dir = Template (dcp_dir).substitute (os.environ)
        self.dcp_dir = dcp_dir

        # ----------------------------------------------------------------
        # The dgn_dir is used to isolate the .jou and .log files
        # away from the .dcp file, basically to get the cruft out of sight
        #
        # The dgn_dir may either be
        #    1) absolute and used as-is
        #    2) relative and used as a subdirectory of the dcp_dir
        #
        # There is no default
        # -----------------------------------------------------------------
        if not dgn_dir:
            print ("ERROR: No dcp diagnostic directory (dgn_dir) specified.",
                   file = sys.stderr)
            sys.exit (-1)

        dgn_dir = os.path.expandvars (dgn_dir)
        dgn_dir = dgn_dir.format_map (fmt_map)

        # --------------------------------------------------------
        # If dgn_dir is not absolute, make it a sub-dir of dcp_dir
        # --------------------------------------------------------
        if not os.path.isabs (dgn_dir):
            dgn_dir = os.path.join (self.dcp_dir, dgn_dir)

        dgn_dir = os.path.realpath (dgn_dir)
        if not os.path.isdir (dgn_dir):
            Path(dgn_dir).mkdir (parents = True, exist_ok = True)

        # --------------------------------------------------------------
        # Convention to make dcp and ip cores compatible is to add '_0'
        # --------------------------------------------------------------
        dcp_rename      = dcp_rename.format_map (fmt_map)
        self.dcp_rename = dcp_rename + '_0'
        dcp_ns.rename   = self.dcp_rename

        # ---------------------------------------------------
        # Use the dcp_rename as the file name if not provided
        # ----------------------------------------------------
        if not dcp_file:
            dcp_file = dcp_rename
        else:
            dcp_file = dcp_file.format_map (fmt_map)

        self.dcp_file = self.get_file (dcp_file,
                                       self.dcp_dir,
                                       None,
                                       '.dcp')

        # --------------------------------------------------------------------
        # Get the dcp file's name as the journal and log file's name if needed
        # --------------------------------------------------------------------
        dcp_name = os.path.splitext (os.path.split (self.dcp_file)[1])[0]
        dcp_ns.name = dcp_name

        if not jou_file:
            jou_file = dcp_name
        else:
            jou_file = jou_file.format_map (fmt_map)
        self.jou_file = self.get_file(jou_file, dgn_dir, None, '.jou')

        if not log_file:
            log_file = dcp_name
        else:
            log_file = log_file.format_map (fmt_map)
        self.log_file = self.get_file (log_file, dgn_dir, None, '.log')

        # ---------------------------------------------------------------
        # Construct the directory tree of where to look for the .dcp file
        # ---------------------------------------------------------------
        self.hls_dir  = os.path.join (cmp_dir, 'hls', 'impl')
        self.tcl_file = os.path.join (Directory.tcl, 'dcp_rename_ref.tcl')

        # ------------------------------------------------------
        # Check if both the hls directory and hls dcp file exist
        # ------------------------------------------------------
        self.hls_name   = 'bd_0_hls_inst_0.dcp'
        self.hls_file   = None
        self.hls_exists = os.path.isdir (self.hls_dir)
        if self.hls_exists:
            for path in Path (self.hls_dir).rglob (self.hls_name):
                self.hls_file = path
                break
        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def print (self, printer, verbose):
        printer.itemPlain ("DCP.rename", self.dcp_rename)
        printer.itemPlain ("   .hlsDir", self.hls_dir)
        hls_file = "<hlsDir>/" + (os.path.relpath (self.hls_file, self.hls_dir)
                                  if self.hls_file else 'Not found')
        printer.itemPlain ("   .hlsFile", hls_file)
        printer.itemPlain ("   .file", self.dcp_file)

        if verbose:
            printer.itemPlain ("     .jou", self.jou_file)
            printer.itemPlain ("     .log", self.log_file)

        if not self.hls_exists:
            print ("\n"
                   "ERROR: The hls directory was not found:\n"
                   f"  ->   {self.hls_dir}\n"
                   "  Perhaps --implementation has not been run",
                   file = sys.stderr)

        elif not self.hls_file:
            print ("\n"
                   "ERROR: The .dcp file was not found in the hls directory tree\n"
                  f"  ->   {self.hls_dir}\n"
                  f"       {self.hls_name}\n"
                  "  Either it was deleted or -implementation did not correctly run\n",
                  file = sys.stderr)
        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def execute (self, printer, verbose):

        level = '-verbose' if verbose else '-quiet'
        cmd   = ['vivado',
                 '-mode', 'batch',
                 '-source', self.tcl_file,
                 ]

        if self.jou_file:
            cmd += ['-journal', self.jou_file]
        if self.log_file:
            cmd += ['-log', self.log_file]

        # --------------------------------------------------------
        # Remove old files, cannot safely remove the directory
        # Don't know what else is in it or how many subdirectories
        # to remove
        # --------------------------------------------------------
        if os.path.exists (self.jou_file):
            os.remove (self.jou_file)

        if os.path.exists (self.log_file):
            os.remove (self.log_file)

        if os.path.exists (self.dcp_file):
            os.remove (self.dcp_file)

        cmd += ['-tclargs',
                self.hls_dir,
                self.dcp_rename,
                self.dcp_file,
                level]

        with subprocess.Popen (cmd,
                               stdout  = subprocess.PIPE,
                               stderr  = subprocess.PIPE,
                               text    = True,
                               bufsize = 1) as process:
            if verbose:
                for line in process.stdout:
                    if line[0] == '#':
                        continue
                    print(line, end='')

            status = process.wait ()
            if True or status:
                for line in process.stderr:
                    print(line, end = '')

        return status
    # --------------------------------------------------------------------------

# ------------------------------------------------------------------------------
