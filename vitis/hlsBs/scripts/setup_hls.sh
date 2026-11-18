## ----------------------------------------------------------------------------
## This file is part of the 'SLAC Firmware Standard Library'. It is subject to
## the license terms in the LICENSE.txt file found in the top-level directory
## of this distribution and at:
##    https://confluence.slac.stanford.edu/display/ppareg/LICENSE.html.
## No part of the 'SLAC Firmware Standard Library', including this file, may be
## copied, modified, propagated, or distributed except according to the terms
## contained in the LICENSE.txt file.
## ----------------------------------------------------------------------------


# -----------------------------------------------------------------------------
# History
#       Date  Who  What
# ----------  ---  ------------------------------------------------------------
# 2026.08.12  jjr  Correct error in hlsVer/hlsVersion when no Vitis version has
#                  been provided either explicitly on the command line or by
#                  the user directly sourcing the native Vitis settings64.sh
#                  file.
# 2026.08.12  jjr  Optimized the search for the settings64.sh file in hlsVer
# -----------------------------------------------------------------------------

function setup {

    local called

    ### --------------------------------
    ### Get the full path of this script
    ### --------------------------------
    called=${BASH_SOURCE[0]}

    ### ------------------------------
    ### Make sure the file was sourced
    ### ------------------------------
    if [ $called != $0 ]; then

        local script_fn

        ### ---------------------------------------
        ### Correctly called by sourcing the script
        ### Get the absolute path to the script
        ### ---------------------------------------
        if [ `uname` == Linux ];
        then
            script_fn=`readlink -fn $called`
        else
            script_fn=`perl -e "use Cwd 'abs_path'; print abs_path('$called')"`;
        fi

    else

        ### ---------------------------------------------------
        ### Incorrectly called by directly executing the script
        ### ---------------------------------------------------
        echo "Error: This file must be sourced"
        return -1

    fi

    local script_dir=`dirname $script_fn`
    export HLSBS_ROOT=`dirname $script_dir`

    ### -----------------------------------------------------------------
    ### Make `vitispy` importable as a normal package. The Vitis-internal
    ### paths still arrive via HLSBS_PYPATHS + add_vitis_paths() at
    ### script start-up; this just covers the package itself.
    ### -----------------------------------------------------------------
    ####export PYTHONPATH="${HLSBS_ROOT}${PYTHONPATH:+:${PYTHONPATH}}"
}

setup
unset setup

# ------------------------------------------------------------------------------
function hlsCheck ()
{
    if [[ -z "${HLSBS_XILINX_VERSION}" ]] ; then
        echo -e \
          "\nERROR: HLS project has not been setup\n"\
             "      Try\n"\
             "          $ hlsVersion <vitis_version>\n"\
             "      ..or..\n"\
             "          $ hlsVer <vitis_version>\n"\
             "          $ hlsVersion\n"

        return -1 ; exit
    fi

    # ---------------------------------------
    # Ensure the vitis command has been setup
    # ---------------------------------------
    if [[ -z `which vitis` ]]; then
        echo -e \
          "\nERROR: vitis command was not found\n"\
             "      This likely because the HLS vitis setup has not been done\n"\
             "      Try\n"\
             "          $ hlsVersion <vitis_version>\n"
        return -1 ; exit

    fi

    return 0
}
# ------------------------------------------------------------------------------



