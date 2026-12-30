-- SPDX-License-Identifier: Apache-2.0
import Cache.IO

def main : IO Unit := do
  let present ← Cache.IO.isMathlibRoot
  IO.println (if present then 1 else 0)
