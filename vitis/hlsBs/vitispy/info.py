# ----------------------------------------------------------------------------
# This file is part of the 'SLAC Firmware Standard Library'. It is subject to
# the license terms in the LICENSE.txt file found in the top-level directory
# of this distribution and at:
#    https://confluence.slac.stanford.edu/display/ppareg/LICENSE.html.
# No part of the 'SLAC Firmware Standard Library', including this file, may be
# copied, modified, propagated, or distributed except according to the terms
# contained in the LICENSE.txt file.
# ----------------------------------------------------------------------------

from   datetime import datetime
import subprocess

# ----------------------------------------------------------------------------
class Info:

    # ------------------------------------------------------------------------
    def __init__ (self, repo_path = None, commit_hash = None):

        self.version = 'v1.0.1'
        self.get_commit_info (commit_hash, repo_path)

        return
    # ------------------------------------------------------------------------


    # ------------------------------------------------------------------------
    def __repr__ (self):

        text = (f"HlsBs version = {self.version} author = {self.author} vendor = {self.vendor}"
                f" author = {self.author} email = {self.email} timestamp = {self.timestamp}"
                f" commit_time = {self.commit_time}")
        return text
    # ------------------------------------------------------------------------


    # ----------------------------------------------------------------------------
    def get_commit_info(self, commit_hash="HEAD", repo_path="."):

        if commit_hash is None:
            commit_hash = "HEAD"

        if repo_path is None:
            repo_path = '.'

        # %an = author name, %ae = author email, %at = author timestamp (Unix epoch)
        cmd = ["git", "log", "-1", "--format=%an|%ae|%at", commit_hash]

        result = subprocess.run(cmd,
                                cwd            = repo_path,
                                capture_output = True,
                                text           = True,
                                check          = True)

        author_name, author_email, timestamp = result.stdout.strip().split("|")
        commit_time = datetime.fromtimestamp(int(timestamp))

        self.author      = author_name
        self.email       = author_email
        self.timestamp   = timestamp
        self.commit_time = commit_time

        return
# ----------------------------------------------------------------------------
