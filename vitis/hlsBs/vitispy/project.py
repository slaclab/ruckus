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

from   types       import SimpleNamespace
from   datetime    import datetime
from   dataclasses import dataclass


from   vitispy.importfile import ImportFile
from   vitispy.version    import Version
from   vitispy.info       import Info
from   vitispy.sgrseq     import SgrSeq
from   vitispy.git        import Git
# ----------------------------------------------------------------------------


# ------------------------------------------------------------------------------
# The project definition
# ------------------------------------------------------------------------------
class Project:

    from vitispy.product import Product
    from vitispy.git     import Git

    # --------------------------------------------------------------------------
    # Project Ip parameterization
    # --------------------------------------------------------------------------
    class Ip:
        # ----------------------------------------------------------------------
        def __init__ (self,
                      family     = None,
                      dcp_rename = None,

                      # Output file specifications
                      ip_dir     = None,

                      # IP/Zip FPGA augmentation
                      zip_file   = None,

                      # DCP rename
                      dcp_file   = None,
                      dgn_dir    = None,
                      jou_file   = None,
                      log_file   = None):


            self.family     = family
            self.dcp_rename = dcp_rename if dcp_rename else '{cmp.name}'

            self.dir        = ip_dir
            self.zip_file   = zip_file

            self.dcp_file   = dcp_file
            self.dgn_dir    = dgn_dir
            self.jou_file   = jou_file if jou_file else '{dcp.name}'
            self.log_file   = log_file if log_file else '{dcp.name}'
            return
        # ----------------------------------------------------------------------

        # ----------------------------------------------------------------------
        def set_dir (self, products_root):

            if not self.dir:
                self.dir = os.path.join( products_root,
                                         'ip',
                                         '{vitis.version}')
        # ----------------------------------------------------------------------

        # ----------------------------------------------------------------------
        @staticmethod
        def add_arguments(parser):
            parser.add_argument ('--ip-root',
                                 help    = 'IP output file',
                                 dest    = 'ip_dir')

            parser.add_argument ('--ip-zip_file',
                                 help    = 'IP zip file name',
                                 dest    = 'ip_zip_file')

            parser.add_argument ('--ip-family',
                                 help    = 'List of FPGA families to allow',
                                 dest    = 'ip_family')

            parser.add_argument ('--ip-dcp_file',
                                 help    = 'IP dcp file name',
                                 dest    = 'ip_dcp_file')

            parser.add_argument ('--ip-dgn_dir',
                                 help    = 'Directory for the .jou, log files',
                                 dest    = 'ip_dgn_dir')

            parser.add_argument ('--ip-dcp_journal_file',
                                 help    = 'IP dcp journal file name',
                                 nargs   = '?',
                                 const   = '__default__',
                                 dest    = 'ip_dcp_jou_file',
                                 default = None)

            parser.add_argument ('--ip-dcp_log_file',
                                 help    = 'IP dcp log file name',
                                 nargs   =  '?',
                                 const   = '_-default__',
                                 dest    = 'ip_dcp_log_file',
                                 default =  None)

            return
        # ----------------------------------------------------------------------

        # ----------------------------------------------------------------------
        def replace (self, args):
            if (hasattr (args, 'ip_dir')          and
                         args.ip_dir):
                self.dir = args.ip_dir

            if (hasattr (args, 'ip_zip_file')     and
                         args.ip_zip_file):
                self.name = args.ip_zip_file

            if (hasattr (args, 'ip_family')       and
                         args.ip_family):
                self.family = args.ip_family

            if (hasattr (args, 'ip_dcp_file')     and
                         args.ip_dcp_file):
                self.dcp_file = args.ip_dcp_file

            if (hasattr (args, 'ip_dgn_dir')      and
                         args.ip_dgn_dir):
                self.dcp_dgn_dir = args.ip_dgn_dir

            if (hasattr (args, 'ip_dcp_jou_file') and
                         args.ip_dcp_jou_file):
                self.jou_file = args.ip_dcp_jou_file

            if (hasattr (args, 'ip_dcp_log_file') and
                         args.ip_dcp_log_file):
                self.log_file = args.ip_dcp_log_file

            return
        # ----------------------------------------------------------------------

    # --------------------------------------------------------------------------
    # END: Product.Ip
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    class Print:
        # ----------------------------------------------------------------------
        def __init__ (self, target_label, com_print, cfg_print):
            self.target_label = target_label
            self.com_print    = com_print
            self.cfg_print    = cfg_print
            return
        # ----------------------------------------------------------------------

    # --------------------------------------------------------------------------
    # END Product.Print
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def include (self, import_file):
        m = ImportFile (import_file)
        m.add  ()
        m.load ()
        return m

    # --------------------------------------------------------------------------
    # Include file for processing
    # --------------------------------------------------------------------------
    def import_module (self, import_file):
        m = ImportFile   (import_file)
        self.modules.append (m)
        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def __init__(self,
                 in_needs,
                 project_files,
                 package_root,
                 project_root,
                 products_root,
                 build_root,
                 workspace,
                 cfg_root,
                 ip_root):  # Project

        self.package_root   = package_root
        self.root           = project_root
        self.products_root  = products_root
        self.build_root     = build_root
        self.workspace      = workspace
        self.cfg_root       = cfg_root
        self.ip_root        = ip_root

        self.error          = 0
        self.fpgas          = []
        self.package        = None
        self.vivado         = None
        self.verbose        = False
        self.prj_files      = []
        self.target_opt     = 'targets'
        self.version        = Version

        self.configurations = None
        self.spc_print      = None
        self.target_label   = None
        self.git            = None

        needs = in_needs

        # If have the project_root specified
        if self.root:
            needs    &= ~Project.Need.Root
            self.root = os.path.expandvars (self.root)
            if not os.path.isdir (self.root) :
                self.error = Project.Need.Root
                return

        # If need the workspace
        if needs & Project.Need.Workspace:
            if self.workspace:
                needs &= ~Project.Need.Workspace
            elif self.build_root is None:
                needs |= Project.Need.Build_Root
                needs |= Project.Need.Package_Root

        # If need cfg root
        if needs & Project.Need.Cfg_Root:
            if self.cfg_root:
                needs &= ~Project.Need.Cfg_Root
            if self.build_root is None:
                needs |= Project.Need.Build_Root

        # If need ip root
        if needs & Project.Need.Ip_Root:
            if self.ip_root:
                needs &= ~Project.Need.Ip_Root
            if self.products_root is None:
                needs |= Project.Need.Products_Root

        if needs & Project.Need.Build_Root:
            if self.build_root:
                needs &= ~Project.Need.Build_Root
            elif self.products_root is None:
                needs |= Project.Need.Products_Root

        # If need the products root
        if needs & Project.Need.Products_Root:
            if self.products_root:
                needs &= ~Project.Need.Products_Root
            elif self.root is None:
                needs |= Project.Need.Root

        # If need the package_root
        if needs & Project.Need.Package_Root:

            if self.package_root:
                needs &= ~Project.Need.Package_Root

                if not os.path.isdir (self.package_root) :
                    self.error = Project.Need.Package_Root

                # By definition, the git repo is in the package root or above
                self.git = Git (self.package_root)


        self.has_project_file = False

        if project_files and needs:

            files = []
            if isinstance (project_files, list):
                files = project_files
            else:
                files = [project_files]

            self.modules = []
            for fp in files:
                abs_file = os.path.abspath (fp)
                if abs_file != fp:
                    print (
                        "\n"
                        f"{'*'*78}\n"
                        f"WARNING* The project file <{fp}>\n"
                        "       * is specified as a relative path.\n"
                        "       * This is discouraged.\n"
                        "       * It makes the command directory dependent leading to mysterious behavior.\n"
                        f"{'*'*78}\n")

                self.prj_files.append (abs_file)
                self.import_module    (abs_file)

                for module in self.modules:
                    module.add ()

                for module in self.modules:
                    module.load ()

            # --------------------------------
            # Get the bare minimum information
            # ------------------------------------
            module = self.modules[0].module
            self.has_project_file = True

            # Project Root
            if needs & Project.Need.Root:
                if hasattr (module, 'get_project_root'):
                    self.root = module.get_project_root (self)

                # If have got a root, expand it
                if self.root:
                    self.root = os.path.expandvars (self.root)

                # Else default to the root directory of the project files
                else:
                    self.root = os.path.split (
                        os.path.split (self.prj_files[0])[0])[0]

            # Make the package_root available
            if needs & Project.Need.Package_Root:
                if hasattr (module, 'get_package_root'):
                    self.package_root = module.get_package_root (self)

                    if self.package_root:
                        self.package_root = os.path.expandvars (self.package_root)

                    if not self.package_root or not os.path.isdir (self.package_root) :
                        self.error = Project.Need.Package_Root
                        return

                    # By definition the git repo is in above the package_root
                    self.git = Git (self.package_root)

            # Project Products
            if needs & Project.Need.Products_Root:
                if hasattr (module, 'get_products_root'):
                    self.products_root = module.get_products_root (self)
                    if self.products_root:
                        self.products_root = os.path.expandvars (
                                             self.products_root)

                if self.products_root is None:
                    self.products_root = os.path.join (self.root, 'products')

                needs &= ~Project.Need.Products_Root

            # Project Build
            if needs & Project.Need.Build_Root:
                if hasattr (module, 'get_build_root'):
                    self.build_root = module.get_build_root (self)
                    if self.build_root:
                        self.build_root = os.path.expandvars (self.build_root)

                if self.build_root is None:
                    self.build_root = os.path.join (self.products_root, 'build')

                needs &= ~Project.Need.Build_Root

            # Project Cfg_Root
            if needs & Project.Need.Cfg_Root:
                if hasattr(module, 'get_cfg_root'):
                    self.cfg_root = module.get_cfg_root (self)
                    if self.cfg_root:
                        self.cfg_root = os.path.expandvars (self.cfg_root)

            # Project Workspace
            if needs & Project.Need.Workspace:
                if hasattr (module, 'get_workspace'):
                    self.workspace = module.get_workspace (self)
                if self.workspace:
                    self.workspace = os.path.expandvars (self.workspace)

            # Project Ip_Root
            if needs & Project.Need.Ip_Root:
                if hasattr (module, 'get_ip_root'):
                    self.cfg_root = module.get_ip_root (self)
                if self.ip_root:
                    self.ip_root = os.path.expandvars (self.ip_root)

        # ----------------------------------------------------------------------

        if needs & Project.Need.Package_Root:
            self.get_package_root ()
            if self.package_root is None or not os.path.isdir (self.package_root) :
                self.error = Project.Need.Package_Root
                return

            self.git = Git (self.package_root)

        if needs & Project.Need.Products_Root:
            if self.products_root is None:
                if self.root is None:
                    self.error = Project.Need.Products_Root
                    return

                self.products_root = os.path.join (self.root, 'products')

            self.products_root = os.path.expandvars (self.products_root)

        if needs & Project.Need.Build_Root:
            if self.build_root is None:
                if self.products_root is None:
                    self.error = Project.Need.Build_Root
                    return
                self.build_root = os.path.join (self.products_root, 'build')

        if needs & Project.Need.Workspace:
            if self.workspace is None:
                if self.build_root is None:
                    self.error = Project.Need.Build_Root
                    return

                self.workspace = os.path.join (self.build_root,
                                               'ws',
                                               '{vitis.version}')

        if needs & Project.Need.Cfg_Root:
            if self.cfg_root is None:
                if self.build_root is None:
                    self.error = Project.Need.Cfg_Root
                    return

                self.cfg_root = os.path.join (self.build_root,
                                              'cfg',
                                              '{vitis.version}')

        if needs & Project.Need.Ip_Root:
            if self.ip_root is None:
                if self.build_root is None:
                    self.error = Project.Need.Ip_Root
                    return

                self.ip_root = os.path.join (self.build_root,
                                             'ip',
                                             '{vitis.version}')

        # ---------------------------------------------------
        # Add any unresolved vitis version or git information
        # Convert all to absolute paths
        # ---------------------------------------------------
        if self.git.valid:
            self.global_map = { 'vitis' : SimpleNamespace (version = Version.version),
                                'git'   : self.git.ns }
        else:
            self.global_map = { 'vitis' : SimpleNamespace (version = Version.version)}

        self.package_root  = os.path.realpath (self.package_root)
        self.products_root = self.resolve (self.products_root)
        self.build_root    = self.resolve (self.build_root, self.products_root)
        self.workspace     = self.resolve (self.workspace,  self.build_root)
        self.cfg_root      = self.resolve (self.cfg_root,   self.build_root)
        self.ip_root       = self.resolve (self.ip_root,    self.products_root)
        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def get_package_root (self) :

        if not self.package_root:

            if self.root:

                # Try to going upwards to find .git repo
                git_root = Git.find_git_root (self.root)
                if git_root:
                    self.package_root = os.path.dirname (git_root)
                else:
                    self.package_root = self.root

        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def resolve (self, file_path, base=None) :

        if file_path:
            # ------------------------------------------------------
            # If not an absolute path, use base to complete the path
            # ------------------------------------------------------
            if base and not os.path.isabs (file_path) :
                file_path = os.path.join (base, file_path)

            file_path = os.path.expandvars   (file_path)
            file_path = file_path.format_map (self.global_map)
            file_path = os.path.realpath     (file_path)

        return file_path
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def report (self, needs):

        ERROR = SgrSeq.red + "ERROR" + SgrSeq.nrm

        if needs & Project.Need.Root:
            print ("\n"
                  f"{ERROR}: Project root does not exist\n\n"
                   f"       {self.root}\n",
                  file = sys.stderr)
            return self.error

        if needs & Project.Need.Package_Root:
            print ("\n"
                  f"{ERROR}: Package root does not exist\n\n"
                   f"       {self.package_root}\n",
                  file = sys.stderr)
            return self.error

        if needs & Project.Need.Workspace:
            print ("\n"
                f"{ERROR}: Could not determine workspace directory, one of\n"
                 "       --project-root, --products-root, --workspace must be specified",
                file = sys.stderr)
            return self.error

        elif needs & Project.Need.Products_Root:
            print ("\n"
                f"{ERROR}: Could not determine products directory, one of\n"
                "       --project-root, --products-root must be specified",
                file = sys.stderr)
            return self.error

        return 0
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def get_products (self):

        if not self.git:
            self.git = Git (os.path.expandvars(self.root))

        products = self.modules[0].module.get_products (self)

        if not isinstance (products, list):
            products = [products]

        self.products = products

        return products
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def get_ip (self):

        if hasattr   (self.modules[0].module, 'get_ip'):
            self.ip = self.modules[0].module.get_ip
        else:
            self.ip = None

        return self.ip
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def get_dcp (self):
        self.dcp = self.modules[0].module.get_dcp(self)
        return self.dcp
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def replace(self, args):

        # Check if args override project settings
        if (hasattr(args, 'verbose') and
                (args.verbose is not None)):
            self.verbose = args.verbose

        if (hasattr(args, 'configurations') and
                (args.configurations is not None)):
            self.configurations = args.configurations

        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @staticmethod
    def add_arguments (parser, add_no_project = True):      # Project

        parser.add_argument ('--project',
                             help = 'Project definition file')

        if add_no_project:
            parser.add_argument ('--no-project',
                                 help    = 'Disables the use of a project file',
                                 action  = 'store_true',
                                 default =  False)

        parser.add_argument ('--package-root',
                             help = 'Package root directory, likely the git repository directory')

        parser.add_argument ('--project-root',
                             help = 'Project root directory')

        parser.add_argument ('--products-root',
                             dest = 'products_root',
                             help = 'Products root directory')

        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def print_prj_files (self, printer, pad, verbose):

        field = '.File'

        if verbose and len (self.prj_files) > 1:
            field += 's'

        project_file = self.prj_files[0] if self.prj_files else "-- No Project File --"
        printer.prefixed_line ('', field, project_file)

        if self.prj_files and verbose:
            for f in self.prj_files[1:]:
                printer.line ('', f)
        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def add (self, cfg_file):        # Project
        self.package.add (cfg_file)
        self.vivado.add  (cfg_file)
        return

    products: Product = None
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def print_project (self, printer, verbose):


        printer.line ("Vitis Version", Version.version)

        if self.git.valid:
            HlsBsInfo = Info (self.package_root)
            printer.line ("HlsBs Version", HlsBsInfo.version)

        formatted_time = datetime.now ().strftime ("%Y%m%d%H%M%S")
        printer.line ("Build time", formatted_time)

        if verbose and self.package_root:
            printer.line ("Package.Root", self.package_root)

        pad = len ("Project")
        if self.root:
            printer.line ("Project.Root", self.root)

        self.print_prj_files (printer, pad, verbose)

        if not verbose:
            return

        if self.git.valid:
            print()
            self.git.print (printer, pad, verbose)

        need_lf = False
        if self.package:
            self.package.print (printer)
            need_lf = True
        if self.vivado:
            self.vivado .print (printer)
            need_lf = True

        if need_lf:
            print ()

        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    @dataclass
    class Need:
        #                         Default
        Root:          int = 1    # ../project_file
        Package_Root:  int = 2    # project_root
        Products_Root: int = 4    # project_root/products
        Ip_Root:       int = 8    # project_root/products/ip
        Build_Root:    int = 16   # project_root/products/build
        Workspace:     int = 32   # project_root/products/build/ws
        Cfg_Root:      int = 64   # project_root/products/build/cfg
    # --------------------------------------------------------------------------

# ------------------------------------------------------------------------------
