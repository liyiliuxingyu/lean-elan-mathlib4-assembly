LeanAsm 167    |    Closure calls on x86-64
============================================

Open Index.html in a current browser to trace an individual function.
The page is offline and uses DecompressionStream. It includes the exact
C, object and assembly bytes. Select Windows or Linux. Use the linked
view to see each call displacement in the corresponding runtime test
program. The original .o downloads keep the relocation placeholders.

Windows x64
-----------
Unzip into a new writable directory. Start Win7-Test.cmd or Pick.cmd.
Pick.cmd works without a browser. Try 3290 to follow a projected field
across the release of its parent and then two closure applications.
Try 7480 for seven calls, or 1516 for a 16-argument closure.

Win7-Test.cmd rebuilds both compilers, runs the 20 console probes,
checks an unsafe example and regenerates 1,471 functions per ABI.
For the full 9,663-function round in a Command Prompt, run

    Win7-Test.cmd --batch --full

The console applications target Windows 7 SP1 x64. The import checks
and the Windows 11 host run cannot certify a Windows 7 installation.
Keep the resulting Check-* folder, especially Report.txt, if reporting
a problem. Each invocation requires a new output folder. Allow at least
400 MiB of working space. No installed Lean, C compiler or Python is
required to run these checks.

Linux x86-64
------------
From the extracted directory, run

    sh Linux.sh

The compiler and probes are static. Use a shell with sha256sum, cmp,
dirname, mktemp and standard Unix utilities. If the ZIP extractor lost
executable bits, restore them using chmod +x Linux/* first.

Test scope
----------
Each direct and reassembled test executable uses a controlled runtime
that checks arguments, return values, stack alignment and reference
counts. Windows also includes two C builds with Clang and GCC. Each
build covers 96,630 trials and 123,830 observed closure calls. These
are test fixtures, not a general implementation of the Lean runtime.

Evidence/ contains indexes and hashes for a second experiment. There
the project linked every function with Lean's real allocator and
application runtime, using constructed fields and closures. The two
platforms each passed 19,326 trials per build. Those larger runtime
executables are separate from this compatibility kit. Evidence does
not claim a proof of the mathematical results of those functions.

The input is a single trusted generated C definition in the supported
subset. The resulting object requires the corresponding x86-64 ABI,
matching Lean headers and runtime, and correctly typed callers. This
is not an arbitrary C compiler, decompiler or proof checker.

Library.tsv contains the module and exact symbol for each row from
0 through 9662. Files in C/ contain up to 512 records, each with
a little-endian 32-bit byte length followed by the original C bytes.
The Source/ directory contains the compiler and optional developer
tests. To reproduce the full experiment use the repository guide
tools/C-APPLY.md and the matching ABI inputs listed there.
