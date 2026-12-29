#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export ELAN_HOME="$tmp/elan"
sha256sum -c SHA256SUMS >/dev/null
bin/lean --version
if [ -d examples/Nat ]; then
    module=examples/Nat/SmallNat.olean
    dependency=Init.Prelude=examples/Nat/Init/Prelude.olean
    for name in z o t bound applyCount applyCell countRec cellRec countBeta cellBeta neutral neutralPoly; do
        bin/lean-v5-check --explain "$module" "SmallNat.$name" "$dependency" >"$tmp/nat" 2>&1
        test ! -s "$tmp/nat"
    done
    rc=0
    bin/lean-v5-check --explain "$module" SmallNat.over "$dependency" >"$tmp/nat" 2>&1 || rc=$?
    test "$rc" = 1
    printf 'issue\ttype\tliteral\t-\nlean-v5-check: unsupported or malformed term\n' >"$tmp/expected"
    cmp "$tmp/expected" "$tmp/nat"
    rc=0
    bin/lean-v5-check --explain "$module" --all "$dependency" >"$tmp/nat" 2>"$tmp/errors" || rc=$?
    test "$rc" = 1
    test ! -s "$tmp/errors"
    cmp examples/Nat/report.tsv "$tmp/nat"
    echo 'PASS: SmallNat 12 verified, 65 unsupported, complete report matches'
fi
bin/lean-object examples/Demo.o "$tmp/Demo.s"
cmp "$tmp/Demo.s" examples/Demo.s
bin/lean-object examples/Demo.o - > "$tmp/stream.s"
cmp "$tmp/stream.s" examples/Demo.s
bin/lean-object --listing examples/Demo.o "$tmp/Demo.txt"
bin/lean-object --listing examples/Demo.o - > "$tmp/stream.txt"
cmp "$tmp/Demo.txt" "$tmp/stream.txt"
if bin/lean-object --listing examples/Demo.o "$tmp/Demo.txt" 2>/dev/null; then exit 1; fi
(cd "$tmp" && echo '0e377acb8479da964e8257c5e1c14a93ec6e478df5e88c4b64a8b06ca1ac1a50  Demo.txt' | sha256sum -c -)
if bin/lean-assemble "$tmp/Demo.txt" "$tmp/forbidden.o" 2>/dev/null; then exit 1; fi
test ! -e "$tmp/forbidden.o"
if bin/lean-object examples/Demo.o "$tmp/Demo.s" 2>/dev/null; then exit 1; fi
cmp "$tmp/Demo.s" examples/Demo.s
bin/lean-assemble "$tmp/Demo.s" "$tmp/rebuilt.o"
cmp "$tmp/rebuilt.o" examples/Demo.o
bin/lean-assemble --check "$tmp/Demo.s" examples/Demo.o
if bin/lean-assemble "$tmp/Demo.s" "$tmp/rebuilt.o" 2>/dev/null; then exit 1; fi
if bin/lean-assemble --check "$tmp/Demo.s" examples/Mix.o 2>/dev/null; then exit 1; fi
if bin/lean-assemble examples/Mix.s "$tmp/bad.o" 2>/dev/null; then exit 1; fi
test ! -e "$tmp/bad.o"
cmp "$tmp/rebuilt.o" examples/Demo.o
echo 'PASS: ELF64 assembly to object and exact comparison'
bin/lean-pack --check examples/Library
bin/lean-pack examples/Library "$tmp/pair"
if bin/lean-pack examples/Library "$tmp/pair" 2>/dev/null; then exit 1; fi
cmp "$tmp/pair/MODULES.tsv" examples/Library/MODULES.tsv
test -s "$tmp/pair/libLeanAsm.a"
echo 'PASS: indexed GNU library from recovered assembly'
bin/lean-object --image examples/Demo.o "$tmp/FullImage.s"
cmp "$tmp/FullImage.s" examples/Images/u015.s
bin/lean-assemble --check "$tmp/FullImage.s" examples/Demo.o
bin/lean-object --image examples/Vector.obj "$tmp/Vector.s"
cmp "$tmp/Vector.s" examples/Vector.s
bin/lean-assemble --check "$tmp/Vector.s" examples/Vector.obj
bin/lean-pack --archive examples/Images "$tmp/images"
cmp "$tmp/images/libImages.a" examples/ImageExpected.a
echo 'PASS: image source and regenerated symbol index'
bin/lean-pack --check-elan examples/Elan
bin/lean-pack --elan examples/Elan "$tmp/elan-libs"
cmp examples/Elan/link.rsp "$tmp/elan-libs/link.rsp"
echo 'PASS: GNU, COFF and Windows import archives from source images'
if bin/lean-object examples/Proof.lean "$tmp/bad.s" 2>/dev/null; then exit 1; fi
test ! -e "$tmp/bad.s"
echo 'PASS: standalone ELF recovery, GOT, PLT, local branches and no overwrite'
bin/lean-math-check > "$tmp/selected.log"
grep -Fx "PASS: 12 functions, 133136 results (Lean SDK + Mathlib)" "$tmp/selected.log"
bin/lean-runtime-check
echo 'PASS: closure application, ownership and thunk evaluation'
bin/lean-runtime-check strings
echo 'PASS: UTF-8 strings, shared edits and conversions'
bin/lean examples/Proof.lean
rc=0
bin/lean examples/Reject.lean > "$tmp/out" 2> "$tmp/error" || rc=$?
test "$rc" = 1 && grep -q "proof type mismatch" "$tmp/error" || exit 1
bin/lean-core-check examples/Core.lean
if [ -f examples/PartExample.olean ]; then
    f=examples/PartExample.olean
    name=AssemblyV5.flipEquality
    bin/mathlib-v5 --public "$f" "$name" > "$tmp/pub"
    bin/mathlib-v5 "$f" "$name" > "$tmp/full"
    printf 'stored-axiom\t%s\n' "$name" | cmp - "$tmp/pub"
    printf 'stored-theorem\t%s\n' "$name" | cmp - "$tmp/full"
    bin/mathlib-v5 --expr "$f" "$name" > "$tmp/expr"
    printf 'stored-theorem\t%s\t16\t0\t18\t0\n' "$name" | cmp - "$tmp/expr"
    echo 'PASS: expression graphs and direct sorryAx flags'
    echo 'PASS: public and full declarations across v5 module parts'
