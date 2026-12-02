#!/bin/sh
# Usage: LEAN=/path/to/lean sh replay-mathlib-kernel.sh RESULTS.tsv MATHLIB_CHECKOUT
# Requires a built Mathlib c44e0c8ee63ca166450922a373c7409c5d26b00b checkout,
# its locked package dependencies, and Lean 4.19.0 with its matching lake and leanc.
# For a separately unpacked cache, set MATHLIB_OLEAN_ROOT to the directory
# containing Mathlib.olean and Mathlib/. It precedes the Lake package paths.
# Set KERNEL_MODULE_BATCH to a positive number to import only the selected
# modules and their dependencies, in separate processes of at most that many
# root modules each. The default (0) imports the entire pinned Mathlib once.
# RESULTS.tsv has three tab-separated columns: module, status, canonical name.
# Only verified-relative and verified-closed request kernel checks. Repeated
# module/name pairs request one check. The environment imports the pinned
# Mathlib and its dependencies; each new declaration is checked independently.
set -eu
if [ "$#" != 2 ]; then
    echo 'Usage: LEAN=/path/to/lean sh replay-mathlib-kernel.sh RESULTS.tsv MATHLIB_CHECKOUT' >&2
    exit 2
fi
batch=${KERNEL_MODULE_BATCH:-0}
case "$batch" in
    0) ;;
    ''|*[!0-9]*|0*) echo 'KERNEL_MODULE_BATCH must be 0 or a positive decimal integer' >&2; exit 2 ;;
esac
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
    (wanted : Std.HashSet String) (fresh : Name) (deferred : Option IO.FS.Handle) : IO Nat := do
  let mut accepted := 0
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
    | .ok _ => accepted := accepted + 1
    | .error ex =>
      if let some file := deferred then file.putStrLn s!"{mod}\t{name}"
      else
        let msg ← ex.toMessageData {} |>.toString
        throw (IO.userError s!"{mod}: kernel rejected {name}: {msg}")
    found := found.insert name
  for name in wanted do
    unless found.contains name do throw (IO.userError s!"{mod}: missing theorem {name}")
  return accepted

-- Re-read one raw module at a time. No expression or string backed by its
-- compacted region escapes checkModule.
unsafe def checkFile (env : Environment) (mod : Name) (wanted : Std.HashSet String)
    (fresh : Name) (deferred : Option IO.FS.Handle) : IO Nat := do
  unless deferred.isSome || (env.getModuleIdx? mod).isSome do
    throw (IO.userError s!"{mod} is absent from the imported Mathlib environment")
  let file ← findOLean mod
  let (data, region) ← readModuleData file
  try checkModule env mod data wanted fresh deferred finally region.free

-- Keep the single imported environment alive until every module is checked
-- and the result has been flushed. A last-use decrement can otherwise walk
-- the entire imported environment before the success line becomes visible.
@[noinline] unsafe def checkAll (env : @& Environment) (modules : Array Name)
    (queries : Std.HashMap Name (Std.HashSet String)) (deferred : Option IO.FS.Handle) : IO Unit := do
  let mut index := 0
  while env.contains (.num `ReplayMathlibKernelFresh index) do index := index + 1
  let fresh := .num `ReplayMathlibKernelFresh index
  let mut count := 0
  let mut completed := 0
  for mod in modules do
    let wanted := queries[mod]!
    let n ← checkFile env mod wanted fresh deferred
    count := count + n
    completed := completed + 1
    if completed % 128 == 0 || completed == modules.size then IO.eprintln s!"kernel-checked {completed}/{modules.size} modules"
  let out ← IO.getStdout
  if let some file := deferred then
    file.flush
    out.putStrLn s!"init-checked {count}"
  else
    out.putStrLn s!"kernel-checked {count} original theorem types and proofs across {modules.size} modules"
  out.flush
  -- This process owns the module mappings. Exit after the successful write,
  -- leaving their reclamation to Linux when it closes the address space.
  IO.Process.exit 0

unsafe def main (args : List String) : IO Unit := do
  let [path, scope, residualPath] := args | throw (IO.userError "expected target list, scope, and fallback path")
  let mut modules : Array Name := #[]
  let mut queries : Std.HashMap Name (Std.HashSet String) := {}
  for ln in ← IO.FS.lines path do
    let [moduleName, name] := ln.splitOn "\t" | throw (IO.userError "malformed target")
    let mod := moduleName.toName
    unless queries.contains mod do modules := modules.push mod
    queries := queries.insert mod ((queries[mod]?.getD {}).insert name)
  initSearchPath (← findSysroot)
  let deferred ← if scope == "init" then some <$> IO.FS.Handle.mk residualPath .write else pure none
  let roots : Array Import := if scope == "all" then #[{module := `Mathlib}]
    else if scope == "init" then #[{module := `Init}]
    else modules.map (fun name => {module := name})
  IO.eprintln s!"loading the pinned environment ({scope}, {roots.size} import roots)"
  withImportModules roots {} (fun env => checkAll env modules queries deferred) 0
LEAN

# Lake supplies the checkout and package paths, including external dependencies.
# Run in the checkout because Lake may return cwd-relative search paths.
export PATH="$prefix/bin:$PATH"
export LEAN_SYSROOT="$prefix"
export LD_LIBRARY_PATH="$prefix/lib/lean${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
(
    cd "$scratch"
    "$prefix/bin/lean" --c=Check.c ReplayMathlibKernel.lean
    "$prefix/bin/leanc" -leanshared -O2 -o check Check.c -lleanshared
)
# Resolve Lake's package paths once; its search path entries may be relative.
lake_env=$("$prefix/bin/lake" env printenv LEAN_PATH)
export LEAN_PATH="${extra:+$extra:}$lake_env"
if [ "$batch" = 0 ]; then
    "$scratch/check" "$scratch/selected" all "$scratch/unused"
    exit 0
fi

# Check the original terms against the smaller Init environment first.
# Retry every rejected item with its source module and its real dependencies.
"$scratch/check" "$scratch/selected" init "$scratch/deferred" > "$scratch/initial"
cat "$scratch/initial"
awk -F '\t' -v n="$batch" -v dir="$scratch" '
    !($1 in bucket) { count += 1; bucket[$1] = int((count - 1) / n) + 1 }
    { file = sprintf("%s/group-%08d", dir, bucket[$1]); print >> file; close(file) }
' "$scratch/deferred"
: > "$scratch/summary"
for group in "$scratch"/group-*; do
    [ -f "$group" ] || continue
    "$scratch/check" "$group" selected "$scratch/unused" > "$scratch/last"
    cat "$scratch/last"
    cat "$scratch/last" >> "$scratch/summary"
done

awk -F '\t' '!seen[$0]++ { pairs++ }; !mods[$1]++ { modules++ }
     END { print pairs+0, modules+0 }' "$scratch/selected" > "$scratch/expected"
read -r pairs modules < "$scratch/expected"
initial=$(awk '$1 == "init-checked" && NF == 2 && $2 ~ /^[0-9]+$/ { n++; v=$2 }
               END { if (n != 1) exit 1; print v }' "$scratch/initial")
deferred=$(wc -l < "$scratch/deferred")
rechecked=$(awk 'NF != 10 || $1 != "kernel-checked" || $3 != "original" || $10 != "modules" {exit 1}
                 { count += $2 } END { print count+0 }' "$scratch/summary")
test "$rechecked" -eq "$deferred"
test "$((initial + rechecked))" -eq "$pairs"
echo "kernel-checked $pairs original theorem types and proofs across $modules modules in total"
