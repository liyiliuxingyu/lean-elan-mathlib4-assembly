-- SPDX-License-Identifier: Apache-2.0
-- Negative fixture only. One direct use contrasts with a reference to that theorem.
module
public section
namespace AssemblyV5
theorem containsHole : True := sorryAx True false
theorem refersToHole : True := containsHole
end AssemblyV5