fi
if [ -f examples/v5/ChoiceProof.olean ]; then
    f=examples/v5/ChoiceProof.olean
    bin/lean-v5-check "$f" ChoiceProof.nested
    bin/lean-v5-check "$f" ChoiceProof.branch
    echo 'PASS: nested imax and imax over max'
    bin/lean-v5-check "$f" ChoiceProof.usesPrivate
    rc=0
    bin/lean-v5-check "$f" ChoiceProof.usesAssumption > "$tmp/out" 2> "$tmp/error" || rc=$?
    test "$rc" = 1 && grep -q "unsupported" "$tmp/error" || exit 1
    for name in transport impossible unitBeta acrossSame compound proofEnds acrossCompound; do
        bin/lean-v5-check examples/v5/RelationTests.olean "RelationTests.$name"
    done
    LEAN_PATH=examples/v5 bin/lean-v5-check examples/v5/RelationForward.olean chained --lean-path
    LEAN_PATH=examples/v5 bin/lean-v5-check examples/v5/RelationForward.olean --all --lean-path > "$tmp/checked"
    printf 'checked\tforwardTransport\nchecked\tbackward\nchecked\tchained\nchecked\treverse\nmodule\t4\t4\t0\t0\n' | cmp - "$tmp/checked"
    echo 'PASS: all four v5 proofs in RelationForward'
    printf 'RelationForward\000' | LEAN_PATH=examples/v5 bin/lean-v5-check --library --lean-path > "$tmp/library"
    { printf 'unit\t0\tRelationForward.olean\n'; cat "$tmp/checked"; } | cmp - "$tmp/library"
    rc=0
    bin/lean-v5-check examples/v5/RelationTests.olean --all > "$tmp/parents" || rc=$?
    test "$rc" = 1
    tail -n 1 "$tmp/parents" > "$tmp/summary"
    printf 'module\t42\t40\t2\t0\n' | cmp - "$tmp/summary"
    rc=0
    LEAN_PATH=examples/v5 bin/lean-v5-check examples/v5/RelationForward.olean --closure --lean-path > "$tmp/closure" || rc=$?
    test "$rc" = 1
    { printf 'unit\t0\t-\n'; cat "$tmp/checked"; printf 'unit\t1\tRelationTests.olean\n'; cat "$tmp/parents"; } | cmp - "$tmp/closure"
    echo 'PASS: library roots, import closure and unsupported declarations'
    printf 'RelationForward\000' | LEAN_PATH=examples/v5 bin/lean-v5-check --pack-library --lean-path > "$tmp/graph.bin"
    LEAN_PATH= bin/lean-v5-check --packed-library < "$tmp/graph.bin" > "$tmp/packed"
    cmp "$tmp/library" "$tmp/packed"
    rc=0
    LEAN_PATH= bin/lean-v5-check --packed-library < "$tmp/library" > "$tmp/invalid" 2> "$tmp/error" || rc=$?
    test "$rc" = 2
    test ! -s "$tmp/invalid"
    test -s "$tmp/error"
    echo 'PASS: packed library without LEAN_PATH and invalid input'
    rc=0
    bin/lean-v5-check --explain examples/v5/RelationForward.olean chained > "$tmp/why" 2> "$tmp/error" || rc=$?
    test "$rc" = 1
    printf 'issue\ttype\tunresolved\tRelationTests.Same\n' | cmp - "$tmp/why"
    grep -q 'unsupported or malformed term' "$tmp/error"
    LEAN_PATH=examples/v5 bin/lean-v5-check --explain examples/v5/RelationForward.olean \
        --all --lean-path > "$tmp/resolved"
    cmp "$tmp/checked" "$tmp/resolved"
    rc=0
    bin/lean-v5-check --explain examples/v5/RelationTests.olean RelationTests.viaAxiom \
        > "$tmp/why" 2> "$tmp/error" || rc=$?
    test "$rc" = 1
    printf 'issue\tproof\taxiom\tRelationTests.unverified\n' | cmp - "$tmp/why"
    grep -q 'unsupported or malformed term' "$tmp/error"
    echo 'PASS: v5 unresolved, resolved and axiom cases'
    echo 'PASS: v5 proofs, dependent transport, cross-module proofs and axiom rejection'
