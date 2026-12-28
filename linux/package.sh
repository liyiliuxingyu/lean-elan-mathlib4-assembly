#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Called by make package from the root of the repository.
set -eu
export LC_ALL=C
out=$1
name=LeanAsm-Linux-x64
tmp=$(mktemp -d "$out/.package.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
root=$tmp/$name
mkdir -p "$root/bin" "$root/elan" "$root/examples" "$root/lib"
for name1 in lean lean-u64-compile lean-cache-check lean-v5-check lean-runtime-check lean-math-check lean-object lean-assemble lean-pack; do
    cp "$out/lean4/$name1" "$root/bin/"
done
cp "$out/lean4/frontend/lean-check" "$root/bin/"
cp "$out/lean4/lean-core-check" "$root/bin/"
for name1 in selftest export-lean mathlib-pairing mathlib-olean mathlib-v5 mathlib-lgz mathlib-ltar mathlib-catalog; do
    cp "$out/mathlib4/$name1" "$root/bin/"
done
for name1 in elan elan-asm-descriptor elan-asm-proxy elan-asm-run; do
    cp "$out/elan/$name1" "$root/elan/"
done
for name1 in lean lake leanc leanchecker leanmake leanpkg elan-init; do
    ln -s elan "$root/elan/$name1"
done
for exe in "$root"/bin/* "$root"/elan/*; do
    test -x "$exe"
    test -z "$(nm -u "$exe")"
    if readelf -lW "$exe" | grep -Eq 'INTERP|DYNAMIC'; then
        echo "unexpected dynamic loader: $exe" >&2
        exit 1
    fi
done
cp "$out/lean4/liblean-asm-standalone.a" "$root/lib/"
for file in Proof Reject Mix Six JoinBytes Core; do cp "examples/$file.lean" "$root/examples/"; done
if [ -n "${CACHE_FIXTURES:-}" ]; then
    for file in CacheImportLeaf CacheImportMiddle CacheImportRoot RecordTests RecordForward; do
        cp "$CACHE_FIXTURES/$file.lean" "$CACHE_FIXTURES/$file.olean" "$root/examples/"
    done
fi
if [ -n "${RELATION_FIXTURES:-}" ]; then
    for file in RelationTests RelationForward; do
        cp "$RELATION_FIXTURES/$file.lean" "$RELATION_FIXTURES/$file.olean" "$root/examples/"
    done
fi
python3 -B linux/elf_fixture.py "$root/examples"
python3 -B tools/image_fixture.py "$root/examples"
python3 -B tools/pack_fixture.py linux "$root/examples/Library" "$root/examples/Images"
python3 -B tools/elan_fixture.py "$root/examples/Elan"
cp linux/check.sh linux/QuickStart.txt LICENSE "$root/"
if [ -n "${V5_FIXTURES:-}" ]; then
    for ext in lean olean olean.server olean.private; do
        cp "$V5_FIXTURES/PartExample.$ext" "$root/examples/"
    done
fi
if [ -n "${V5_PROOFS:-}" ]; then
    mkdir "$root/examples/v5"
    for stem in ChoiceProof RelationTests RelationForward; do
        for ext in lean olean olean.server olean.private; do
            cp "$V5_PROOFS/$stem.$ext" "$root/examples/v5/"
        done
    done
fi
copy_schemas() {
    src=$1
    stem_base=$2
    mkdir -p "$root/examples/v5"
    for stem in "${stem_base}Tests" "${stem_base}Forward"; do
        for ext in lean olean; do
            cp "$src/v2/$stem.$ext" "$root/examples/"
        done
        for ext in lean olean olean.server olean.private; do
            cp "$src/v5/$stem.$ext" "$root/examples/v5/"
        done
    done
}
if [ -n "${BRANCH_FIXTURES:-}" ]; then
    copy_schemas "$BRANCH_FIXTURES" Branch
fi
if [ -n "${WITNESS_FIXTURES:-}" ]; then
    copy_schemas "$WITNESS_FIXTURES" Witness
fi
if [ -n "${DECISION_FIXTURES:-}" ]; then
    copy_schemas "$DECISION_FIXTURES" Decision
fi
if [ -n "${NULLARY_FIXTURES:-}" ]; then
    copy_schemas "$NULLARY_FIXTURES" Nullary
fi
if [ -n "${SINGLETON_FIXTURES:-}" ]; then
    copy_schemas "$SINGLETON_FIXTURES" Singleton
fi
if [ -n "${PRODUCT_FIXTURES:-}" ]; then
    copy_schemas "$PRODUCT_FIXTURES" Product
fi
if [ -n "${DEPENDENT_FIXTURES:-}" ]; then
    copy_schemas "$DEPENDENT_FIXTURES" Dependent
fi
if [ -n "${PEANO_FIXTURES:-}" ]; then
    copy_schemas "$PEANO_FIXTURES" Peano
fi
if [ -n "${VARIANT_FIXTURES:-}" ]; then
    copy_schemas "$VARIANT_FIXTURES" Variant
fi
if [ -n "${OPERATION_FIXTURES:-}" ]; then
    copy_schemas "$OPERATION_FIXTURES" Operation
fi
if [ -n "${DUAL_FIXTURES:-}" ]; then
    copy_schemas "$DUAL_FIXTURES" Dual
fi
if [ -n "${ALTERNATIVE_FIXTURES:-}" ]; then
    copy_schemas "$ALTERNATIVE_FIXTURES" Alternative
fi
if [ -n "${ORDER_FIXTURES:-}" ]; then
    copy_schemas "$ORDER_FIXTURES" Order
fi
if [ -n "${NAT_FIXTURES:-}" ]; then
    dest="$root/examples/Nat"
    mkdir -p "$dest/Init"
    cmp tests/v5/SmallNat.lean "$NAT_FIXTURES/SmallNat.lean"
    for name_part in SmallNat.lean Lean-LICENSE.txt Lean-NOTICES.txt report.tsv; do
        cp "$NAT_FIXTURES/$name_part" "$dest/$name_part"
    done
    for ext in olean olean.server olean.private; do
        cp "$NAT_FIXTURES/SmallNat.$ext" "$dest/"
        cp "$NAT_FIXTURES/Init/Prelude.$ext" "$dest/Init/"
    done
fi
cp linux/lean-math.s "$root/examples/LeanMath.s"
cp tests/export/leaf.s "$root/examples/LeanMathTest.s"
chmod +x "$root/check.sh"
for example in Mix Six JoinBytes; do
    "$root/bin/lean" --compile-u64 "$root/examples/$example.lean" > "$root/examples/$example.s"
    "$root/bin/lean" --compile-u64-o "$root/examples/$example.lean" "$root/examples/$example.o"
    "$root/bin/lean" --link-u64-o "$root/examples/$example.o" "$root/examples/$example"
done
(
    cd "$root"
    {
        sha256sum bin/* elan/* lib/* check.sh QuickStart.txt LICENSE
        for item in examples/* examples/v5/* examples/Nat/* examples/Nat/Init/* examples/Images/* examples/Elan/* \
                    examples/Elan/Images/* examples/Library/* examples/Library/src/Demo/*; do
            if [ -f "$item" ]; then sha256sum "$item"; fi
        done
    } > SHA256SUMS
    sh ./check.sh
)
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -C "$tmp" -cf "$tmp/archive.tar" "$name"
gzip -n -9 < "$tmp/archive.tar" > "$tmp/archive.tar.gz"
mv "$tmp/archive.tar.gz" "$out/$name.tar.gz"
sha256sum "$out/$name.tar.gz"
