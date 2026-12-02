#!/bin/sh
# Usage: LEAN=/path/to/lean sh replay-mathlib-kernel.sh RESULTS.tsv MATHLIB_CHECKOUT
# Requires a built Mathlib c44e0c8ee63ca166450922a373c7409c5d26b00b checkout,
# its locked package dependencies, and Lean 4.19.0 with its matching lake and leanc.
# For a separately unpacked cache, set MATHLIB_OLEAN_ROOT to the directory
# containing Mathlib.olean and Mathlib/. It precedes the Lake package paths.
# RESULTS.tsv has three tab-separated columns: module, status, canonical name.
# Only verified-relative and verified-closed request kernel checks. Repeated
# module/name pairs request one check. The environment imports the pinned
# Mathlib and its dependencies; each new declaration is checked independently.
set -eu
if [ "$#" != 2 ]; then
    echo 'Usage: LEAN=/path/to/lean sh replay-mathlib-kernel.sh RESULTS.tsv MATHLIB_CHECKOUT' >&2
    exit 2
fi
results=$(realpath -- "$1")
workspace=$(realpath -- "$2")
extra=
if [ -n "${MATHLIB_OLEAN_ROOT:-}" ]; then
    extra=$(realpath -- "$MATHLIB_OLEAN_ROOT")
    test -d "$extra"
fi
lean=${LEAN:-lean}
case "$lean" in */*) lean=$(realpath -- "$lean") ;; esac
cd "$workspace"
if [ "$("$lean" --githash)" != 6caaee842e9495688c1567e78c0e68dbb96942aa ]; then
    echo 'Lean 4.19.0 is required' >&2
    exit 2
fi
if [ "$(git rev-parse HEAD)" != c44e0c8ee63ca166450922a373c7409c5d26b00b ]; then
    echo 'Mathlib c44e0c8ee63ca166450922a373c7409c5d26b00b is required' >&2
    exit 2
fi
prefix=$("$lean" --print-prefix)
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 1' HUP INT TERM
awk -F '\t' '
    NF != 3 || !length($1) || !length($2) || !length($3) {
        print "malformed TSV at line " NR > "/dev/stderr"; exit 2
    }
    $2 == "verified-relative" || $2 == "verified-closed" { print $1 FS $3 }
' "$results" > "$scratch/selected"

cat > "$scratch/ReplayMathlibKernel.lean" <<'LEAN'
import Lean
open Lean

-- Resolve against the module's own stored theorem values. Lean's default
-- presentation shortens some macro-scoped names, so compare escaped, fully
-- qualified components before examining the type or proof.
def checkModule (env : Environment) (mod : Name) (d : ModuleData)
    (wanted : Std.HashSet String) (fresh : Name) : IO Unit := do
  let mut found : Std.HashSet String := {}
  for ci in d.constants do
    let .thmInfo t := ci | continue
    let name := t.name.toStringWithSep "." true
    unless wanted.contains name do continue
    if found.contains name then throw (IO.userError s!"{mod}: ambiguous name {name}")
    if t.value.getUsedConstantsAsSet.contains t.name || t.type.getUsedConstantsAsSet.contains t.name then
      throw (IO.userError s!"{mod}: direct self-reference in {name}")
    let decl := Declaration.thmDecl { t with name := fresh, all := [fresh] }
    match env.addDeclCore 0 decl none true with
    | .ok _ => found := found.insert name
    | .error ex =>
      let msg ← ex.toMessageData {} |>.toString
      throw (IO.userError s!"{mod}: kernel rejected {name}: {msg}")
  for name in wanted do
    unless found.contains name do throw (IO.userError s!"{mod}: missing theorem {name}")

-- Re-read one raw module at a time. No expression or string backed by its
-- compacted region escapes checkModule.
unsafe def checkFile (env : Environment) (mod : Name) (wanted : Std.HashSet String)
    (fresh : Name) : IO Unit := do
  unless (env.getModuleIdx? mod).isSome do
    throw (IO.userError s!"{mod} is absent from the imported Mathlib environment")
  let file ← findOLean mod
  let (data, region) ← readModuleData file
  try checkModule env mod data wanted fresh finally region.free

-- Keep the single imported environment alive until every module is checked
-- and the result has been flushed. A last-use decrement can otherwise walk
-- the entire imported environment before the success line becomes visible.
@[noinline] unsafe def checkAll (env : @& Environment) (modules : Array Name)
    (queries : Std.HashMap Name (Std.HashSet String)) : IO Unit := do
  let mut index := 0
  while env.contains (.num `ReplayMathlibKernelFresh index) do index := index + 1
  let fresh := .num `ReplayMathlibKernelFresh index
  let mut count := 0
  let mut completed := 0
  for mod in modules do
    let wanted := queries[mod]!
    checkFile env mod wanted fresh
    count := count + wanted.size
    completed := completed + 1
    if completed % 128 == 0 || completed == modules.size then IO.eprintln s!"kernel-checked {completed}/{modules.size} modules"
  let out ← IO.getStdout
  out.putStrLn s!"kernel-checked {count} original theorem types and proofs across {modules.size} modules"
  out.flush
  -- This process owns the module mappings. Exit after the successful write,
  -- leaving their reclamation to Linux when it closes the address space.
  IO.Process.exit 0

unsafe def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected filtered target list")
  let mut modules : Array Name := #[]
  let mut queries : Std.HashMap Name (Std.HashSet String) := {}
  for ln in ← IO.FS.lines path do
    let [moduleName, name] := ln.splitOn "\t" | throw (IO.userError "malformed target")
    let mod := moduleName.toName
    unless queries.contains mod do modules := modules.push mod
    queries := queries.insert mod ((queries[mod]?.getD {}).insert name)
  initSearchPath (← findSysroot)
  IO.eprintln "loading the pinned Mathlib environment"
  withImportModules #[{module := `Mathlib}] {} (fun env => checkAll env modules queries) 0
LEAN

# Lake supplies the checkout and package paths, including external dependencies.
# Run in the checkout because Lake may return cwd-relative search paths.
export PATH="$prefix/bin:$PATH"
export LEAN_SYSROOT="$prefix"
(
    cd "$scratch"
    "$prefix/bin/lean" --c=Check.c ReplayMathlibKernel.lean
    "$prefix/bin/leanc" -O2 -o check Check.c
)
"$prefix/bin/lake" env sh -c '
    if [ -n "$1" ]; then export LEAN_PATH="$1${LEAN_PATH:+:$LEAN_PATH}"; fi
    exec "$2" "$3"
' sh "$extra" "$scratch/check" "$scratch/selected"