fi
if [ -f examples/RecordForward.olean ]; then
    export LEAN_PATH=examples
    bin/lean-cache-check examples/CacheImportRoot.olean CacheImportRoot.transitiveLevel --lean-path
    bin/lean-cache-check examples/RecordTests.olean RecordTests.swap
    bin/lean-cache-check examples/RecordTests.olean RecordTests.useIdent
    bin/lean-cache-check examples/RecordForward.olean throughRecord --lean-path
    rc=0
    bin/lean-cache-check examples/RecordTests.olean RecordTests.viaAxiom 2> "$tmp/error" || rc=$?
    test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    echo 'PASS: native cache imports, projection, definition and axiom rejection'
fi
if [ -f examples/RelationForward.olean ]; then
    export LEAN_PATH=examples
    for name in combine symm reduce impossible unitBeta acrossBeta compound proofEnds acrossCompound; do
        bin/lean-cache-check examples/RelationTests.olean "RelationTests.$name"
    done
    bin/lean-cache-check examples/RelationForward.olean chained --lean-path
    rc=0
    bin/lean-cache-check examples/RelationTests.olean RelationTests.viaAxiom 2> "$tmp/error" || rc=$?
    test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    echo 'PASS: implication fields, indexed relations, substitution and transitivity'
fi
branch_checks() {
    checker=$1
    folder=$2
    for name in dependent third lowBeta highBeta nested stuck; do
        "$checker" "$folder/BranchTests.olean" "BranchTests.$name"
    done
    for name in flipChoice useSignal useHigh; do
        LEAN_PATH="$folder" "$checker" "$folder/BranchForward.olean" "$name" --lean-path
    done
    rc=0
    "$checker" "$folder/BranchTests.olean" BranchTests.wrongShape 2> "$tmp/error" || rc=$?
    test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    echo "PASS: $checker two branches, neutral and reduced cases, imports and incorrect shape"
}
if [ -f examples/BranchForward.olean ]; then
    branch_checks bin/lean-cache-check examples
    branch_checks bin/lean-v5-check examples/v5
fi
witness_checks() {
    checker=$1
    folder=$2
    for name in map lift preserve dep oneBeta twoBeta; do
        "$checker" "$folder/WitnessTests.olean" "WitnessTests.$name"
    done
    for name in acrossMap acrossPack acrossWitness; do
        LEAN_PATH="$folder" "$checker" "$folder/WitnessForward.olean" "$name" --lean-path
    done
    rc=0
    "$checker" "$folder/WitnessTests.olean" WitnessTests.extra 2> "$tmp/error" || rc=$?
    test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    echo "PASS: $checker witness fields, motives, imports and rejection of a third field"
}
if [ -f examples/WitnessForward.olean ]; then
    witness_checks bin/lean-cache-check examples
    witness_checks bin/lean-v5-check examples/v5
