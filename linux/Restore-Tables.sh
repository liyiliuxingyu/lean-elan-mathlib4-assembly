#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
if [ "$#" -lt 2 ] || [ "$#" -gt 3 ] || { [ "$#" -eq 3 ] && [ "$3" != "--resume" ]; }; then
    echo "Usage: sh Restore-Tables.sh PACKAGE OUTPUT [--resume]" >&2
    exit 2
fi
exec python3 -E -s -B "$(dirname "$0")/../tools/table_restore.py" "$@" --jobs 2
