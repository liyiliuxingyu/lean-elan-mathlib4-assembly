#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Optional Linux differential test. The public archive manifest is in module order.
set -euo pipefail
export LC_ALL=C

# Check both the exit status and the TSV contract without short-circuiting
# batches containing valid out-of-fragment inputs.
check_status_rows() {
    local output=$1 negative=$2
    shift 2
    local rc=0
    "$@" > "$output" || rc=$?
    if grep -q "^${negative}"$'\t' "$output"; then
        [[ $rc == 1 ]]
    else
        [[ $rc == 0 ]]
    fi
}

verify_module() {
    local mod=$1 archive=$2 work=$3 member rel raw
    local file="$FULL_CORPUS/$archive"
    rel=".lake/build/lib/lean/${mod//.//}.olean"
    "$LEANTAR" --jobs 1 -f -C "$work" -x "$file"
    raw="$work/$rel"
    "$reader" --list "$file" > "$work/members"
    member=$(awk -F '\t' '$1 == "lgz" && $4 ~ /\.olean$/ {print $4; n++} END {exit n != 1}' "$work/members")
    "$reader" --cat "$file" "$member" > "$work/decoded"
    cmp "$raw" "$work/decoded"
    "$stock" --canonical "$raw" > "$scratch/$archive.names"
    cut -f2 "$scratch/$archive.names" | tr '\n' '\0' | "$olean" --stdin0 --lookup "$raw" > "$work/raw-lookup"
    cmp "$scratch/$archive.names" "$work/raw-lookup"
    cut -f2 "$scratch/$archive.names" | tr '\n' '\0' | "$reader" --stdin0 --lookup "$file" > "$work/compressed-lookup"
    cmp "$scratch/$archive.names" "$work/compressed-lookup"
    if [[ $FULL_TERMS == 1 || $FULL_REPLAY == 1 ]]; then
        local -a names group winners
        : > "$work/replay-statuses"
        awk -F '\t' '$1 == "theorem" {print $2}' "$scratch/$archive.names" > "$work/theorems"
        mapfile -t names < "$work/theorems"
        local i
        for ((i=0; i<${#names[@]}; i+=128)); do
            group=("${names[@]:i:128}")
            # Identical names in different modules are resolved in input order.
            "$catalog" lookup "$scratch/catalog" "${group[@]}" > "$work/locations"
            awk -F '\t' -v f="/$archive" 'substr($3,length($3)-length(f)+1)==f {print $2}' \
                "$work/locations" > "$work/local-names"
            mapfile -t winners < "$work/local-names"
            if [[ $FULL_REPLAY == 1 ]]; then
                local op negative
                for op in replay decide-prop; do
                    if [[ $op == replay ]]; then negative=unverified; else negative=not-established; fi
                    check_status_rows "$work/raw.rows" "$negative" "$olean" "--$op" "$raw" "${group[@]}"
                    check_status_rows "$work/ltar.rows" "$negative" "$reader" "--$op" "$file" "${group[@]}"
                    cmp "$work/raw.rows" "$work/ltar.rows"
                    if [[ $op == replay ]]; then cut -f1 "$work/raw.rows" >> "$work/replay-statuses"; fi
                    cut -f2 "$work/raw.rows" | cmp - <(printf '%s\n' "${group[@]}")
                    awk -F '\t' -v mod="$mod" -v neg="$negative" '$1 != neg {print mod FS $0}' \
                        "$work/raw.rows" >> "$scratch/$archive.checked"
                    if (( ${#winners[@]} )); then
                        check_status_rows "$work/index.rows" "$negative" "$catalog" "$op" "$scratch/catalog" "${winners[@]}"
                        awk -F '\t' 'NR==FNR {selected[$0]=1; next} $2 in selected' \
                            "$work/local-names" "$work/raw.rows" | cmp - "$work/index.rows"
                    fi
                done
            fi
            if [[ $FULL_TERMS == 0 ]]; then continue; fi
            "$olean" --terms "$raw" "${group[@]}" > "$work/raw.tsv"
            "$reader" --terms "$file" "${group[@]}" > "$work/cache.tsv"
            cmp "$work/raw.tsv" "$work/cache.tsv"
            if (( ${#winners[@]} == 0 )); then continue; fi
            if (( ${#winners[@]} < ${#group[@]} )); then
                "$olean" --terms "$raw" "${winners[@]}" > "$work/raw.tsv"
            fi
            "$catalog" terms "$scratch/catalog" "${winners[@]}" > "$work/index.tsv"
            cmp "$work/raw.tsv" "$work/index.tsv"
        done
    fi
    if [[ $FULL_REPLAY == 1 ]]; then
        awk -F '\t' '$1 == "theorem" {print NR-1}' "$scratch/$archive.names" > "$work/ordinals"
        paste "$work/replay-statuses" "$work/ordinals" > "$work/ordinal-expected"
        check_status_rows "$work/ordinal-raw" unverified "$olean" --replay-all "$raw"
        check_status_rows "$work/ordinal-ltar" unverified "$reader" --replay-all "$file"
        cmp "$work/ordinal-expected" "$work/ordinal-raw"
        cmp "$work/ordinal-expected" "$work/ordinal-ltar"
    fi
    local digest
    digest=$(sha256sum "$raw")
    printf '%s\t%s\t%s\n' "$mod" "$(stat -c %s "$raw")" "${digest%% *}" > "$scratch/$archive.result"
    rm -rf -- "$work/.lake"
}

if [[ ${1:-} == --group ]]; then
    shift
    work=$(mktemp -d "$scratch/work.XXXXXX")
    trap 'rm -rf -- "$work"' EXIT
    while (( $# )); do
        verify_module "$1" "$2" "$work"
        shift 2
    done
    exit 0
fi

: "${FULL_CORPUS:?set FULL_CORPUS to the archive directory}"
: "${FULL_JOBS:=4}" "${FULL_TERMS:=0}" "${FULL_REPLAY:=0}"
[[ $FULL_JOBS =~ ^[1-9][0-9]*$ && $FULL_TERMS =~ ^[01]$ && $FULL_REPLAY =~ ^[01]$ ]]
[[ $("$LEAN" --githash) == 6caaee842e9495688c1567e78c0e68dbb96942aa ]]
[[ $("$LEANTAR" --version) == 'leantar 0.1.15' ]]
FULL_CORPUS=$(realpath -- "$FULL_CORPUS")
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
reader="$BIN_DIR/mathlib-ltar"
olean="$BIN_DIR/mathlib-olean"
catalog="$BIN_DIR/mathlib-catalog"
stock="$scratch/stock"
libdir=$("$LEAN" --print-prefix)/lib/lean
export LD_LIBRARY_PATH="$libdir${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
"$CC" -o "$stock" "$BIN_DIR/ltar_corpus_names.o" -L"$libdir" -Wl,-rpath,"$libdir" -lleanshared
export FULL_CORPUS FULL_TERMS FULL_REPLAY LEANTAR scratch reader olean stock catalog

manifest=catalog-full-corpus.tsv
awk -F '\t' '{print $3 "  " $2}' "$manifest" > "$scratch/hashes"
(cd "$FULL_CORPUS" && sha256sum --quiet --strict -c "$scratch/hashes")
mapfile -t archives < <(cut -f2 "$manifest")
(cd "$FULL_CORPUS" && "$catalog" build "$scratch/catalog" "${archives[@]}")
"$catalog" stats "$scratch/catalog" > "$scratch/stats"
printf 'archives\t6306\ndeclarations\t790502\nunqueryable\t0\n' | cmp - "$scratch/stats"

awk -F '\t' '{printf "%s%c%s%c",$1,0,$2,0}' "$manifest" |
    xargs -0 -n 32 -P "$FULL_JOBS" bash "$0" --group
# Preserve canonical component boundaries and the first indexed source of duplicates.
awk -F '\t' -v dir="$scratch" -v corpus="$FULL_CORPUS" '
  { f = dir "/" $2 ".names"
    while ((status = (getline entry < f)) > 0) {
        split(entry, a, FS)
        if (!(a[2] in first)) first[a[2]] = a[1] FS a[2] FS corpus "/" $2
        print first[a[2]]
    }
    if (status < 0) exit 1
    close(f)
  }' "$manifest" > "$scratch/expected"
[[ $(wc -l < "$scratch/expected") -eq 790502 ]]
cut -f2 "$scratch/expected" | tr '\n' '\0' | "$catalog" --stdin0 lookup "$scratch/catalog" > "$scratch/actual"
cmp "$scratch/expected" "$scratch/actual"
sort "$scratch"/*.result > "$scratch/decoded"
(cd "$scratch" && printf '%s  decoded\n' 6ff9109e02317c0d60940731653926176769062a0cc84be3251abc50832c4e7c | sha256sum -c -)
cat "$scratch/stats"
if [[ $FULL_REPLAY == 1 ]]; then
    sort "$scratch"/*.checked | cmp - proof-results.tsv
    echo 'stored proof replay and independent classical decisions match proof-results.tsv'
fi
