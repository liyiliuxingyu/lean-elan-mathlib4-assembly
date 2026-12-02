#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Compare graph exports using checked real inputs and a builtin microsecond timer.
set -euo pipefail
export LC_ALL=C
if [[ $# != 4 ]]; then
    printf 'usage: graph-write-bench.sh BASELINE_BIN CANDIDATE_BIN CACHE WORKSPACE\n' >&2
    exit 2
fi
if [[ ! -v EPOCHREALTIME ]]; then
    printf 'graph-write-bench.sh requires Bash 5 or newer\n' >&2
    exit 2
fi
baseline=$(realpath -e -- "$1")
candidate=$(realpath -e -- "$2")
cache=$(realpath -e -- "$3")
mkdir -p -- "$4"
workspace=$(realpath -e -- "$4")
allowed=$(taskset -pc "$$")
allowed=${allowed##*: }
cpu=${allowed%%[-,]*}
taskset -pc "$cpu" "$$" > /dev/null
printf 'timer\tBash EPOCHREALTIME, wall-clock microseconds\ncpu\t%s\ntrials\t12\n' "$cpu" > "$workspace/benchmark.info"
sha256sum "$baseline/mathlib-olean" "$baseline/mathlib-ltar" \
    "$candidate/mathlib-olean" "$candidate/mathlib-ltar" \
    "$candidate/mathlib-catalog" > "$workspace/binaries.sha256"
cat > "$workspace/inputs.sha256" <<'HASHES'
d6a286c527a76aadc3c4f056dbf5944629eadcbd8901854375d9c91f06be9f71  836f4072582cbc3e.ltar
0e5d202624ad8d8c419f3ef0025f46dbc7e202b5c5f10e5df6cf0ba344faff56  a08e7228abb08c7d.ltar
da3d2aeef98ae8d49e89002a3af9bb1c45d16fec897f655b3930fc9d339b5465  9bd03678b95dd983.ltar
HASHES
(cd "$cache" && sha256sum --check --strict --quiet "$workspace/inputs.sha256")

# Read the generated catalog to recover the actual theorem declaration order.
# The checked three-module input has offsets, indices and name components below
# 2^32. Reject larger integers before arithmetic in awk, whose numbers are doubles.
catalog_names() {
    od -An -v -tu1 "$1" | awk '
    function fail() { bad=1; exit 1 }
    function small64(offset, i, value, scale) {
        if (offset < 0 || offset+8 > count) fail()
        for (i=4; i<8; i++) if (bytes[offset+i] != 0) fail()
        value=0; scale=1
        for (i=0; i<4; i++) { value+=bytes[offset+i]*scale; scale*=256 }
        return value
    }
    { for (i=1; i<=NF; i++) bytes[count++]=$i }
    END {
        magic=""
        for (i=0; i<8; i++) magic=magic sprintf("%c",bytes[i])
        if (magic!="MLCAT001" && magic!="MLCAT002") fail()
        if (small64(8)!=count) fail()
        modules=small64(16); records=small64(24); slots=small64(32)
        start=64+modules*16; pool=start+records*40+slots*8
        for (record=0; record<records; record++) {
            base=start+record*40; packed=small64(base+32)
            if (packed%8!=2) continue
            position=pool+small64(base+8); stop=position+small64(base+16)
            if (position<pool || stop>count) fail()
            name=""
            while (position<stop) {
                tag=bytes[position]; value=small64(position+1); position+=9
                if (tag==2) component=sprintf("%.0f",value)
                else {
                    if (tag!=1 || position+value>stop) fail()
                    component=""
                    for (j=0; j<value; j++) component=component sprintf("%c",bytes[position+j])
                    position+=value
                    if (component !~ /^[A-Za-z_][A-Za-z0-9_\047]*$/) {
                        if (component ~ /[\\\t\n]/) fail()
                        component="«" component "»"
                    }
                }
                name=name (name=="" ? "" : ".") component
            }
            if (position!=stop) fail()
            ordinal=(magic=="MLCAT002" ? int(packed/8) : record)
            printf "%012d\t%s\n",ordinal,name
        }
        if (bad) exit 1
    }' | sort -n -k1,1 | cut -f2-
}

for module in Pairing Init Basic; do
    case "$module" in
        Pairing) key=836f4072582cbc3e;;
        Init) key=a08e7228abb08c7d;;
        Basic) key=9bd03678b95dd983;;
    esac
    archive="$cache/$key.ltar"
    "$baseline/mathlib-ltar" --list "$archive" > "$workspace/$module.directory"
    mapfile -t members < <(awk -F '\t' '$1=="lgz" {print $NF}' "$workspace/$module.directory")
    [[ ${#members[@]} == 1 ]]
    "$baseline/mathlib-ltar" --cat "$archive" "${members[0]}" > "$workspace/$module.olean"
    "$candidate/mathlib-catalog" build "$workspace/$module.idx" "$archive"
    catalog_names "$workspace/$module.idx" > "$workspace/$module.names"
done

# Timer reads stay inside this Bash process; the elapsed value includes launching
# and waiting for the reader executable. The raw integer unit is microseconds.
measure() {
    local start finish
    start=${EPOCHREALTIME/./}
    "$@" > /dev/null
    finish=${EPOCHREALTIME/./}
    if (( finish < start )); then
        printf 'wall clock moved backwards during benchmark\n' >&2
        exit 1
    fi
    elapsed_us=$((finish-start))
}
median_ms() {
    printf '%s\n' "$@" | sort -n | awk '
        { values[NR]=$1 }
        END { if (NR!=12) exit 1; printf "%.6f",(values[6]+values[7])/2000 }
    '
}
printf 'case\tround\torder\tbaseline_us\tcandidate_us\n' > "$workspace/samples.tsv"
printf 'case\tqueries\trows\tbytes\tsha256\tbaseline_ms\tcandidate_ms\tratio\n' > "$workspace/summary.tsv"

run_case() {
    local label=$1 module=$2 executable=$3 option=$4 repeat=$5
    local source trial version baseline_us candidate_us baseline_ms candidate_ms ratio
    local bytes rows digest order
    local -a names queries old_command new_command baseline_times candidate_times versions
    mapfile -t names < "$workspace/$module.names"
    [[ ${#names[@]} -gt 0 ]]
    queries=()
    for ((trial=0; trial<repeat; trial++)); do queries+=("${names[@]}"); done
    if [[ "$executable" == mathlib-ltar ]]; then
        source="$cache/836f4072582cbc3e.ltar"
    else
        source="$workspace/$module.olean"
    fi
    old_command=("$baseline/$executable")
    new_command=("$candidate/$executable")
    if [[ -n "$option" ]]; then old_command+=("$option"); new_command+=("$option"); fi
    old_command+=("$source" "${queries[@]}")
    new_command+=("$source" "${queries[@]}")
    "${old_command[@]}" > "$workspace/$label.baseline"
    "${new_command[@]}" > "$workspace/$label.candidate"
    cmp "$workspace/$label.baseline" "$workspace/$label.candidate"
    bytes=$(wc -c < "$workspace/$label.baseline")
    rows=$(wc -l < "$workspace/$label.baseline")
    digest=$(sha256sum "$workspace/$label.baseline"); digest=${digest%% *}
    "${old_command[@]}" > /dev/null
    "${new_command[@]}" > /dev/null
    baseline_times=(); candidate_times=()
    for ((trial=1; trial<=12; trial++)); do
        if (( trial%2 )); then versions=(baseline candidate); order=baseline-first
        else versions=(candidate baseline); order=candidate-first; fi
        for version in "${versions[@]}"; do
            if [[ "$version" == baseline ]]; then
                measure "${old_command[@]}"; baseline_us=$elapsed_us
                baseline_times+=("$baseline_us")
            else
                measure "${new_command[@]}"; candidate_us=$elapsed_us
                candidate_times+=("$candidate_us")
            fi
        done
        printf '%s\t%d\t%s\t%d\t%d\n' "$label" "$trial" "$order" "$baseline_us" "$candidate_us" >> "$workspace/samples.tsv"
    done
    baseline_ms=$(median_ms "${baseline_times[@]}")
    candidate_ms=$(median_ms "${candidate_times[@]}")
    ratio=$(awk -v a="$baseline_ms" -v b="$candidate_ms" 'BEGIN{printf "%.6f",a/b}')
    printf '%s\t%d\t%d\t%d\t%s\t%s\t%s\t%s\n' "$label" "${#queries[@]}" "$rows" "$bytes" "$digest" "$baseline_ms" "$candidate_ms" "$ratio" | tee -a "$workspace/summary.tsv"
    rm -- "$workspace/$label.baseline" "$workspace/$label.candidate"
}
run_case pairing-direct Pairing mathlib-olean --terms 4
run_case pairing-archive Pairing mathlib-ltar --terms 4
run_case init-direct Init mathlib-olean --terms 1
run_case basic-lookup Basic mathlib-olean '' 32
sha256sum --check --strict --quiet "$workspace/binaries.sha256"
