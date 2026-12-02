# SPDX-License-Identifier: Apache-2.0
# Each non-directory git tree entry belongs to exactly one group.
function lean_group(p) {
    if (p ~ /^stage0\//) return "stage0-bootstrap"
    if (p ~ /^tests\//) return "tests"
    if (p ~ /^src\/lake\//) return "lake-including-tests"
    if (p ~ /^src\/runtime\//) return "runtime"
    if (p ~ /^src\/kernel\//) return "kernel"
    if (p ~ /^src\/Init(\.lean$|\/)/) return "Init"
    if (p ~ /^src\/Std(\.lean$|\/)/) return "Std"
    if (p ~ /^src\/Lean\/Compiler(\.lean$|\/)/ || p == "src/Leanc.lean") return "compiler"
    if (p ~ /^src\/Lean\/(Parser|ParserCompiler|Elab)(\.lean$|\/)/) return "parser-and-elaborator"
    if (p ~ /^src\/Lean\/Meta(\.lean$|\/)/) return "metaprogramming"
    if (p ~ /^src\/Lean(\.lean$|\/)/) return "other-Lean-modules"
    if (p ~ /^src\//) return "other-src"
    return "outside-src-tests-stage0"
}
function elan_group(p, dirs) {
    if (p ~ /^src\//) {
        split(p, dirs, "/")
        return dirs[2]
    }
    return "outside-src"
}
function mathlib_group(p) {
    if (p == "Mathlib.lean") return "Mathlib-root-import"
    if (p ~ /^Mathlib\/Tactic\/.*\.lean$/) return "Mathlib-Tactic-lean"
    if (p ~ /^Mathlib\/.*\.lean$/) return "other-Mathlib-lean"
    if (p ~ /^MathlibTest\//) return "MathlibTest"
    if (p ~ /^Cache\//) return "Cache"
    if (p ~ /^Archive\//) return "Archive"
    if (p ~ /^Counterexamples\//) return "Counterexamples"
    return "other"
}
{
    # Git quotes paths containing control characters. The pinned trees have none.
    if (NF != 2 || substr($2, 1, 1) == "\"") {
        print "unhandled git pathname in " project > "/dev/stderr"
        exit 1
    }
    if (project == "lean4") group = lean_group($2)
    else if (project == "elan") group = elan_group($2)
    else group = mathlib_group($2)
    counts[group]++
}
END {
    for (group in counts) printf "%s\t%s\t%d\t-\n", project, group, counts[group]
}