# ------------------------------------------------------------------------------
function hlsVer ()
{
    if [[ "$1" == @(-h|--h|--he|--hel|--help) ]]; then
        man hlsVer
        return
    fi

    local version=$1

    if [[ -z "${HLSBS_XILINX_SETUP}" ]] ; then
        echo -e \
          '\n'\
          'ERROR: HLSBS_XILINX_SETUP is not set\n'\
          '       For example\n'\
          '       $ export HLSBS_XILINX_SETUP=${XILINX_INSTALL_DIR}/{version}\n'

        return -1
    fi

    eval local ypath=\"${HLSBS_XILINX_SETUP}/Vitis\"
    local settings64=''

    # --------------------------------------------------------------------------
    # Optimize the find based on the fact that the settings64.sh file is in the
    # first or second level of the directory tree
    # --------------------------------------------------------------------------
    if [[ -f "${ypath}/settings64.sh" ]]; then
        # Found in the top level
        settings64=${ypath}/settings64.sh
    else
        # Try the next level
        settings64=$(find $ypath -name settings64.sh -mindepth 2 -maxdepth 2 -print -quit 2>/dev/null)
        # Last attempt at finding it anywhere
        if [[ -z  "${settings64}" ]] ; then
            settings64=$(find $ypath -name settings64.sh  -mindepth 3 -print -quit 2>/dev/null)
        fi

        # Check if found
        if [[ -z "${settings64}" ]] ; then
            echo "ERROR:  Unable to find settings64.sh in path ${ypath}"
            return -1
        fi
    fi

    echo   Setting Xilinx to version = ${version}
    source ${settings64}
    export HLSBS_XILINX_VERSION=${version}
    return 0
}
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
function hlsPrj ()
{
    local s=''

    if [[ -n "${HLSBS_PF}"  ]] ; then
        IFS=':' read -ra arr <<< "${HLSBS_PF}"
        local tarr=("${arr[@]/#/@}")
        s+=${tarr[@]}
    fi

    if [[ -n "${HLSBS_PROJECT}"       ]]; then
        s+=' --project='${HLSBS_PROJECT}
    fi

    if [[ -n "${HLSBS_PACKAGE_ROOT}"  ]]; then
        s+=' --package-root='${HLSBS_PACKAGE_ROOT}
    fi

    if [[ -n "${HLSBS_PROJECT_ROOT}"  ]]; then
        s+=' --project-root='${HLSBS_PROJECT_ROOT}
    fi

    if [[ -n "${HLSBS_PRODUCTS_ROOT}" ]]; then
        s+=' --products-root='${HLSBS_PRODUCTS_ROOT}
    fi

    if [[ -n "${HLSBS_BUILD_ROOT}"   ]];  then
        s+=' --build-root='${HLSBS_BUILD_ROOT}
    fi

    if [[ -n "${HLSBS_WORKSPACE}"    ]] ; then
        s+=' --workspace='${HLSBS_WORKSPACE}
    fi

    echo ${s}
}
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
function hlsCtx ()
{
    if [[ "$1" == @(-h|--h|--he|--hel|--help) ]]; then
        man hlsCtx
        return
    fi

    local all=false
    if [[ "$1" == @(-a|--a|--al|--all) ]]; then
       all=true
    fi

#    local explain="--explain"
#    local n=${#1}
#    local ex="${explain:0:$n}"
#    if [[ "$1" == "-e" || "$1" == $ex ]]; then
#       echo "Print table"
#       return 0
#    fi

    printf '\n\e[1mHLSBS Project Environment Variables\e[0m\n'

    if  ${all} || [[ -n "${HLSBS_ROOT}"           ]] ; then
        echo   "HLSBS_ROOT           = ${HLSBS_ROOT}"
    fi

    if  ${all} || [[ -n "${HLSBS_VERSION}"        ]] ; then
        echo   "HLSBS_VERSION        = ${HLSBS_VERSION}"
    fi

    if  ${all} || [[ -n "${HLSBS_XILINX_SETUP}"   ]] ; then
        echo   "HLSBS_XILINX_SETUP   = ${HLSBS_XILINX_SETUP}"
    fi

    if  ${all} || [[ -n "${HLSBS_XILINX_VERSION}" ]] ; then
        echo   "HLSBS_XILINX_VERSION = ${HLSBS_XILINX_VERSION}"
    fi

    if  ${all} || [[ -n "${HLSBS_PF}"             ]] ; then
        echo   "HLSBS_PF             = ${HLSBS_PF}"
    fi

    if  ${all} || [[ -n "${HLSBS_PROJECT}"       ]]; then
        echo   "HLSBS_PROJECT        = ${HLSBS_PROJECT}"
    fi

    if  ${all} || [[ -n "${HLSBS_PACKAGE_ROOT}"  ]]; then
        echo   "HLSBS_PACKAGE_ROOT   = ${HLSBS_PACKAGE_ROOT}"
    fi

    if  ${all} || [[ -n "${HLSBS_PROJECT_ROOT}" ]] ; then
        echo   "HLSBS_PROJECT_ROOT   = ${HLSBS_PROJECT_ROOT}"
    fi

    if  ${all} || [[ -n "${HLSBS_PRODUCTS_ROOT}" ]] ; then
        echo   "HLSBS_PRODUCTS_ROOT  = ${HLSBS_PRODUCTS_ROOT}"
    fi

    if  ${all} || [[ -n "${HLSBS_BUILD_ROOT}"    ]] ; then
        echo   "HLSBS_BUILD_ROOT     = ${HLSBS_BUILD_ROOT}"
    fi

    if  ${all} || [[ -n "${HLSBS_WORKSPACE}"     ]] ; then
        echo   "HLSBS_WORKSPACE      = ${HLSBS_WORKSPACE}"
    fi

    if  ${all} || [[ -n "${HLSBS_CFG_ROOT}"      ]] ; then
        echo   "HLSBS_CFG_ROOT       = ${HLSBS_CFG_ROOT}"
    fi

    if  ${all} || [[ -n "${HLSBS_IP_VERSION}"   ]] ; then
        echo   "HLSBS_IP_VERSION     = ${HLSBS_IP_VERSION}"
    fi

    printf '\n'


    local names=("${!HLSBS_SUBMODULE@}")

    local max=0
    for n in "${names[@]}"; do
        (( ${#n} > max )) && max=${#n}
    done

    if (( ${#names[@]} > 0 )); then
        printf '\e[1mRedirected Submodules\e[0m\n'
        local n
        for n in "${names[@]}"; do printf '%-*s = %s\n' "$max" "$n" "${!n}"; done
        printf '\n'
    fi
}
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
function hlsWs ()
{
    hlsCheck

    local status=$?
    if  [[ $status != "0" ]] ; then
        return $status 2>/dev/null; exit
    fi

    (export LD_LIBRARY_PATH=$HLSBS_LD_LIBRARY_PATH; set -f; \
     $hlsPython ${HLSBS_ROOT}/vitispy/hlsWs.py  $(hlsPrj) $@)
}
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
function hlsGui ()
{
    hlsCheck

    local status=$?
    if  [[ $status != "0" ]] ; then
        return $status 2>/dev/null; exit
    fi

    (export LD_LIBRARY_PATH=$HLSBS_LD_LIBRARY_PATH; set -f; \
     $hlsPython ${HLSBS_ROOT}/vitispy/hlsGui.py $(hlsPrj) $@)
}
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
# Creates the HLS configuration + (optionally) it component
# ---------------------------------------------------------
function hlsCfg ()
{
    hlsCheck

    local status=$?
    if  [[ $status != "0" ]] ; then
        return $status 2>/dev/null; exit
    fi

    local s=''
    if [[ -n "${HLSBS_CFG_ROOT}" ]] ; then
        s+=' --cfg-root='${HLSBS_CFG_ROOT}
    fi

    (export LD_LIBRARY_PATH=$HLSBS_LD_LIBRARY_PATH; set -f; \
     $hlsPython  ${HLSBS_ROOT}/vitispy/hlsCfg.py $(hlsPrj) ${s} $@)
}
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
# Manage a persistent Vitis gRPC server shared across hlsBs commands.
#   hlsServer start   Launch a detached vitis-server, record it
#                     in ~/.hlsbs/server-<xilinx-version>.json.
#   hlsServer stop    Kill the recorded server and remove the state file.
#   hlsServer status  Report pid/port/version/uptime.
#
# When a server is recorded, hlsCfg/hlsComp/hlsWs connect to it via gRPC
# instead of starting their own.  Without a recorded server the commands
# fall back to spawning a short-lived vitis-server per invocation.
# ------------------------------------------------------------------------------
function hlsServer ()
{
    hlsCheck

    local status=$?
    if  [[ $status != "0" ]] ; then
        return $status 2>/dev/null; exit
    fi

    (export LD_LIBRARY_PATH=$HLSBS_LD_LIBRARY_PATH; set -f; \
     $hlsPython ${HLSBS_ROOT}/vitispy/hlsServer.py "$@")
}
# ------------------------------------------------------------------------------


# ------------------------------------------------------------------------------
# Creates the HLS component
# -------------------------
function hlsComp ()
{
    hlsCheck

    local status=$?
    if  [[ $status != "0" ]] ; then
        return $status 2>/dev/null; exit
    fi

    (export LD_LIBRARY_PATH=$HLSBS_LD_LIBRARY_PATH; set -f; \
     $hlsPython ${HLSBS_ROOT}/vitispy/hlsComp.py $(hlsPrj) $@)
}
# ------------------------------------------------------------------------------


# ----------------------------------------------------------------------
# Do
# ----------------------------------------------------------------------
function hlsRun ()
{
    hlsCheck

    local status=$?
    if  [[ $status != "0" ]] ; then
        return $status 2>/dev/null; exit
    fi

    # ---------------------------------------------------------------
    # !!! KLUDGE:
    # This covers some problem that I couldn't fathom in 2023.2
    # It looks like the Makefile correctly sets the rpath to this
    # but the image activator fails to find it.  Both Makefile.rules
    # and an readelf -d on the image shows the rpath correctly set.
    # I'm mystified.
    #
    # The more correct kludge (is there such a thing) is to set
    # this in run.py just before is spawns the subprocess.
    # Technically HLSBS_LD_LIBRARY_PATH is only for the
    # python build code, not the run code.
    #
    # The trade-off is that this contains the kludge to this file.
    # ------------------------------------------------------------
    local lpath
    if [[ $HLSBS_XILINX_VERSION == "2023.2" ]] ; then
        lpath=${HLSBS_LD_LIBRARY_PATH}:${XILINX_HLS}/lnx64/tools/fpo_v7_1
    else
        lpath=${HLSBS_LD_LIBRARY_PATH}
    fi

    local s=''

    if [[ -n "${HLSBS_IP_ROOT}"   ]];  then
        s+=' --ip-root='${HLSBS_IP_ROOT}
    fi

    (export LD_LIBRARY_PATH=${lpath}; set -f; \
     $hlsPython ${HLSBS_ROOT}/vitispy/hlsRun.py $(hlsPrj) ${s} $@)
}
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# Executes the csim.exe
# ----------------------------------------------------------------------
function hlsExe ()
{
    hlsCheck

    local status=$?
    if  [[ $status != "0" ]] ; then
        return $status 2>/dev/null; exit
    fi

    # ------------------------------------------------------------
    # !!! KLUDGE:
    # This covers some problem that I couldn't fathom is 2023.2
    # It looks like the Makefile correctly sets the rpath to this
    # but the image activator fails to find it.
    # -----------------------------------------------------------
    if [[ $HLSBS_XILINX_VERSION == "2023.2" ]] ; then
        export LD_LIBRARY_PATH=${XILINX_HLS}/lnx64/tools/fpo_v7_1
    fi

    # --------------------------------------------------------------
    # Separate any arguments before a potential '--' from those after
    # Those before are passed to hlsExe.py
    # Those after  are passed to csim.exe
    # --------------------------------------------------------------
    local before=()
    while [[ $# -gt 0 && "$1" != "--" ]]; do
        before+=("$1"); shift;
    done;
    [[ "$1" == "--" ]] && shift;
    local after=("$@")


    # -----------------------------------------------------------
    # hlsExe.py contains no vitis python,
    # so can be executed with the normal system python executable
        # csim_exe contains both the cism.exe and any command line
    # parameters that hlsGdb.py did not consume. It is assumed
    # that parameters that hlsGdb.py did not consume are destined
    # for the csim.exe.
    #
    # Caveat:   If csim.exe contains command line options of the
    #           same name as hlsGdb.py, then such parameters will
    #           not be passed on.
    # Solution: Use the usual convention of using '--' to separate
    #           the parameters destined for hlsExe from those
    #           destined to csim.exe.
    # -----------------------------------------------------------
    local csim_exe
    csim_exe=$(python3 ${HLSBS_ROOT}/vitispy/hlsExe.py $(hlsPrj) "${before[@]}")
    local status=$?
    if test $status -ne 0
    then
        if test $status -eq 1
        then
            man ${HLSBS_ROOT}/man1/hlsExe.1
        fi
        return ${status}
    else
        # Force shell to translate any variables
        ${csim_exe} "${after[@]}"
        return $?
    fi
}
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# Invokes GDB on csim.exe
# ----------------------------------------------------------------------
function hlsGdb ()
{
    hlsCheck

    local status=$?
    if  [[ $status != "0" ]] ; then
        return $status 2>/dev/null; exit
    fi


    # -----------------------------------------------------------
    # hlsGdb.py contains no vitis python,
    # so can be executed with the normal system python executable
    #
    # csim_exe contains both the cism.exe and any command line
    # parameters that hlsGdb.py did not consume. It is assumed
    # that parameters that hlsGdb.py did not consume are destined
    # for the csim.exe.
    #
    # Caveat:   If csim.exe contains command line options of the
    #           same name as hlsGdb.py, then such parameters will
    #           not be passed on.
    # Solution: Use the usual convention of using '--' to separate
    #           the parameters destined for hlsExe from those
    #           destined to csim.exe.
    # -----------------------------------------------------------


    # --------------------------------------------------------------
    # Separate any arguments before a potential '--' from those after
    # Those before are passed to hlsGdb.py
    # Those after  are passed to csim.exe
    # --------------------------------------------------------------
    local before=()
    while [[ $# -gt 0 && "$1" != "--" ]]; do
        before+=("$1"); shift;
    done;
    [[ "$1" == "--" ]] && shift;
    local after=("$@")

    local csim_exe
    csim_exe=$(${HLSBS_ROOT}/vitispy/hlsGdb.py $(hlsPrj) "${before[@]}")
    status=$?
    if test $status -ne 0
    then
        if test $status -eq 1
        then
            man ${HLSBS_ROOT}/man1/hlsGdb.1
        fi
        return ${status}
    else
        set +f
        # ------------------------------------------------------------
        # !!! KLUDGE:
        # This covers some problem that I couldn't fathom is 2023.2
        # It looks like the Makefile correctly sets the rpath to this
        # but the image activator fails to find it.
        # -----------------------------------------------------------
        if [[ $HLSBS_XILINX_VERSION == "2023.2" ]] ; then
            export LD_LIBRARY_PATH=${XILINX_HLS}/lnx64/tools/fpo_v7_1
        fi

        # Force shell to translate any variables
        gdb --args ${csim_exe} "${after[@]}"
    fi
}
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
function hlsBs ()
{
    man ${HLSBS_ROOT}/man1/hlsBs.1
}
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
function hlsBsInfo ()
{
    python3 ${HLSBS_ROOT}/vitispy/hlsBsInfo.py $@
}
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
function hlsVersion ()
{
    if [[ "$1" == @(-h|--h|--he|--hel|--help) ]]; then
        man hlsVersion
        return 0
    fi

    established=''
    # If passed a version, use it
    if [[ -n "$1" ]]; then
        hlsVer $1

        if [ $? -ne 0 ]; then
            return $?
        fi

    # Else maybe already setup
    elif [[ -n "${XILINX_HLS}" ]]; then
        eval `python3 ${HLSBS_ROOT}/vitispy/hlsSetVersion.py`
        export HLSBS_XILINX_VERSION=${HLS_XILINX_VERSION}
        echo "Using existing Xilinx version = ${HLS_XILINX_VERSION}"
        established=True
    fi


    # Check that everything is in order
    hlsCheck

    local status=$?
    if  [[ $status != "0" ]] ; then
        return $status 2>/dev/null; exit
    fi


    # Clear an existing context
    unset hlsPython
    unset HLSBS_LD_LIBRARY_PATH
    unset HLSBS__PYPATHS
    unset XILINX_VCXX

    # If version has not been established
    if [[ -z "$established" ]]; then
        eval `python3 ${HLSBS_ROOT}/vitispy/hlsSetVersion.py`
    fi

    # ---------------------------------
    # Only works for versions > v2023.2
    # ---------------------------------
    if [[ "${HLSBS_XILINX_VERSION}" < "2023.2" ]]; then
        echo "ERROR: HLS Version ${HLSBS_XILINX_VERSION} must be >= 2023.2"
        return -1
    fi

    local cmd=$(vitis -s ${HLSBS_ROOT}/vitispy/hlsPythonCtx.py 3 3>&1 1>/dev/null)
    status=$?
    if   [[ ${status} -ne 0 ]]; then
        return ${status}
    fi

    eval ${cmd}

    if   [[ "${HLSBS_XILINX_VERSION}" == "2023.2" ]]; then
        export XILINX_VCXX=$XILINX_HLS/vcxx
    elif [[ "${HLSBS_XILINX_VERSION}" == "2024.1" ]]; then
        export XILINX_VCXX=$XILINX_HLS/vcxx
    elif [[ "${HLSBS_XILINX_VERSION}" == "2024.2" ]]; then
        export XILINX_VCXX=$XILINX_HLS/vcxx
    elif [[ "${HLSBS_XILINX_VERSION}" == "2025.1" ]]; then
        export XILINX_VCXX=$XILINX_HLS/lnx64/tools/vcxx
    elif [[ "${HLSBS_XILINX_VERSION}" == "2025.2" ]]; then
        export XILINX_VCXX=$XILINX_HLS/lnx64/tools/vcxx
    else
        export XILINX_VCXX=$XILINX_HLS/lnx64/tools/vcxx
    fi
}
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
function hlsAddManpath ()
{
    local man_path=${HLSBS_ROOT}/

    # Eliminate duplicates
    local mod_path=$(echo "$MANPATH" | tr ':' '\n' | awk '!seen[$0]++' | paste -sd: -)

    # See if already on MANPATH
    if [[ ":${MANPATH}:" == *":${man_path}:"* ]]; then
        export MANPATH=${mod_path}
    elif [[ -z $MANPATH ]] ; then
        export MANPATH=${man_path}
    else
        export MANPATH=${man_path}:${MANPATH}
    fi
}
# ----------------------------------------------------------------------


hlsAddManpath
export HLSBS_VERSION=$(hlsBsInfo ${HLSBS_ROOT} --version)

export -f hlsCheck
export -f hlsVer
export -f hlsPrj
export -f hlsCtx
export -f hlsWs
export -f hlsGui
export -f hlsCfg
export -f hlsServer
export -f hlsComp
export -f hlsRun
export -f hlsExe
export -f hlsGdb
export -f hlsBs
export -f hlsBsInfo
export -f hlsVersion
export -f hlsAddManpath
