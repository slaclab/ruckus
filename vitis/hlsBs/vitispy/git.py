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
import configparser

from   pathlib   import Path
from   types     import SimpleNamespace


from   vitispy.directory import Directory
from   vitispy.files     import find_dir_upwards
from   vitispy.sgrseq    import SgrSeq
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
class GitInfo:

    # ------------------------------------------------------------------------
    def __init__ (self, cmd, root, prefix, url = None, path = None) :

        if path is None:
            path     = root
            redirect = False
        else:
            redirect = True

        with subprocess.Popen(cmd,
                              cwd     = root,
                              stdout  = subprocess.PIPE,
                              stderr  = subprocess.PIPE,
                              text    = True,
                              bufsize =1) as process:

            for line in process.stdout:
                line = line.strip()
                info = eval(line)

                repo = info['Repo']
                if repo:
                    self.valid      = True
                    self.path       = path
                    self.redirect   = redirect
                    self.repo       = info['Repo']
                    self.tag        = info['Tag']
                    self.dirty      = info['Dirty']
                    self.branch     = info['Branch']
                    self.hash_long  = info['HashLong']
                    self.hash_short = info['HashShort']
                    self.hash_msg   = info['HashMsg']
                else:
                    self.fill_no_git ()
                    break

            process.wait()


        # ----------------------------------------------
        # Find the url, this not necessary on submodules
        # The url has already been found by other means
        # ----------------------------------------------
        if self.valid and url is None:
            config_path = os.path.join (root, '.git', 'config')
            config      = configparser.ConfigParser ()
            config.read(config_path)

            for section in config.sections():
                # Section headers look like: remote "origin"
                if section.startswith('remote "') and section.endswith('"'):
                    durl = dict (config[section])
                    url  = durl.get ('url')

        self.url = url

        self.fill_ns ()

        self.map = {prefix : self.ns}

        return
    # -----------------------------------------------------------------------

    # -----------------------------------------------------------------------
    def find_submodules (self, cmd, root) :

        self.submodules = self.parse_gitmodules (root)

        modules = {}
        for key, submodule in self.submodules.items():

            path     = submodule['module_path']
            redirect = submodule['redirect']
            url      = submodule['url']
            xpath    = None if not redirect else path
            prefix   = os.path.basename (path)
            git_path = os.path.join (path, '.git')

            # -------------------
            # Check for existence
            # -------------------
            if not os.path.exists (git_path) :
                WARNING = SgrSeq.magenta + "WARNING" + SgrSeq.nrm
                prefix_ = SgrSeq.italic  + prefix    + SgrSeq.nrm
                path_   = SgrSeq.italic  + path      + SgrSeq.nrm

                print (f"\n"
                       f"{WARNING}: {prefix_} submodule at\n"
                       f"         {path_}\n"
                        "         is not a proper git repo.\n"
                        "         Perhaps it is vestigial or was never checked out.\n\n",
                       file = sys.stderr)

                continue

            # ---------------------------------------------------------
            # .git exists
            # It may be a directory or a file, but GitInfo handles this
            # ---------------------------------------------------------
            modules[prefix] = GitInfo (cmd, path, prefix, url, xpath)

        return modules
    # -----------------------------------------------------------------------

    # -----------------------------------------------------------------------
    def find_git_root (parent) :
        git_root = find_dir_upwards ('.git', parent)
        return git_root
    # -----------------------------------------------------------------------

    # -----------------------------------------------------------------------
    def find_modules (self, parent, cmd):

        repo_path = find_dir_upwards ('.git', parent)
        if not repo_path:
            return None

        modules_dir = Path(repo_path) / 'modules'

        if not modules_dir.exists():
            return {}

        # A valid git module directory always contains a 'config' file.
        # Filtering by 'config' avoids listing internal git folders like
        # 'refs' or 'objects'.
        modules = [
            p.parent
            for p in modules_dir.rglob("config")
            if p.is_file()
        ]

        modules_dict = {}
        for module in modules:
            prefix = module.name
            modules_dict[prefix] = GitInfo (cmd, module, prefix, None, None)

        return modules_dict
    # -----------------------------------------------------------------------

    # -----------------------------------------------------------------------
    def fill_no_git (self) :
        self.valid      =  False
        self.url        =  None
        self.path       =  None
        self.redirect   =  False
        self.repo       = "None"
        self.tag        = "None"
        self.dirty      =  True
        self.branch     = "None"
        self.hash_long  = "None"
        self.hash_short = "None"
        self.hash_msg   = "None"
        return
    # -----------------------------------------------------------------------

    # -----------------------------------------------------------------------
    def fill_ns (self) :

        self.ns  = SimpleNamespace (repo       = self.repo,
                                    url        = self.url,
                                    path       = self.path,
                                    tag        = self.tag,
                                    dirty      = self.dirty,
                                    branch     = self.branch,
                                    hash_long  = self.hash_long,
                                    hash_short = self.hash_short,
                                    hash_msg   = self.hash_msg)
        return
    # -----------------------------------------------------------------------

    # -----------------------------------------------------------------------
    @staticmethod
    def parse_gitmodules(root):

        gitmodules = os.path.join (root, '.gitmodules')
        if not os.path.isfile (gitmodules) :
            return None

        config = configparser.ConfigParser()
        config.read(gitmodules)

        submodules = {}
        for section in config.sections():
            # Section headers look like: submodule "my-sub"
            if section.startswith('submodule "') and section.endswith('"'):
                dmodule = dict(config[section])
                path = dmodule.get('path')

                if path:
                    redirect = False
                    name        = section[len('submodule "') : -1]
                    module_name = os.path.basename (name)
                    alt_path    = os.getenv ('HLSBS_SUBMODULE_'
                                             + module_name.upper())
                    mod_path    = os.path.realpath (os.path.join (root,
                                                       dmodule['path']))

                    # If have and alternate path to the repo, use and not it
                    if alt_path:
                        alt_path = os.path.realpath (alt_path)
                        mod_path = alt_path
                        redirect = True

                    dmodule['module_path'] = mod_path
                    dmodule['redirect'] = redirect
                    submodules[name] = dmodule

        return submodules
    # -----------------------------------------------------------------------

    # -----------------------------------------------------------------------
    def __repr__ (self) :
        s =  (f"Git.repo     = {self.repo}"
              f" .branch     = {self.branch}"
              f" .hash_short = {self.hash_short}"
              f" .hash_long  = {self.hash_long}"
              f" .hash_msg   = {self.hash_msg}")
        return s
    # -----------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def print(self, name, printer, pad: int, verbose):
        if self.repo is None:
            return

        dirty_msg = "Dirty" if self.dirty else "Clean"
        pml       = pad - len(name)
        printer.line (f"{name}{' '*pml}.repo", self.repo)

        if self.url:
            printer.line (f"{' '*pad}.url", self.url)

        if self.path :
            sep = '*' if self.redirect else ':'
            printer.line (f"{' '*pad}.path", self.path, sep)

        printer.line (f"{' '*pad}.branch", self.branch)

        if not self.dirty:
            printer.line (f"{' '*pad}.hash", self.hash_short)
            printer.line (f"{' '*pad}.tag", self.tag)
        else:
            printer.line (f"{' '*pad}.dirty", dirty_msg)

        return
    # --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# END: Product.GitInfo
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# GIT
# --------------------------------------------------------------------------
class Git (GitInfo) :

    # --------------------------------------------------------------------------
    def __init__ (self, project_root):

        self.repo  = None
        self.valid = False

        script = os.path.join (Directory.sh, 'git.sh')
        cmd = ['sh', script]

        git_path = find_dir_upwards ('.git', project_root)
        if git_path is None or not os.path.isdir (git_path) :
            self.fill_no_git ()
            self.fill_ns     ()
            return

        root = os.path.dirname (git_path)

        super ().__init__ (cmd, root, 'git', None, None)

        self.modules = self.find_submodules (cmd, root)
        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def print(self, printer, pad: int, verbose):
        super().print ('git', printer, pad, verbose)

        for key, val in self.modules.items() :
            val.print (key, printer, pad, verbose)

        return
    # --------------------------------------------------------------------------

    # --------------------------------------------------------------------------
    def __repr__ (self) :
        s = super ().__repr__ ()
        for key, val in self.modules.items() :
            s += '\n' + val.__repr__ ()

        return s
    # --------------------------------------------------------------------------

# ------------------------------------------------------------------------------