fi
decision_checks() {
    checker=$1
    folder=$2
    for name in cases noBeta yesBeta second computed nested; do
        "$checker" "$folder/DecisionTests.olean" "DecisionTests.$name"
    done
    for name in acrossChoice acrossRecord acrossFlag; do
        LEAN_PATH="$folder" "$checker" "$folder/DecisionForward.olean" "$name" --lean-path
    done
    rc=0
    "$checker" "$folder/DecisionTests.olean" DecisionTests.axiomField 2> "$tmp/error" || rc=$?
    test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    echo "PASS: $checker decisions, dependent projections, imports and untrusted field rejection"
}
if [ -f examples/DecisionForward.olean ]; then
    decision_checks bin/lean-cache-check examples
    decision_checks bin/lean-v5-check examples/v5
fi
nullary_checks() {
    checker=$1
    folder=$2
    for name in eliminate impossible derives dependent atProp nested twoLevels monoVoid concrete stuck unitEta bothVars monoEta etaArrow levelsEta; do
        "$checker" "$folder/NullaryTests.olean" "NullaryTests.$name"
    done
    for name in acrossEmpty acrossUnique acrossMono acrossEta acrossBeta; do
        LEAN_PATH="$folder" "$checker" "$folder/NullaryForward.olean" "$name" --lean-path
    done
    rc=0
    "$checker" "$folder/NullaryTests.olean" NullaryTests.unsupportedRec 2> "$tmp/error" || rc=$?
    test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    echo "PASS: $checker empty and singleton families, imports and recursive field rejection"
}
if [ -f examples/NullaryForward.olean ]; then
    nullary_checks bin/lean-cache-check examples
    nullary_checks bin/lean-v5-check examples/v5
fi
singleton_checks() {
    checker=$1
    folder=$2
    for name in make Unique.all levels recursor second beta; do
        "$checker" "$folder/SingletonTests.olean" "SingletonTests.$name"
    done
    for name in acrossField acrossUse acrossRec acrossDifferent; do
        LEAN_PATH="$folder" "$checker" "$folder/SingletonForward.olean" "$name" --lean-path
    done
    for name in extra axiomField wrongOrder; do
        rc=0
        "$checker" "$folder/SingletonTests.olean" "SingletonTests.$name" 2> "$tmp/error" || rc=$?
        test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    done
    echo "PASS: $checker polymorphic proof fields, imports, reduction and invalid relation checks"
}
if [ -f examples/SingletonForward.olean ]; then
    singleton_checks bin/lean-cache-check examples
    singleton_checks bin/lean-v5-check examples/v5
fi
product_checks() {
    checker=$1
    folder=$2
    for name in levels nested withProof recRaise recUp secondMk eta equalLevels reverseUp neutralSecond; do
        "$checker" "$folder/ProductTests.olean" "ProductTests.$name"
    done
    for name in acrossPair acrossUse acrossBox acrossEta acrossRec; do
        LEAN_PATH="$folder" "$checker" "$folder/ProductForward.olean" "$name" --lean-path
    done
    for name in wrong extra high; do
        rc=0
        "$checker" "$folder/ProductTests.olean" "ProductTests.$name" 2> "$tmp/error" || rc=$?
        test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    done
    echo "PASS: $checker products, lifts, dependent elimination, eta and negative controls"
}
if [ -f examples/ProductForward.olean ]; then
    product_checks bin/lean-cache-check examples
    product_checks bin/lean-v5-check examples/v5
fi
dependent_checks() {
    checker=$1
    folder=$2
    for name in second total property atProp nested levels beta neutral eta rev totalEta filteredEta equalLevels; do
        "$checker" "$folder/DependentTests.olean" "DependentTests.$name"
    done
    for name in acrossSecond acrossTotal acrossProof acrossEta acrossElim; do
        LEAN_PATH="$folder" "$checker" "$folder/DependentForward.olean" "$name" --lean-path
    done
    for name in wrong Wrong.all extra high; do
        rc=0
        "$checker" "$folder/DependentTests.olean" "DependentTests.$name" 2> "$tmp/error" || rc=$?
        test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    done
    echo "PASS: $checker dependent pairs, subtypes, projections and negative controls"
}
if [ -f examples/DependentForward.olean ]; then
    dependent_checks bin/lean-cache-check examples
    dependent_checks bin/lean-v5-check examples/v5
