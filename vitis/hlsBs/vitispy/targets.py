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
import sys
import os
import fnmatch
import glob
from   types import SimpleNamespace

if __name__ == '__main__' :
    sys.path.append(os.path.split(os.path.split(__file__)[0])[0])

from vitispy.version       import Version
from vitispy.maps          import Maps
from vitispy.project       import Project
from vitispy.componentInfo import ComponentInfo
from vitispy.printer       import Printer

# ----------------------------------------------------------------------------


# -----------------------------------------------------------------------------
class TargetMin:
    def __init__ (self, cmp_name, cmp_path):
        self.cmp_path = os.path.relpath(cmp_path)
        self.cmp_name = cmp_name

        cmp_info = ComponentInfo (cmp_path, True)
        self.errs = cmp_info.errs

        if cmp_info.errs:
            self.cfg_path = None
            self.cfg_name = None
        else:
            self.cfg_path = os.path.relpath (cmp_info.cfg_files[0])
            self.cfg_name = os.path.split   (self.cfg_path)[1]
        return
# -----------------------------------------------------------------------------


# ------------------------------------------------------------------------------
class Target:
    '''
    A target is a candidate for an eventual build of an HLS configuration file and
    its component. This method
       - Adds the vitis version and the configuration name to the map
       - Resolves the originating target path and configuration and the
         component path.
    The component name (i.e. just the file name portion of the path) is used
    as the unique identifier for the target.  This identifier must be unique
    for this candidate target to be added to the list of targets

    '''
    def __init__ (self,
                  workspace,
                  cfg_root,
                  ctb_types,
                  fmt_map,
                  tgt_key,
                  cfg_template,
                  cmp_template):
        '''
        Constructs a target candidate

        Args:
           workspace   :  The fully resolved path to the VITIS/HLS  workspace
           fmt_map     :  The source of the unresolved definitions for this
                          target
           cfg_template:  Used to create the fully resolved name of the HLS
                          configuration file
           cmp_template:  Used to create the fully resolved name of the HLS
                          component directory within the workspace
        '''
        self.map   = fmt_map
        map_list   = list (fmt_map.values())
        self.build = map_list[ctb_types[0]].object
        self.fpga  = map_list[ctb_types[1]].object


        # ---------------------------------------------------
        # Complete the configuration and component file paths
        # ---------------------------------------------------
        cfg_tmp  = os.path.expandvars (cfg_template.template)
        cfg_pre  = cfg_template.prefix
        cmp_tmp  = os.path.expandvars (cmp_template.template)
        cmp_pre  = cmp_template.prefix

        cfg_root = cfg_root.format_map (fmt_map)

        self.complete_cmp_path (workspace, fmt_map, cmp_pre, cmp_tmp)
        self.complete_cfg_path (cfg_root,  fmt_map, cfg_pre, cfg_tmp)

        # -----------------------------------------------------
        # Could have failed to complete the cmp_path because it
        # depended on the cfg_path name which was not available
        # until the cfg_path was completed.
        # -----------------------------------------------------
        if not self.cmp_path:
            self.complete_cmp_path (workspace, fmt_map, cmp_pre, cmp_tmp)


        # Check if still not resolved
        if self.cmp_path is None or self.cfg_path is None :
            msg = ""
            cmp = f"     : Product.CmpTemplate -> prefix = '{cmp_pre}', template = '{cmp_tmp}'\n"
            cfg = f"     : Product.CfgTemplate -> prefix = '{cfg_pre}', template = '{cfg_tmp}'\n"

            if self.cmp_path is None and self.cfg_path is None:
                msg = ("Neither the component nor configuration path coud be resolved, check\n" +
                        cmp + cfg)

            elif self.cmp_path is None:
                msg =  "The component path could not be resolved, check\n" + cmp

            elif self.cfg_path is None:
                msg =  "The configuration path could not be resolved, check\n" + cfg

            print (f"\nERROR: {msg}", file = sys.stderr)
            sys.exit  (-1)

        if tgt_key:
            self.tgt_key  = tgt_key
            self.tgt_path = fmt_map[tgt_key]
            self.tgt_name = os.path.split(
                os.path.splitext (self.tgt_path)[0])[1]
        else:
            self.tgt_key  = None
            self.tgt_path = None
            self.tgt_name = None

        return
    # --------------------------------------------------------------------------


    # --------------------------------------------------------------------------
    def complete_cmp_path (self, workspace, fmt_map, prefix, template):
        try:
            self.cmp_path = template.format_map (fmt_map)
            if not os.path.isabs (self.cmp_path) :
                self.cmp_path = os.path.join (workspace, self.cmp_path)

            self.cmp_path   = os.path.realpath (self.cmp_path)
            self.cmp_name   = os.path.split    (self.cmp_path)[1]
            fmt_map[prefix] = SimpleNamespace  (path = self.cmp_path,
                                                name = self.cmp_name)
        except KeyError:
            self.cmp_path = None

        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def complete_cfg_path (self, cfg_root, fmt_map, prefix, template) :
        try:
            self.cfg_path = template.format_map (fmt_map)
            if not os.path.isabs (self.cfg_path):
                self.cfg_path = os.path.join (cfg_root, self.cfg_path)


            self.cfg_path               = os.path.realpath (self.cfg_path)
            self.cfg_dir,namext         = os.path.split    (self.cfg_path)
            self.cfg_name, self.cfg_ext = os.path.splitext (namext)

            if not self.cfg_ext:
                self.cfg_ext   = '.cfg'
                self.cfg_path += self.cfg_ext

            fmt_map[prefix] = SimpleNamespace (path = self.cfg_path,
                                               dir  = self.cfg_dir,
                                               name = self.cfg_name,
                                               ext  = self.cfg_ext)
        except KeyError:
            self.cfg_path = None
    # --------------------------------------------------------------------------


    # --------------------------------------------------------------------------
    def print(self):
        print (f"cfg_path  = {self.cfg_path}\n"
               f"cfg_name  = {self.cfg_name}\n"
               f"component = {self.component}\n")
