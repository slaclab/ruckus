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
import argparse
import sys
import os

sys.path.insert (0, os.path.dirname (os.path.dirname (__file__)))
from   vitispy._pypaths  import add_vitis_paths
add_vitis_paths ()

import vitispy.files     as     files
from   vitispy.project   import Project
from   vitispy.printer   import Printer
from   vitispy.workspace import Workspace
from   vitispy.dry_run   import DryRun
from   vitispy.run       import Run
from   vitispy.sgrseq    import SgrSeq
from   vitispy.optError  import optError
from   vitispy.manpage   import display_manpage
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
class SplitArgs (argparse.Action):
    def __call__ (self, parser, namespace, values, option_string=None):
        if     values: setattr (namespace, self.dest, values[0].split (','))
        else:          setattr (namespace, self.dest, [])
        return
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
def add_arguments (parser):

    parser.add_argument ('-h', '--help',
                         help    = 'Show custom help',
                         action  = 'store_true',
                         default = False)


    Workspace.add_arguments (parser)

    parser.add_argument ('parameters',
                         help    = "The list of components",
                         nargs   = '*',
                         default = None)

    parser.add_argument ('--verbose',
                         help    = 'Minimum output',
                         action  = 'store_true',
                         default = False)

    parser.add_argument ('--components',
                         help    = 'The target component(s)',
                         nargs   = '*',
                         default = None)

    parser.add_argument ('--list',
                         help    = 'List available components to run',
                         action  = 'store_true',
                         default = False)

    parser.add_argument ('--csim',
                         help    = 'run csim',
                         nargs   = '*',
                         const   = '--no_value--',
                         action  = SplitArgs)

    parser.add_argument ('--synthesis',
                         help    = 'run synthesis',
                         action  = 'store_true',
                         default = False)

    parser.add_argument ('--cosim',
                         help    = 'run cosim',
                         nargs   = '*',
                         const   = '--no_value--',
                         action  = SplitArgs)

    parser.add_argument ('--package',
                         help    = 'run package',
                         action  = 'store_true',
                         default = False)

    parser.add_argument ('--implementation',
                         help    = 'run implementation',
                         action  = 'store_true',
                         default = False)

    parser.add_argument ('--ip',
                         help    = 'create ip packaging',
                         nargs   = '*',
                         const   = '--no_value--',
                         action  = SplitArgs)

    parser.add_argument ('--all',
                         help    = 'run all',
                         nargs   = '*',
                         const   = '--no_value--',
                         action  = SplitArgs)

    parser.add_argument ('--exclude',
                         help    = 'list of run options to exclude')

    parser.add_argument ('--slow',
                         help    = 'make using the fast method',
                         action  = 'store_true',
                         default = False)

    DryRun.add_arguments (parser)

    Project.    add_arguments (parser)
    Project.Ip. add_arguments (parser)

    return
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
def report (verbose, printer, project, workspace, components, run):

    printer.separator ('=')
    if run == 'List':
        run = None
        printer.line ('List by Component', '')

    project.git = Project.Git (project.root)

    printer.line ("Workspace", workspace)
    printer.line ('Component', components)
    project.print_project (printer, verbose)

    print ()
    if run:
        run.print (printer)
    printer.separator ('-', 40)

    return
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
def merge (x, y):
    '''
   Merges x, y into a list, where x,y can either be a list or a comma separated
   string
    '''
    # --------------------------------------------------------------------------
    if x:
        # Ensure X is a list
        if len (x) == 1: lst = x[0].split (',')
        else:            lst = x
    else:
        lst = []

    if y:
        if len (y) == 1: lst += y[0].split (',')
        else:            lst += y

    return lst
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
class Options:
    def __init__ (self,
                  all_stages,
                  exclude,
                  csim,
                  synthesis,
                  cosim,
                  package,
                  implementation,
                  ip,
                  slow,
                  dry_run,
                  verbose):

        self.slow    = slow
        self.dry_run = dry_run
        self.verbose = verbose
        self.stages  = 0

        if all_stages is not None: self.stages = Run.Stage.All

        else:
            if csim is not None:  self.stages |= Run.Stage.CSim
            if synthesis:         self.stages |= Run.Stage.Synthesis
            if cosim is not None: self.stages |= Run.Stage.CoSim
            if package:           self.stages |= Run.Stage.Package
            if implementation:    self.stages |= Run.Stage.Implementation

        if all_stages is not None:
            if csim  is None:     csim  = 'all'
            if cosim is None:     cosim = 'all'
            if ip is None:        ip    = 'all'

            self. csim_set (csim)
            self.cosim_set (cosim)
            self.stages |= self.ip_set (ip)

        else:
            if self.stages & Run.Stage.CSim:  self. csim_set ( csim)
            if self.stages & Run.Stage.CoSim: self.cosim_set (cosim)

            self.stages |= self.ip_set (ip)

        # Exclude unwanted actions
        self.exclude = exclude
        if exclude:
            exclude_list = exclude.split (',')
            for item in exclude_list:
                unique = item[0:2]
                if (unique == 'cs'): self.stages &= ~Run.Stage.CSim
                if (unique == 'sy'): self.stages &= ~Run.Stage.Synthesis
                if (unique == 'co'): self.stages &= ~Run.Stage.CoSim
                if (unique == 'pa'): self.stages &= ~Run.Stage.Package
                if (unique == 'im'): self.stages &= ~Run.Stage.Implementation
                if (unique == 'ip'): self.stages &= ~Run.Stage.Ip_Zip
                if (unique == 'dc'): self.stages &= ~Run.Stage.Ip_Dcp

        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def csim_set (self, actions):

        # Hold on to the original request
        msk = self.action_msk ('csim', actions, Run.Msk.Make | Run.Msk.Run)

        self.csim     = msk != 0
        self.csim_msk = msk

        # -------------------------------------------------------
        # Modify the mask for limitations of the slow HLS actions
        # The fast modification only disallows Clean | Run combo
        # -------------------------------------------------------
        self.csim_fast_msk = Run.Msk.CSimFastValid[msk]
        self.csim_slow_msk = Run.Msk.CSimSlowValid[msk]

        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def cosim_set (self, actions):

        # Hold on to the original request
        msk = self.action_msk ('cosim', actions, Run.Msk.Make | Run.Msk.Run)

        self.cosim = msk != 0

        # --------------------------------------------------
        # Modify the mask for limitations of the HLS actions
        # --------------------------------------------------
        self.cosim_msk = Run.Msk.CoSimValid[msk]

        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @staticmethod
    def ip_set (ip_list):

        msk = 0

        if ip_list is None:
            return msk

        if not isinstance (ip_list, list):
            if ip_list == '--no_value--':
                msk = Run.Stage.Ip_Zip | Run.Stage.Ip_Dcp
                return msk
            else:
                ip_list = [ip_list]
        elif len (ip_list) == 0:
            msk = Run.Stage.Ip_Zip | Run.Stage.Ip_Dcp
            return msk

        gbl_msk = 0

        for opt in ip_list:
            n = len (opt)
            lcl_msk = 0

            if 'all'[0:n] == opt:
                lcl_msk =  Run.Stage.Ip_Zip | Run.Stage.Ip_Dcp
                gbl_msk |= lcl_msk
                continue

            if 'dcp'[0:n] == opt:
                lcl_msk = Run.Stage.Ip_Dcp
                gbl_msk |= lcl_msk
                continue

            if 'zip'[0:n] == opt:
                lcl_msk = Run.Stage.Ip_Zip
                gbl_msk |= lcl_msk
                continue

            optError ('hlsRun', 'Parameter', 'ip', opt, ip_list, 'dcp, zip, all')
            sys.exit (-1)

            opts = ""
            last = len (ip_list) - 1
            idx  = 0
            for o in ip_list:
                opts += o
                if idx == last:
                    break
                opts += ','
                idx  += 1

            nrm    = SgrSeq.nrm
            italic = SgrSeq.italic
            red    = SgrSeq.red
            green  = SgrSeq.green


            print (f"\n{red}ERROR{nrm}: Parameter {italic}{opt}{nrm} for {italic}--ip{nrm} is not one of"
                   f" [{italic}dcp, zip, all{nrm}]\n\n"
                   f" Perhaps a misspelling or the component selection is immediately after {italic}--ip, e.g{nrm}.\n\n"
                   f" $ {italic}hlsRun --ip '{opts}'{nrm}        {italic}# Wrong: '{opt}' will be eaten by --ip{nrm}\n"
                   f" $ {italic}hlsRun '{opts}'{nrm} --ip=<opts> {italic}# Okay\n\n"
                   f"  The parameter {italic}'--ip'{nrm} accepts a list which, according to bash rules,\n"
                   f"  will be whatever immediately follows, {italic}i.e.{nrm} '{opts}'\n\n",
                   f" {green}SUGGESTION{nrm}: Either specify the positional argument as the first argument or\n"
                   f"              use the safer, optional argument {italic}--component='{opts}'{nrm}\n", file=sys.stderr)
            sys.exit (-1)


        return gbl_msk
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @staticmethod
    def is_in (s, opList):
        for opt in opList:
            n = len (opt)
            if opt == s[0:n]:
                return True
        return False
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @staticmethod
    def action_msk (prm, optList, default_msk):

        # Convert to a tuple if not a list or tuple already
        if not isinstance (optList, (tuple, list)) :
            optList = (optList,)

        # If List is None, no action
        if optList is None:
            return 0

        msk = 0

        # If empty list, return the default action mask
        if len (optList) == 0:
            msk = default_msk
            return msk

        gbl_msk = 0

        for opt in optList:
            n = len (opt)
            lcl_msk = 0

            if 'all'[0:n] == opt:
                lcl_msk  = Run.Msk.Clean | Run.Msk.Make | Run.Msk.Run
                gbl_msk |= lcl_msk
                continue

            if 'clean'[0:n] == opt:
                lcl_msk  = Run.Msk.Clean
                gbl_msk |= lcl_msk
                continue

            if 'make'[0:n] == opt:
                lcl_msk  = Run.Msk.Make
                gbl_msk |= lcl_msk
                continue

            if 'run'[0:n] == opt:
                lcl_msk  = Run.Msk.Run
                gbl_msk |= lcl_msk
                continue

            # Option was not recognized
            optError ('hlsRun', 'Parameter', prm, opt, optList, 'clean, make, run, all')
            sys.exit (-1)

            opts = ""
            last = len (optList) - 1
            idx  = 0
            for o in optList:
                opts += o
                if idx == last:
                    break
                opts += ','
                idx += 1

            nrm    = SgrSeq.nrm
            italic = SgrSeq.italic
            red    = SgrSeq.red
            green  = SgrSeq.green

            print (f"\n{red}ERROR{nrm}: Parameter {italic}{opt}{nrm} for {italic}--{prm}{nrm} is not one of\n"
                   f"       [{italic}clean, make, run, all{nrm}]\n\n"
                   f" Perhaps a misspelling or the component selection is immediately after {italic}--{prm}, e.g{nrm}.\n\n"
                   f" $ {italic}hlsRun --{prm} '{opts}'{nrm}        {italic}# Wrong: '{opt}' will be eaten by --{prm}{nrm}\n"
                   f" $ {italic}hlsRun '{opts}'{nrm} --{prm}=<opts> {italic}# Okay\n\n"
                   f"  The parameter {italic}'--{prm}'{nrm} accepts a list which,\n"
                   f"  according to bash rules, will be whatever immediately follows, {italic}i.e.{nrm} '{opts}'\n\n",
                   f" {green}SUGGESTION{nrm}: Either specify the positional argument as the first argument or\n"
                   f"              use the safer, optional argument {italic}--component='{opts}'{nrm}\n", file=sys.stderr)
            sys.exit (-1)


            # Default the action if clean or run not specified
            if not (gbl_msk & Run.Msk.Clean) and not (gbl_msk & Run.Msk.Run):
                gbl_msk |= Run.Msk.Make

        return gbl_msk
    # --------------------------------------------------------------------------

# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
def noComponentsFound (printer, workspace, components):

    import difflib
    printer.line (f"Warning: No components found using {components},"
                   "choices are", sep='*')

    # ----------
    # Candidates
    # ----------
    cmps      = files.get_components (workspace, '*')
    cmp_names = []
    for cmp_path in cmps:
        cmp_name = os.path.splitext (os.path.split (cmp_path)[1])[0]
        cmp_names.append (cmp_name)

    # -----------------
    # Potential Matches
    # ----------------
    matches = []
    for cmp_name in components:
        ms = difflib.get_close_matches (cmp_name,
                                        cmp_names,
                                        n=4,
                                        cutoff=0.4)
        if len (ms):
            matches.extend (ms)

    icmp = 1
    cmps.sort ()
    for cmp_name in cmp_names:
        sep = '<-----' if cmp_name in matches else ''
        printer.item (icmp, cmp_name, sep, '')
        icmp += 1

    if len (matches):
        print ()
        matches.sort ()
        printer.line ("Perhaps you meant", '')
        icmp = 1
        for cmp_name in matches:
            printer.item (icmp, cmp_name, None)
            icmp += 1

    return
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
def doit ():
    parser = argparse.ArgumentParser (add_help = False,
                                     fromfile_prefix_chars = '@')

    add_arguments (parser)
    args = parser.parse_args ()
    if args.help:
        display_manpage (__file__)
        sys.exit (0)

    components = merge (args.parameters, args.components)
    printer    = Printer (18, 78, 20)
    needs      = Project.Need.Workspace

    if args.ip is not None:
        needs |= (Project.Need.Products_Root
              |   Project.Need.Ip_Root)

    project = Project (needs,
                       args.project,
                       args.package_root,
                       args.project_root,
                       args.products_root,
                       args.build_root,
                       args.workspace,
                       None,                # cfg_root   not needed
                       args.ip_dir)

    if project.error:
        status = project.report (project.error)
        return status

    workspace = project.workspace

    # ------------------------------------------------------
    # Check if the workspace exists and is a valid workspace
    # ------------------------------------------------------
    exists = Workspace.exists (workspace)
    if not exists:
        return nonExistentWorkspace (workspace)

    if not Workspace.isvalid (workspace):
        return Workspace.invalid_msg (workspace)

    options = Options (args.all,
                       args.exclude,
                       args.csim,
                       args.synthesis,
                       args.cosim,
                       args.package,
                       args.implementation,
                       args.ip,
                       args.slow,
                       args.dry_run,
                       args.verbose)

    if args.list:
        rc = 0
        if components is None or (len (components) == 0):
            components = ['*']

        workspace = Workspace.get (workspace)
        report (args.verbose, printer, project, workspace, components, 'List')

        cmp_paths = files.get_components (workspace, components)
        if len (cmp_paths):
            idx = 1
            for cmp_path in cmp_paths:
                cmp_name = os.path.split (cmp_path)[1]
                printer.item (idx, cmp_name, '')
                idx     += 1
        else:
            noComponentsFound (printer, workspace, components)
            rc = -1
        printer.footer ()

        return rc

    if options.stages == 0:
        print ("ERROR: No action was specify\n"
               "       Specify one of: --csim, --synthesis, --cosim, "
               "--package, --implementation, --ip",
               file=sys.stderr)
        return -1

    run       = Run (options, project, args, printer)
    workspace = Workspace.get (workspace)

    report (args.verbose, printer, project, workspace, components, run)

    cmps = files.get_components (workspace, components)

    rc = 0
    if cmps:
        icmp = 1
        cmps = sorted (cmps)
        left = len    (cmps)
        for cmp_path in cmps:
            printer.item (icmp, "Component", cmp_path)
            status = run.execute (cmp_path)
            if status:
                rc = status   # keep last non-zero so a failed stage propagates
            left -= 1
            icmp += 1
            if left and args.verbose:
                print ()
    else:
        noComponentsFound (printer, workspace, components)

    printer.footer ()
    return rc
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
def nonExistentWorkspace    (workspace):
    Workspace.not_exists_msg (workspace)
    return -1
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
main = doit
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
if __name__ == '__main__':
    status = main ()
    sys.exit (status)
# ------------------------------------------------------------------------------
