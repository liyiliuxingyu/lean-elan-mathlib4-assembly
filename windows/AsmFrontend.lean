-- SPDX-License-Identifier: Apache-2.0
module
import all Lean.Shell
open Lean

namespace AsmFrontend
def parse (args : List String) (opts : ShellOptions) : EIO UInt32 (List String × ShellOptions) := do
  match args with
  | [] => return ([], opts)
  | x :: xs =>
    if x == "--run" then
      if xs.isEmpty then throw 2
      return (xs, ← opts.process 'r' none)
    if x == "--version" || x == "-v" then
      return (xs, ← opts.process 'v' none)
    if x == "--githash" then
      return (xs, ← opts.process 'g' none)
    if x == "--stdin" then return ← parse xs (← opts.process 'I' none)
    if x == "--short-version" || x == "-V" then return (xs, ← opts.process 'V' none)
    if x == "--" then return (xs, opts)
    if x == "-o" || x == "-c" || x == "-i" || x == "-R" then
      match xs with
      | [] => throw 2
      | y :: ys => return ← parse ys (← opts.process (x.toList[1]!) (some y))
    if x.startsWith "-" then throw 2
    if !xs.isEmpty then throw 2
    return (args, opts)
end AsmFrontend

public def main (args : List String) : IO UInt32 := do
  if args == ["--help"] || args == ["-h"] then
    IO.println "asm-lean [--version | --short-version | --githash | --run FILE ... | [-o FILE] [-i FILE] [-c FILE] [-R DIR] (SOURCE | --stdin)]"
    return 0
  if args.isEmpty then
    IO.eprintln "asm-lean: use --help for usage"
    return 2
  let result ← (AsmFrontend.parse args (mkShellOptions ())).toBaseIO
  match result with
  | .error c =>
    if c == 2 then IO.eprintln "asm-lean: unsupported option or missing argument"
    return c
  | .ok (files, opts) =>
    let sysroot := (← IO.getEnv "LEAN_SYSROOT").getD (← getBuildDir).toString
    initSearchPath sysroot
    -- Like the official CLI, this runs initializers. Use trusted inputs only.
    unsafe enableInitializersExecution
    shellMain files opts