##               f"build     = {self.build}\n",
##               f"fpga      = {self.fpga}\n")
    # --------------------------------------------------------------------------

# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
class Targets:

    # --------------------------------------------------------------------------
    '''
    Trims the list of all target candidates using a wildcard list to select.

    Args:
       targets:  The list of targets
       filters:  A single list of strings containing the usual shell
                 wildcards

    Returns:
       The trimmed list of candidates
    '''
    # --------------------------------------------------------------------------
    @staticmethod
    def filter (targets, filters):

        class Filtered:
            def __init__(self):
                self.accepts = []
                self.rejects = []
                return

        # -------------------------------
        # If not list, convert it to one
        # ------------------------------
        if not isinstance (filters, (list, tuple)):
            flts = filters.split (',')
        else:
            flts = filters

        filtered = Filtered ()
        for target in targets:
            for flt in flts:
                match = fnmatch.fnmatch (target.cmp_name, flt)
                if match:
                    filtered.accepts.append (target)
                else:
                    filtered.rejects.append (target)

        return filtered
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @staticmethod
    def no_candidate_targets (targets, action, project):
        printer = Printer ()

        printer.header (f"{action}")
        printer.line   ("ERROR: No candidates were formed by the project file")
        printer.line   (
            "           This is likely due to a bad source file(s) product specifications")
        printer.line   ("       Check the following project file(s)")

        idx = 1
        for prj_file in project.prj_files:
            printer.item (idx, prj_file, '')
            idx += 1

        return -1
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @staticmethod
    def no_user_targets(targets, action, tgtList):
        printer = Printer()

        printer.header    (f"{action}")
        printer.line      (f"ERROR: No targets found matching <{tgtList}>")
        printer.separator ('-')
        printer.line      ("Candidates are")

        idx = 1
        for target in targets:
            printer.item (idx, target.cmp_name, '')
            idx += 1

        printer.footer ()
        return -1
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def __init__ (self, workspace, products):
        '''
        Populates the list of all possible targets.

        Args:
           workspace  :  The HLS Vitis workspace
           products   :  The list of products. This comes from the user's
                         project file
        '''

        self.workspace = workspace
        self.targets   = []

        for product in products:

            if isinstance (product.targets, (list, tuple)):
                prd_targets =  product.targets
            else:
                prd_targets = (product.targets,)

            for prd_target in prd_targets:

                # -------------------------------------
                # Retrieve the target member information
                # -------------------------------------
                cfg_template = prd_target.cfg_template
                cmp_template = prd_target.cmp_template
                contributors = prd_target.contributors

                maps = Maps (contributors, products[0]._Ctb)

                tgt_key = None

                # Each map yields a target
                for fmt_map in maps.maps:

                    # --------------------------------------------------------
                    # Add the vitis version and git for any possible usage
                    # Being a global it is not property of the
                    # target dictionaries
                    # --------------------------------------------------------
                    fmt_map['vitis'] = SimpleNamespace (version = Version.version)
                    fmt_map['git']   = product.project.git.ns

                    target = Target (workspace,
                                     product.project.cfg_root,
                                     maps.ctb_types,
                                     fmt_map,
                                     tgt_key,
                                     cfg_template,
                                     cmp_template)

                    if target.cmp_name not in self.targets:
                        self.targets.append (target)

                        prd_target.cfg_path = target.cfg_path
                        prd_target.cfg_dir  = target.cfg_dir
                        prd_target.cfg_name = target.cfg_name
                        prd_target.cfg_ext  = target.cfg_dir
                        prd_target.cmp_name = target.cmp_name
                        prd_target.cfg_path = target.cfg_path
                    else:
                        print (
                            f"ERROR: duplicate component found {target.cmp_name}")

        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def classify (workspace, products, targets, filters, configurations):
        '''
        Classifies potential configuration files as
           1. Existing -- a configuration file that both is accepted by the
                          filters
              and is known to this project and exists
           2. Missing  -- a configuration file that both is accepted by the
                          filters
              and is known to this project but is absent
           3. Cruft   --- A file in any of the directories with the file
                          extensions used by that directory when creating
                          a configuration file

        Args:
          products       :  List of the project's products
          targets        :  List of the fully fleshed out known targets of this
                            project
          filters        :  List of wildcard specifications used to filter the
                            list of targets to those of current interest
          configurations :  Possible configuration template override

        Returns:
          A classification class giving lists of existing and missing targets and
          a list of 'cruft' files, i.e. files in directories known by the project
          to contain configuration files

        CAVEAT
        The Existing and Missing categories are hard concepts, i.e.
           1. Either the file is known to be a target of this project or it isn't
           2. Either the file exists in the file system or it doesn't

        However being classified as 'Cruft' is done via 2 criteria. The first
        is a very sure way
           1. The components in the workspace are examined to see if the json
              file contains a reference to the file

        If the corresponding component does not exist, this fails and uses a
        heuristic method.

        By definition, such files are not known to the project, whether it is
        a configuration file or not cannot be definitively determined. Consider 2
        files
        'file1.cfg' and 'file2.txt',  It is only by some convention that
        'file1.cfg' is thought to be a configuration file and 'file2.txt' is not.

        How some unknown file got there and the naming conventions used by its
        producer are unknowable.  There are 2 ways to address this

          1. Demand the user provide a template giving the naming convention.
             While formally correct this was deemed too burdensome and
             error-prone.
             In practice, no user is diligently going to maintain such a list

          2. Adopt the naming conventions of the current project, which is what
             has been chosen.

        Because of this, the user is encouraged to use a consistent naming
        convention within a project. The most natural convention is to use a
        consistent file extension and while anything will do, the most natural
        extension is .cfg.
        '''
        # --------------------------------------------------------------------------
        class Cruft:
            def __init__(self, cfg_path, cmp_path):
                self.cfg_path = cfg_path
                self.cmp_path = cmp_path
                self.cmp_name = None
                if cmp_path:
                    self.cmp_name = os.path.split(cmp_path)[1]
        # --------------------------------------------------------------------------

        # --------------------------------------------------------------------------
        class Categories:
            def __init__(self):
                self.existing = []
                self.missing  = []
                self.cruft_lo = []
                self.cruft_hi = []

        category = Categories ()
        if not isinstance(filters, (list, tuple)):
            filters = (filters,)

        # --------------------------------------------------
        # Lists to keep track of what has already been seen
        # to avoid duplicates, which is possible with wildcards
        # resolving to the same directory or file
        # --------------------------------------------------
        cfg_wcs   = []
        cfg_files = []

        # --------------------------------------------------
        filtered = Targets.filter (targets, filters)
        if len (filtered.accepts) == 0:
            Targets.no_user_targets (filtered.rejects, 'classifying', filters)
            return None

        category.missing = filtered.accepts

        # -----------------------------------------------------------
        # This changes any target specific symbol translation to '*'
        # Global symbol translation is still allowed
        # NOTE: Currently the only global symbol is the vitis version
        #       but this could change -> need to formalize what the
        #       global symbols are.
        # -----------------------------------------------------------
        ignore_paths = (os.path.join (workspace, '_ide'),
                        os.path.join (workspace, 'logs'))

        # ----------------------------------------------------------------------
        # Scavenge for cruft in components in the workspace
        # -------------------------------------------------
        cmp_wc        = os.path.join (workspace, '*')
        cmp_paths_org = glob.glob    (cmp_wc)
        cmp_paths     = []

        # --------------------------------------------------
        # Reorder the cmp_paths in the order of the targets
        # This is horrible implementation, but it doesn't
        # change the original classification loop
        #
        # TODO: Redo this to avoid a lot of duplicate work
        # --------------------------------------------------
        for target in targets:

            # --------------------------------------------------
            # Since cmp_paths_org will be have elements removed
            # the loop must be done over a copy, And folk wonder
            # why Python is slow...
            # --------------------------------------------------
            cmp_paths_cpy = cmp_paths_org.copy ()
            for cmp_path in cmp_paths_cpy:
                if target.cmp_path == cmp_path:

                    # Place all the existing ones first on the list
                    cmp_paths.append     (cmp_path)
                    cmp_paths_org.remove (cmp_path)

                elif cmp_path in ignore_paths or not os.path.isdir (cmp_path) :

                    # Remove any ignore paths and non-directories
                    cmp_paths_org.remove (cmp_path)

        # Tack on all the remaining
        cmp_paths.extend (cmp_paths_org)

        for cmp_path in cmp_paths:

            #  Ignore the _ide,logs, etc directories in the workspace
            ## The reorder loops has removed the ignore_paths and non-directories
            ## if cmp_path in ignore_paths:
            ##    continue

            ## Component path must be a directory
            ## if not os.path.isdir(cmp_path):
            ##    continue

            cmp_info = ComponentInfo (cmp_path, True)
            if cmp_info.errs:
                # ----------------------------------------
                # The component is present
                # Check on its configuration file
                #   1) If not absent -> call cruft
                #   2) If     absent -> leave as missing
                # ----------------------------------------
                if not (cmp_info.errs & ComponentInfo.ErrNoCfgFile):
                    category.cruft_hi.append (Cruft (None, cmp_path))
                    continue

            cfg_paths = cmp_info.cfg_files
            if not isinstance (cfg_paths, list):
                cfg_paths = [cfg_paths]

            for cfg_path in cfg_paths:
                if cfg_path in cfg_files:
                    continue
                cfg_files.append (cfg_paths)

                # --------------------------------------
                # Check if in the pool of all candidates
                # --------------------------------------
                tgt = (next ((target for target in targets
                              if target.cfg_path == cfg_path), None))

                if not tgt:
                    category.cruft_hi.append (Cruft (cfg_path, cmp_path))
                else:
                    # -----------------------------------------------
                    # This is a legitimate target,
                    # If in missing, promote from missing -> existing
                    # -----------------------------------------------
                    tgt = (next ((target for target in category.missing
                                  if target.cfg_path == cfg_path), None))
                    if tgt:
                        category.missing.remove  (tgt)
                        category.existing.append (tgt)
                    else:
                        tgt = (next ((target for target in filtered.rejects
                                      if target.cfg_path == cfg_path), None))

                        if not tgt:
                            category.cruft_hi.append (Cruft (cfg_path, cmp_path))
        # ---------------------------------------------------------------------

        # ---------------------------------------------------------------------
        # Process each unexpanded project target
        # ---------------------------------------
        for product in products:
            product.configurations = configurations

            if isinstance(product.targets, (list, tuple)):
                prd_targets = product.targets
            else:
                prd_targets = (product.targets,)

            for prd_target in prd_targets:
                # ---------------------------------------------------------------
                # Examine the contents of all the targets configuration
                # directories to see if there is any cruft in there. This is
                # somewhat heuristic, no way to do it completely right, so
                # it is not critical.
                # ----------------------------------------------------------
                cfg_dir = prd_target.cfg_dir
                cfg_ext = prd_target.cfg_ext
                cfg_wc  = os.path.join(cfg_dir, '*') + cfg_ext
                cfg_wc  = os.path.realpath(cfg_wc)

                # -----------------------------------------
                # If have already seen this cfg_wc, move on
                # -----------------------------------------
                if cfg_wc in cfg_wcs:
                    continue

                # -----------------------------
                # New cfg_wc, get all the files
                # -----------------------------
                cfg_wcs.append(cfg_wc)
                files = glob.glob(cfg_wc)

                for file_path in files:
                    # ---------------------------------------
                    # If have already seen this file, move on
                    # ---------------------------------------
                    if file_path in cfg_files:
                        continue

                    # ------------------------
                    # Check if in the existing
                    # ------------------------
                    tgt = (next ((target for target in category.existing
                                  if target.cfg_path == file_path), None))

                    if tgt:
                        # ------------------------------------------
                        # Target exists, so already accounted for
                        # ------------------------------------------
                        continue

                    # --------------------------------------
                    # Not in the pool of existing components
                    # Make sure not already seen
                    # --------------------------------------
                    if (any ((cruft for cruft in category.cruft_hi
                              if cruft.cfg_path == file_path))):
                        continue

                    # ---------------------------------------------------
                    # Check if in the pool of known, but rejected targets
                    # If so, it is not 'cruft', just not of interest.
                    # -----------------------------------------------
                    tgt = (any ((target for target in filtered.rejects
                                 if target.cfg_path == file_path)))
                    if not tgt:
                        # --------------------------------------------------------
                        # Completely unknown file, but it does fit the pattern for
                        # a configuration file so classify it as cruft leftover
                        # from some previous project populating the directory
                        # --------------------------------------------------------
                        category.cruft_lo.append (Cruft (file_path, None))

        return category
    # --------------------------------------------------------------------------

# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
if __name__ == "__main__":

    # ----------------------------
    # Simple test/debugging method
    # ----------------------------
    project_file = os.path.expandvars("$HLSBS_PROJECT")
    needs        = 0
    project      = Project(needs,
                           project_file,
                           None,
                           None,
                           None,
                           None,
                           None,
                           None)

    workspace    = 'tmp/jj/ws'

    # ------------------------------------------------------
    # Retrieve the candidate products and form their targets
    # -----------------------------------------------------
    project.get_products ()

    tgt = Targets (workspace, project.products)
    targets = tgt.targets

    print("All targets")
    for target in targets:
        print (target.cmp_name)

    trim = sys.arg[1] if (len(sys.argv) > 1) else '*'
    classes = Targets.classify (workspace,
                                project.products,
                                targets,
                                trim,
                                None)

    print ("\n\nResults")
    for _ in classes.existing:
        print(f"present  = {_.cfg_path}")

    for _ in classes.missing:
        print(f"missing  = {_.cfg_path}")

    for _ in classes.cruft_lo:
        print(f"cruft_lo = {_.cfg_path}")

    for _ in classes.cruft_hi:
        print(f"cruft_hi = {_.cfg_path}")

    filtered = Targets.filter (targets, trim)
    print(f"\nFiltered accepts {trim}")
    for target in filtered.accepts:
        print (target.cmp_name)

    print (f"\nFiltered rejects {trim}")
    for target in filtered.rejects:
        print (target.cmp_name)

# ------------------------------------------------------------------------------
