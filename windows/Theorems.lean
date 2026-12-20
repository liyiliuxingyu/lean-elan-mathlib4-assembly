-- SPDX-License-Identifier: Apache-2.0
-- Use the reference runtime to enumerate the pinned modules independently.
import Lean
open Lean

def main (files : List String) : IO Unit := do
  for file in files do
    let (data, _) ← readModuleData file
    for info in data.constants do
      if let .thmInfo val := info then
        IO.println s!"{file}\t{val.name.toString false}"
