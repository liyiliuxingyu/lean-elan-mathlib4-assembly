#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# Install the assembly tools and use the project proxy and selected toolchain.
set -eu
manager=$(realpath "$1")
checker=$(realpath "$2")
compiler=$(realpath "$3")
combined=$(realpath "$4")
fixtures=$(CDPATH= cd -- "$(dirname -- "$0")/../uint64/modules" && pwd)
proxy=$(dirname "$manager")/lean
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
trap 'exit 1' HUP INT TERM

package=lean-4.19.0-linux
encoded=leanprover--lean4---v4.19.0
mkdir -p "$w/payload/$package/bin" "$w/archives" "$w/project/nested" "$w/path" "$w/home"
cp "$combined" "$w/payload/$package/bin/lean"
cp "$checker" "$w/payload/$package/bin/lean-check"
cp "$compiler" "$w/payload/$package/bin/lean-u64-compile"
tar --format=ustar -C "$w/payload" -cf "$w/archives/$encoded.tar" "$package"
isolated() {
    env -i HOME="$w/home" ELAN_HOME="$w/elan" ELAN_DIST_ARCHIVE_DIR="$w/archives" \
        PATH="$w/path" "$@"
}
isolated "$manager" toolchain install 4.19.0
test -x "$w/elan/toolchains/$encoded/bin/lean"
cmp "$combined" "$w/elan/toolchains/$encoded/bin/lean"
rm -rf "$w/payload" "$w/archives/$encoded.tar"
isolated "$manager" toolchain install 4.19.0
printf '%s\n' 'leanprover/lean4:v4.19.0' > "$w/project/lean-toolchain"
cd "$w/project/nested"
echo 'theorem portInstalledOk (p : Prop) : p → p := fun h => h' > Good.lean
echo 'theorem portInstalledBad (p q : Prop) (h : p) : q := h' > Bad.lean
isolated "$proxy" Good.lean > good.out 2> good.err
test ! -s good.out
test ! -s good.err
rc=0
isolated "$proxy" Bad.lean > bad.out 2> bad.err || rc=$?
test "$rc" = 1
test ! -s bad.out
grep -q 'proof type mismatch' bad.err
echo 'The installed assembly toolchain accepted and rejected the expected Lean sources.'

# The same installed lean must accept native dependent terms via stdin and
# reject a wrong proof in a file, without any other programs on PATH.
printf '%s\n' 'example (A : Type) (x : A) : A := x' | isolated "$proxy" -
printf '%s\n' 'example (A : Type) (x : A) : A := A' > wrong-core.lean
rc=0
isolated "$proxy" wrong-core.lean > wrong.out 2> wrong.err || rc=$?
test "$rc" = 1
test ! -s wrong.out
grep -q 'proof type mismatch' wrong.err

# Restricted frontend reads the checked-in Lean program, emits GNU assembly and runs without Lean.
cp "$fixtures/bit-pack.lean" pack.lean
isolated "$manager" run 4.19.0 lean-u64-compile pack.lean > pack.s
isolated "$proxy" --compile-u64 pack.lean > unified.s
cmp pack.s unified.s
as --64 -o pack.o pack.s
cat > start.s <<'ASM'
.intel_syntax noprefix
.text
.globl _start
_start:
    mov edi, 4660
    mov esi, 43981
    call lean_u64_eval
    xor edi, edi
    cmp rax, 52532
    setne dil
    mov eax, 60
    syscall
.section .note.GNU-stack,"",@progbits
ASM
as --64 -o start.o start.s
ld -m elf_x86_64 -o standalone start.o pack.o
isolated ./standalone
printf '%s\n' 'def portWrong : UInt64 := 1 <<< 8' > invalid-word.lean
rc=0
isolated "$manager" run 4.19.0 lean-u64-compile invalid-word.lean > invalid.s 2> invalid.err || rc=$?
test "$rc" = 1
test ! -s invalid.s
test -s invalid.err
echo 'Installed assembly compiler generated a working native ELF and rejected the ill-typed shift.'
