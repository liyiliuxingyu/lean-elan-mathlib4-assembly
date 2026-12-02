#!/bin/sh
# Render the default Init environment as operand strings understood by GNU as.
set -eu
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
lean=$(command -v "${LEAN:-lean}")
export LEAN_SYSROOT
LEAN_SYSROOT=$("$lean" --print-prefix)
"$lean" --run "$(dirname "$0")/vocabulary.lean" >"$tmp"
awk '
  BEGIN { print "# Generated from Lean 4.19.0 Init by vocabulary.sh"; print "reserved_words:" }
  $1 == "keyword" { print "    .asciz \"" $2 "\"" }
  $1 == "constant" && !roots { print "    .asciz \"_hyg\"" ; print "    .byte 0\nroot_names:"; roots = 1 }
  $1 == "constant" { print "    .asciz \"" $2 "\"" }
  END { if (!roots) exit 1; print "    .asciz \"_root_\""; print "    .byte 0" }
' "$tmp"
