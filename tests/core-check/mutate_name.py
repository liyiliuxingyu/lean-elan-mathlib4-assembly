# SPDX-License-Identifier: Apache-2.0
"""Replace an equal-sized serialized name without changing cache layout."""
from pathlib import Path
import sys

path = Path(sys.argv[1])
old, new = (value.encode() for value in sys.argv[2:4])
assert len(old) == len(new)
data = path.read_bytes()
count = data.count(old)
assert count >= 1
path.write_bytes(data.replace(old, new))
print(count)