fi
peano_checks() {
    checker=$1
    folder=$2
    for name in induction parallel base step twice previous atZero blocked nested dependentStep neutral twoFamilies twoLevels; do
        "$checker" "$folder/PeanoTests.olean" "PeanoTests.$name"
    done
    for name in importedStep importedInduction importedPrior importedSucc; do
        LEAN_PATH="$folder" "$checker" "$folder/PeanoForward.olean" "$name" --lean-path
    done
    for name in binary reversed external; do
        rc=0
        "$checker" "$folder/PeanoTests.olean" "PeanoTests.$name" 2> "$tmp/error" || rc=$?
        test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    done
    echo "PASS: $checker zero, successor, recursive reduction, induction and negative controls"
}
if [ -f examples/PeanoForward.olean ]; then
    peano_checks bin/lean-cache-check examples
    peano_checks bin/lean-v5-check examples/v5
fi
variant_checks() {
    checker=$1
    folder=$2
    for name in optional absent present seqInd other empty head tail fold mapped neutral nested \
        split left right same general proofLeft proofRight multi paired alternate \
        useHead useBase stuck useLeft useRight useNone useSome; do
        "$checker" "$folder/VariantTests.olean" "VariantTests.$name"
    done
    for name in acrossMaybe acrossChain acrossFold acrossEither acrossChoice; do
        LEAN_PATH="$folder" "$checker" "$folder/VariantForward.olean" "$name" --lean-path
    done
    for name in swapped reversed tree extra high; do
        rc=0
        "$checker" "$folder/VariantTests.olean" "VariantTests.$name" 2> "$tmp/error" || rc=$?
        test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    done
    echo "PASS: $checker options, lists, sums, dependent recursion and negative controls"
}
if [ -f examples/VariantForward.olean ]; then
    variant_checks bin/lean-cache-check examples
    variant_checks bin/lean-v5-check examples/v5
fi
operation_checks() {
    checker=$1
    folder=$2
    for name in defaultAt get useUnary useBinary usePred useRel twin nested levels beta betaRel \
        betaBinary eta etaRel recPoint recDefault recUnary recBinary recPred recRel computed \
        neutral two measured compared items maybe recMeasure recCompare recWrap recFirst \
        wrapEta wrapBeta compareBeta measureBeta wrapLevels wrapNeutral compareNeutral; do
        "$checker" "$folder/OperationTests.olean" "OperationTests.$name"
    done
    for name in acrossPoint acrossUnary acrossBinary acrossPred acrossRel acrossDefault \
        acrossCompare acrossWrap acrossItems; do
        LEAN_PATH="$folder" "$checker" "$folder/OperationForward.olean" "$name" --lean-path
    done
    for name in third extra higher high; do
        rc=0
        "$checker" "$folder/OperationTests.olean" "OperationTests.$name" 2> "$tmp/error" || rc=$?
        test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    done
    echo "PASS: $checker operations, comparisons, predicates, imported containers and negative controls"
}
if [ -f examples/OperationForward.olean ]; then
    operation_checks bin/lean-cache-check examples
    operation_checks bin/lean-v5-check examples/v5
fi


dual_checks() {
    checker=$1
    folder=$2
    for name in useHas useRel useAct usePow useMap useMember useCast useOut useFn propCast \
        propOut propFn actBeta powBeta memBeta mapEta memEta twice sameLevel underBinder \
        distinct distinctMaps product recHas recRel recAct recPow recMap recMember recCast \
        recOut recFn neutral computed; do
        "$checker" "$folder/DualTests.olean" "DualTests.$name"
    done
    for name in foreignUse foreignRec acrossAct acrossMem acrossCast acrossMap; do
        LEAN_PATH="$folder" "$checker" "$folder/DualForward.olean" "$name" --lean-path
    done
    for name in reverse extra higher high; do
        rc=0
        "$checker" "$folder/DualTests.olean" "DualTests.$name" 2> "$tmp/error" || rc=$?
        test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    done
    echo "PASS: $checker two-parameter records, annotated parameters, open substitutions and negative controls"
}
if [ -f examples/DualForward.olean ]; then
    dual_checks bin/lean-cache-check examples
    dual_checks bin/lean-v5-check examples/v5
fi


