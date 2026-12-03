-- SPDX-License-Identifier: Apache-2.0
-- Print module and archive ID pairs computed by the pinned upstream cache implementation.
import Cache.Hashing
open Cache IO Hashing in
def main : IO Unit := CacheM.run do
  let memo ← getHashMemo {}
  for (mod, hash) in memo.hashMap.toArray do
    IO.println s!"{mod}\t{hash.asLTar}"
