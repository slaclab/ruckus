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
import glob
import shutil
from   pathlib import Path

from  vitispy.workspace    import Workspace
from  vitispy.version      import Version
from  vitispy.component    import Component
from  vitispy.directory    import Directory
from  vitispy.vitis_client import connect_vitis
# ----------------------------------------------------------------------------


# ------------------------------------------------------------------------------
# Class holding parameters common to all configurations
# ------------------------------------------------------------------------------
class Configuration:

    # --------------------------------------------------------------------------
    # Construct the generic configuration specification
    # --------------------------------------------------------------------------
    def __init__ (self, args, create_components, project, product):

        configurations = project.configurations
        if configurations:
            configurations = os.path.expandvars (configurations)

        self.workspace      = Workspace.get (project.workspace)
        self.configurations = configurations
        self.project        = project
        self.spc_print      = project.spc_print
        self.dry_run        = args.dry_run
        self.verbose        = args.verbose
        self.create         = args.create is not None
        self.replace        = args.replace is not None
        self.import_file    = None

        if create_components:
            self.comp   = Component (project, args, self.workspace)
        else:
            self.comp   = None
            self.client = None

        # ---------------------------------------------------
        # Currently only need a Vitis client if
        #  1. not a dry_run
        #  2. doing a create or replace
        #
        # This accomplishes two goals
        #  1. speeds up the process, client creation is slow
        #  2. more importantly, client creation will fail if
        #     the Vitis IDE/GUI is running
        # ---------------------------------------------------
        if not self.dry_run and (self.create or self.replace):
            self.client = connect_vitis ()

            # Only need to set the workspace if have components
            self.set_workspace (self.client)

        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def print_common (self, printer, verbose):

        caption = ('Creating Configuration' if self.create else
                   'Replacing Configuration')
        if self.comp:
            caption += ' + Component'

        printer.header (caption)

        if (self.workspace):
            printer.line ("Workspace", self.workspace)

        self.project.print_project (printer, verbose)

        if self.verbose:

            if self.project.spc_print and self.project.spc_print.com_print:
                print()
                for item in self.project.spc_print.com_print:
                    if item[1]:
                        itm = item[1]
                        if item[2]:
                            itm = os.path.realpath (os.path.expandvars (itm))

                        printer.line (item[0], itm)

        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @staticmethod
    def print_argv (printer, label, argv):

        sep    = ':'
        prefix = ''
        opts   = argv.split(' -')

        for opt in opts:
            if len (opt):
                printer.itemPlain (label, prefix + opt, sep)
                label  = ''
                sep    = ''
                prefix = ' -'
        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    # Print the configuration specification parameters
    # --------------------------------------------------------------------------
    def print (self, printer, idx, target, status, seps, message, verbose):

        sep = seps[0] if status else seps[1]
        printer.item (idx, "Configuration", target.cfg_path, sep)

        if self.comp:
            failure = (not status and (len(message) == 2))
            sep     = seps[0] if not failure else seps[1]
            printer.itemPlain ("Component",  self.comp.cmp_dir, sep)

        if not verbose:
            return

        # ----------------------------
        # Project specific information
        # ----------------------------
        if self.project.spc_print and self.project.spc_print.cfg_print:
            for item in self.project.spc_print.cfg_print:
                if len (item) == 0:
                    continue
                if item[1]:
                    itm = item[1].format_map (target.map)
                    printer.itemPlain (item[0], itm)

        printer.itemPlain ("Fpga", target.fpga)

        if self.verbose:
            printer.itemPlain ("Package.name",  self.project.package.ip.name)
            printer.itemPlain ("Top HLS",       self.top)

            if hasattr (self,    'sim_argv') and self.sim_argv:
                self.print_argv (printer, "Sim_argv",   self.sim_argv)

            if hasattr (self,  'csim_argv') and self.csim_argv:
                self.print_argv (printer, "CSim_argv",  self.csim_argv)

            if hasattr (self, 'cosim_argv') and self.cosim_argv:
                self.print_argv (printer, "CoSim_argv", self.cosim_argv)

        if (self.dry_run):
            printer.itemPlain("Action", "Dry Run <-- Note", '*')

        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @staticmethod
    def copy_hlsHelpers (dst_dir):
        '''
        Copies the *.hh file in Directory.include into the dst_dir.

        Returns
        The full directory path to ImportFile.hh, which is directly
        included into the user's test bench file via -include option
        of the compile command.

        Args:
           dst_dir  The destination directory.  This is typically a
                    subdirectory of the user's build directory. As
                    such, it typically does not get committed to git.
        '''
        import_file = None

        # --------------------------------------------
        # Ensure the destination directory path exists
        # --------------------------------------------
        os.makedirs (dst_dir, exist_ok=True)

        # ------------------------------------------------------------
        # Copy include files in the hlsBs include directory to inc_dir
        # -------------------=----------------------------------------
        src_files = glob.glob (os.path.join (Directory.include, '*.hh'))
        for src_file in src_files:
            filename = os.path.basename (src_file)
            dst_file = os.path.join (dst_dir, filename)

            # ------------------------------------------------
            # ImportFile is treated specically since it is the
            # target of a -include compile time directive.
            # ------------------------------------------------
            if filename == "ImportFile.hh":
                import_file = dst_file

            # -----------------------------------------------------------
            # Copy if dst_file is non-existent of older than the src_file
            # -----------------------------------------------------------
            if (not os.path.isfile (dst_file) or
                    os.path.getmtime (dst_file) < os.path.getmtime (src_file)):
                shutil.copy (src_file, dst_file)

        return import_file
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def execute(self, target):

        build    = target.build
        cmp_name = target.cmp_name
        cfg_name = target.cfg_name
        cfg_path = target.cfg_path

        # -----------------------------------
        # Resolve the target dependent values
        # -----------------------------------
        self.top = build.top

        if hasattr (build, 'ldflags'):
            self.ldflags = build.ldflags
        else:
            self.ldflags = None

        # ------------------------------------
        # Programmatically set desired options
        # ------------------------------------
        if hasattr (build, 'sim'):
            sim_argv = build.sim_argv
            if sim_argv:
                self.sim_argv = sim_argv.format_map (target.map)
            else:
                self.sim_argv = None
        else:
            self.sim_argv = None

        if build.csim_argv:
            csim_argv = build.csim_argv
            if csim_argv:
                self.csim_argv = csim_argv.format_map (target.map)
            else:
                self.csim_argv = None
        else:
            self.csim_argv = None

        if build.cosim_argv:
            cosim_argv = build.cosim_argv
            if cosim_argv:
                self.cosim_argv = cosim_argv.format_map (target.map)
            else:
                self.cosim_argv = None
        else:
            self.cosim_argv = None

        # -------------------------------------------------------------------
        # Complete package IP
        # None was initially given, then take it from the cfg_path's file name
        # -------------------------------------------------------------------
        if self.project.package.ip.name_template is None:
            self.project.package.ip.name = cfg_name
        else:
            self.project.package.ip.name = (
                self.project.package.ip.name_template.format_map (target.map))

        exists = Path (target.cfg_path).is_file()
        if (exists):
            if (not self.replace):
                message = "WARNING: Using existing, (add --replace to replace)"
                if self.comp:
                    status, cfg_added, msg = self.comp.execute (self.client,
                                                                target.cmp_name,
                                                                target.cfg_path)
                    return False, [message, msg]
                else:
                    return False, [message]

            elif not self.dry_run:
                os.remove     (target.cfg_path)
                shutil.rmtree (target.cmp_path)

        self.fpga = target.fpga
        if not self.dry_run:

            # ----------------------------------------------------------------
            # Write the common stringification file to build/include directory
            # ----------------------------------------------------------------
            dst_root         = os.path.join (self.project.build_root, 'include')
            dst_dir          = os.path.join (dst_root, 'hlsHelpers')
            self.import_file = self.copy_hlsHelpers (dst_dir)

            cfg_file = self.client.get_config_file (path=cfg_path)

            # --------------------------------
            # Fpga Part + clock + uncertainty
            # --------------------------------
            self.fpga.add (cfg_file)

            # ---------------------
            # Package (IP + Output)
            # ---------------------
            self.project.add (cfg_file)


            # ------------------------------------------------
            # Add the specific configuration the build sources
            # ------------------------------------------------
            self.add_sources (build,
                              cfg_file,
                              cfg_name,
                              cmp_name,
                              self.workspace,
                              target.map,
                              dst_root,
                              self.import_file)

        # -------------------------------------
        # Create the HLS component if requested
        # -------------------------------------
        if (self.comp) and not self.dry_run:
            status, ignore, msg = self.comp.execute (self.client,
                                                     target.cmp_name,
                                                     target.cfg_path)
            if (exists):
                return True, ["Replaced", msg]
            else:
                return True, ["Created",  msg]

        elif self.comp and self.dry_run:
            self.comp.cmp_dir = os.path.join (self.workspace, target.cmp_name)

        if (exists):
            return True, ["Replaced"]
        else:
            return True, ["Created"]

    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    # Compose cfg path by adding the extension if it is missing
    # ---------------------------------------------------------
    @staticmethod
    def compose_path (cfg_file):

        extension = os.path.splitext (cfg_file)[1]
        if (extension):
            return cfg_file
        else:
            return cfg_file + '.cfg'
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    # Sets the workspace iff a component is to be generated

    def set_workspace(self, client):
        if self.comp:
            Workspace.set(client, self.comp.workspace)
        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @staticmethod
    def make_relative (file_path, rel_path, expand=True):
        if expand:
            file_path = os.path.expandvars (file_path)

        file_path = os.path.relpath (os.path.realpath (file_path),
                                     os.path.realpath ( rel_path))
        return file_path
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    class SafeDict (dict):
        def __missing__(self, key):
            return f"{{{key}}}"  # Returns the original placeholder like {key}
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @staticmethod
    def expand_incs(includes, cmp_name, fmt_map, rel_path, src_file):

        incs = ''
        errs = 0

        if not isinstance (includes, (list, tuple)):
            includes = (includes,)

        for inc in includes:
            paths = inc.paths
            dtype = inc.type

            if not isinstance (paths, (list, tuple)):
                paths = [paths]

            for path in paths:
                path = path.format_map (fmt_map)
                exp_path = os.path.expandvars (path)

                if dtype == 'abs_path':
                    inc_path = exp_path
                    inc_dir  = '/' + path

                elif dtype == 'rel_path':
                    if os.path.isabs(exp_path):
                        inc_dir  = Configuration.make_relative (exp_path,
                                                                rel_path,
                                                                True)
                        inc_path = os.path.join (rel_path, exp_path)
                    else:
                        inc_path = exp_path
                        inc_dir  = path

                # -----------------------------
                # Check the include path exists
                # -----------------------------
                exists = os.path.isdir(inc_path)
                if not exists:
                    print (f"ERROR: inc_path = {inc_path} does not exist\n"
                           f"     : exp_path = {exp_path}\n"
                           f"     : rel_path = {rel_path}\n"
                           f"     : src_file = {src_file}\n"
                           f"     : cmp_name = {cmp_name}\n"
                           f"     : type     = {dtype}", file=sys.stderr)
                    errs += 1

                incs += ' -I ' + inc_dir

        return errs, incs
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @staticmethod
    def include_add (import_needed, import_file, rel_path, dname, src_file):
        defs = ''

        if import_needed:
            import_file = os.path.relpath(
                os.path.realpath (import_file),
                os.path.realpath (rel_path))
            defs += " -include  " + import_file

        defs += " -D" + dname + "=" + src_file
        return defs
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @staticmethod
    def expand_defs(defines, cmp_name, src_file, fmt_map, import_file):

        defs    = ''
        errs    = 0
        import_needed = True

        for d in defines:
            dname = d.name
            dtype = d.type

            # ---------------------------
            # Define is just a flag value
            # ---------------------------
            if dtype == 'flag':
                defs += ' -D' + dname
                continue

            value = d.value

            # -----------------------------------
            # All remaining types require a value
            # -----------------------------------
            if not value:
                print (f"ERROR: {dname} define of type {dtype} missing the required value\n"
                       f"   ->: {src_file}")
                errs += 1

            # ---------------------------
            # Define -> -D <Name>=<Value>
            # ---------------------------
            if dtype == 'string':
                define  = ' -D ' + dname
                define += '=' + value.format_map (fmt_map)
                defs   += define
                continue

            # ---------------------------------------
            # Define is including an absolute file
            # ---------------------------------------
            elif dtype == 'abs_file':
                # If value begins with '{' treat as substitution value, else use as is
                file_path = value.format_map   (fmt_map) if value[0] == '{' else value
                abs_file  = os.path.expandvars (file_path)
                exists    = os.path.isfile     (abs_file)
                if not exists:
                    print
                    (f"ERROR: {dname} define type {dtype} file does not exist\n"
                     f"     : {abs_file}\n"
                     f"   ->: {src_file}\n")
                    errs += 1
                    continue

                rel_path = None
                defs    += Configuration.include_add (import_needed,
                                                      import_file,
                                                      rel_path,
                                                      dname,
                                                      abs_file)
                import_needed = False


            # -------------------------------------------------
            # Define is including a file relative to the source
            # -------------------------------------------------
            elif dtype == 'rel_file':
                # If value begins with '{' treat as substitution value, else use as is
                file_path = value.format_map   (fmt_map) if value[0] == '{' else value
                exp_file  = os.path.expandvars (file_path)
                rel_path  = os.path.expandvars (d.rel_path.format_map (fmt_map))

                if os.path.isabs (exp_file):
                    abs_file = exp_file
                    rel_file = Configuration.make_relative (file_path, rel_path)
                else:
                    rel_file = file_path
                    abs_file = os.path.realpath(os.path.join (rel_path,
                                                             exp_file))

                exists = os.path.isfile(abs_file)
                print
                if not exists:
                    print(
                        f"ERROR: {dname} define type {dtype} file does not exist\n"
                        f"     : {file_path}\n"
                        f"     : {rel_path}\n"
                        f"     : {rel_file}\n"
                        f"   ->: {abs_file}\n")
                    errs += 1
                    continue

                defs += Configuration.include_add (import_needed,
                                                   import_file,
                                                   rel_path,
                                                   dname,
                                                   rel_file)
                import_needed = False

            # --------------------------
            # Error: Unknown define type
            # --------------------------
            else:
                print(
                    f"ERROR:  Type  = {dtype} is not a recognized define type\n"
                    f"     :  Name  = {dname}\n"
                    f"     : Value = {value}\n"
                    f"    -> {src_file}", file = sys.stderr)
                errs += 1

        return errs, defs
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @staticmethod
    def _add_sources(cfg_file,
                     cfg_name,
                     cmp_name,
                     workspace,
                     fmt_map,
                     cfg_path,
                     sources,
                     label,
                     inc_root,
                     import_file):

        errors     = 0
        first      = True
        key_file   = label + '.file'
        key_cflags = label + '.file_cflags'

        for source in sources:

            for file_path in source.files:
                file_path = os.path.expandvars (file_path)
                exists    = os.path.isfile     (file_path)
                errs      = 0
                incs      = None
                defs      = None

                if not exists:
                    print (f"ERROR: In {label} files, file does not exist\n"
                           f"   ->  {file_path}\n",
                           file = sys.stderr)
                    errs    = 1
                    errors += 1
                    continue

                cc_file = Configuration.make_relative (file_path,
                                                       cfg_path,
                                                       False)

                # -------------------------------------
                # Add the user include paths, -I <path>
                # -------------------------------------
                incs = ""
                if source.includes:
                    inc_errs, incs = Configuration.expand_incs (source.includes,
                                                                cmp_name,
                                                                fmt_map,
                                                                cfg_path,
                                                                file_path)
                    errors += inc_errs
                    errs   += inc_errs

                # ------------------------------------------------
                # Add the internal build/include paths, -I <path>
                # Only add to the first bench file.
                # ------------------------------------------------
                if first and label == 'tb' :
                    inc_bld_rel = Configuration.make_relative (inc_root,
                                                               cfg_path,
                                                               False)
                    incs += " -I " + inc_bld_rel


                # -------------------------------------------------
                # Add the defines, i.e. -D <Name>, -D <Name=Value>
                # Plus the hlsBs supplied compile-time includes
                # to help with command line parsing and environment
                # variable expansion
                # -------------------------------------------------
                defines = ()
                if source.defines :

                    # Convert defines to a tuple
                    if isinstance (source.defines, list):
                        defines = tuple (source.defines)

                    elif isinstance (source.defines, tuple) :
                        defines = source.defines

                    else :
                        defines = (source.defines,)

                # -----------------------------------------------------
                if defines :
                    def_errs, defs = Configuration.expand_defs (defines,
                                                                cfg_name,
                                                                file_path,
                                                                fmt_map,
                                                                import_file)
                    errors += def_errs
                    errs   += def_errs


                # ------------------------------------------------------------
                # Skip writing anything to the output file if there are errors
                # ------------------------------------------------------------
                if errs:
                    continue

                # --------------------------------------------------------------
                # Construct the cflags text strings for the includes and defines
                # --------------------------------------------------------------
                cflags = None
                if incs or defs:
                    cflags = cc_file + ','

                    if incs: cflags += incs
                    if defs: cflags += defs

                # -----------------------------------------
                # Bizarrely must write the subsequent files
                # with a different method than the first
                # -----------------------------------------
                if first:
                    cfg_file.set_value (section = 'hls',
                                        key     = key_file,
                                        value   = cc_file)
                    if cflags:
                        cfg_file.set_value (section = 'hls',
                                            key     = key_cflags,
                                            value   = cflags)
                    first = False
                else:
                    cfg_file.add_values (section = 'hls',
                                         key     =  key_file,
                                         values  = [cc_file])
                    if cflags:
                        cfg_file.add_values(section = 'hls',
                                            key     =  key_cflags,
                                            values  = [cflags])

        return errors
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def add_sources(self,
                    build,
                    cfg_file,
                    cfg_name,
                    cmp_name,
                    workspace,
                    fmt_map,
                    inc_root,
                    import_file):

        errs = 0

        cfg_file.set_value (section = 'hls', key = 'syn.top', value = self.top)

        cfg_path = os.path.realpath (os.path.split (cfg_file.path)[0])

        # --------------
        # Test Bed Files
        # --------------
        tbs = build.tb
        errs += self._add_sources (cfg_file,
                                   cfg_name,
                                   cmp_name,
                                   workspace,
                                   fmt_map,
                                   cfg_path,
                                   tbs,
                                  'tb',
                                   inc_root,
                                   import_file)

        # ---------------
        # Synthesis Files
        # ---------------
        syns = build.syn
        errs += self._add_sources (cfg_file,
                                   cfg_name,
                                   cmp_name,
                                   workspace,
                                   fmt_map,
                                   cfg_path,
                                   syns,
                                  'syn',
                                   inc_root,
                                   import_file)

        # -------------------
        # Abort if any errors
        # -------------------
        if errs:
            sys.exit(-1)

        # ------------
        # Linker flags
        # ------------
        if self.ldflags:
            key = 'tb.ldflags' if Version.version == 2023.2 else 'csim.ldflags'
            cfg_file.set_value (section = 'hls',
                                key     =  key,
                                value   = self.ldflags)

        # -----------
        # Argv values
        # -----------
        if self.sim_argv:
            cfg_file.set_value (section = 'hls',
                                key     = 'sim.argv',
                                value   =  self.sim_argv)

        if self.csim_argv:
            cfg_file.set_value (section = 'hls',
                                key     = 'csim.argv',
                                value   =  self.csim_argv)

        if self.cosim_argv:
            cfg_file.set_value (section = 'hls',
                                key     = 'cosim.argv',
                                value   =  self.cosim_argv)

        return
    # --------------------------------------------------------------------------

# ------------------------------------------------------------------------------
