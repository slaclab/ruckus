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
import argparse

sys.path.append (os.path.dirname (os.path.dirname (__file__)))

from   info    import Info
from   manpage import display_manpage
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def main ():

    def _is_help_arg (a):
        return a == '-h' or (a.startswith ('--') and len (a) >= 3 and '--help'.startswith (a))

    if any (_is_help_arg (a) for a in sys.argv[1:]):
        display_manpage (__file__)
        return 0

    parser = argparse.ArgumentParser (add_help              = False,
                                      fromfile_prefix_chars = '@')

    parser.add_argument ('-h', '--help',
                         help    = ' Show custom help',
                         action  = 'store_true',
                         default =  False)

    parser.add_argument ('repo_path',
                         help    = "The repository",
                         action  = 'store',
                         nargs   = '?',
                         default = './')

    parser.add_argument ('-p', '--print',
                         help    = ' Print the hlsBs information',
                         action  = 'store_true',
                         default =  False)

    parser.add_argument ('-v', '--version',
                         help    = ' Report the version',
                         action  = 'store_true',
                         default =  False)

    parser.add_argument ('--hash-code',
                         help    = ' The target hash code',
                         default = None)


    args = parser.parse_args ()

    info = Info (args.repo_path, args.hash_code)
    if args.print:
        print_info (info)
        return 0

    if args.version:
        print (f"{info.version}")
        return 0

    return -1
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
def print_info (info):

    print ("\n"
           f"HlsBs.version    : {info.version}\n"
           f"     .author     : {info.author}\n"
           f"     .email      : {info.email}\n"
           f"     .timestamp  : {info.timestamp}\n"
           f"     .commit     : {info.commit_time}\n")

    return 0
# ----------------------------------------------------------------------------


# ----------------------------------------------------------------------------
if __name__ == "__main__" :

    status = main ()
    sys.exit (status)

# ----------------------------------------------------------------------------