alternative_checks() {
    checker=$1
    folder=$2
    for name in axis shade west center east neutral nested decide compose useCmp cmpBeta cmpRec \
        signed other either pos neg neutralSigned carry countZero useBoth usePayload underBinder functional; do
        "$checker" "$folder/AlternativeTests.olean" "AlternativeTests.$name"
    done
    for name in acrossCenter acrossAxis acrossSigned acrossBoth importedRec importedField importedOrd; do
        LEAN_PATH="$folder" "$checker" "$folder/AlternativeForward.olean" "$name" --lean-path
    done
    for name in rejectFour rejectOdd rejectMixed rejectMissing rejectRepeated rejectRecursive rejectUnknown; do
        rc=0
        "$checker" "$folder/AlternativeTests.olean" "AlternativeTests.$name" 2> "$tmp/error" || rc=$?
        test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    done
    echo "PASS: $checker three constructors, shared payloads, dependent elimination and negative controls"
}
if [ -f examples/AlternativeForward.olean ]; then
    alternative_checks bin/lean-cache-check examples
    alternative_checks bin/lean-v5-check examples/v5
fi


order_checks() {
    checker=$1
    folder=$2
    for name in start same next twice both first dependent induct trans lift fromZero anyStep atBase atStep \
        toCopy viaCopy parallel backward; do
        "$checker" "$folder/OrderTests.olean" "OrderTests.$name"
    done
    for name in localStart localStep localInduct importedInduct importedNext importedTrans importedZero; do
        LEAN_PATH="$folder" "$checker" "$folder/OrderForward.olean" "$name" --lean-path
    done
    for name in skip fixed identity one extra aliasCtor; do
        rc=0
        "$checker" "$folder/OrderTests.olean" "OrderTests.$name" 2> "$tmp/error" || rc=$?
        test "$rc" = 1 && grep -q 'unsupported or malformed term' "$tmp/error" || exit 1
    done
    echo "PASS: $checker indexed proofs, dependent induction and negative controls"
}
if [ -f examples/OrderForward.olean ]; then
    order_checks bin/lean-cache-check examples
    order_checks bin/lean-v5-check examples/v5
fi
for n in Mix Six JoinBytes; do
    bin/lean --compile-u64 "examples/$n.lean" > "$tmp/$n.s"
    cmp "$tmp/$n.s" "examples/$n.s"
    bin/lean --compile-u64-o "examples/$n.lean" "$tmp/$n.o"
    cmp "$tmp/$n.o" "examples/$n.o"
    bin/lean --disassemble-u64-o "$tmp/$n.o" > "$tmp/roundtrip.s"
    cmp "$tmp/roundtrip.s" "examples/$n.s"
    bin/lean --assemble-u64 "$tmp/roundtrip.s" "$tmp/$n-rebuilt.o"
    cmp "$tmp/$n-rebuilt.o" "examples/$n.o"
    bin/lean --compile-u64-exe "examples/$n.lean" "$tmp/$n"
    bin/lean --link-u64-o "$tmp/$n-rebuilt.o" "$tmp/$n-linked"
    cmp "$tmp/$n" "$tmp/$n-linked"
    bin/lean --link-u64-o - - < "$tmp/$n.o" > "$tmp/streamed-$n"
    cmp "$tmp/$n" "$tmp/streamed-$n"
    cmp "$tmp/$n" "examples/$n"
done
test "$(examples/Mix 7 2)" = 22
test "$(examples/Mix 2 3)" = 18446744073709551615
test "$(examples/Six 2 3 5 7 11 13)" = 184
test "$(examples/JoinBytes 18 52)" = 4660
test "$(examples/JoinBytes 4660 43981)" = 13517
rc=0
examples/Mix 18446744073709551616 0 2>"$tmp/overflow" || rc=$?
test "$rc" = 2
grep -q '^expected 2 decimal UInt64 arguments$' "$tmp/overflow"
echo 'PASS: standalone UInt64 compiler, linker and programs'
echo 'PASS: direct ELF64 objects recovered the original assembly'
echo 'PASS: UInt64 assembly reproduced all three objects byte for byte'
bin/selftest
test "$(bin/mathlib-pairing fib 100)" = 354224848179261915075
elan/elan-asm-descriptor parse leanprover/lean4:v4.19.0 | grep -q leanprover/lean4
echo "PASS: Linux x86-64 package, proofs, ELF64, arithmetic and offline descriptor"
