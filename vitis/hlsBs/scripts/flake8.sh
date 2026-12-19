# ----------------------------------------------------------------------------
# These basically ignore whitespace and blank lines
# E127: continuation line over-indented for visual indent
# E271: multiple spaces after keyword
# E301: expected 1 blank line, found 0
# E402: module level import not at top of file
# E701: multiple statements on one line (colon)
# ----------------------------------------------------------------------------
vitispy_dir=$(dirname $0)/../vitispy
flake8 --per-file-ignores="${vitispy_dir}/*.py":E127,E301,E402,E271,E701  $@
