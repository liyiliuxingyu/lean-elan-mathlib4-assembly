LeanAsm 149 | Reconstruct symbol tables from assembly on x86-64

Index.html is the offline interactive example in Chinese. Notices.zip
contains 933 attribution files from both complete native rebuilds, including
Elan and its dependencies, the Lean runtime and the Linux startup objects.
Keep the notices with the listings. The internal inventory covers both.

Check the external ZIP hash and extract everything into a writable folder.
Allow 150 MB of free space. Keep the package together. Each run creates a
new Symbols-* directory. No network, Python or compiler is needed.

Windows x64: double-click Win7-Test.cmd, or run Win7-Test.cmd --batch.
The Windows tools and the two examples are checked against the Windows 7
SP1 x64 static profile. A run on a real target system is still required.
Linux x86-64: run sh Linux.sh. An executable filesystem and standard shell
utilities are required. Restore permissions on the two Linux seeds with
chmod +x Linux/lean-reloc Linux/lean-link-elf if needed.

Read Report.txt in the new folder. Exit status 0 indicates success.
Boot/ contains three .reloc64 files per host. The initial assembler and
linker produce lean-symbol, which rebuilds 13 .typed64 tool objects.
The second lean-symbol must match the first one. Both hosts verify all
24 example listings. Only the Windows host links the Windows executables.
Linux and Windows both link the Linux programs. The scripts execute
only the examples for the local host.

Open Windows/Original.s and Windows/Swapped.s side by side. Only the
string offsets and comments of two .coffsym lines change. Compare the
two .elfsym lines in the corresponding Linux files. The caller Main.s
and both function bodies remain identical. Each linked program computes
all eight cases of one Boolean function. The exit codes 150 and 232
encode the sum bits and carry bits, respectively. These are expected
program results. Run the test script to interpret them automatically.

Basic.s contains the full reference Mathlib.Data.Bool.Basic module object
from the C compilation experiment. The smaller Original.s uses two
extracted function bodies. Swapped.s is a controlled demonstration.
The six negative checks cover stale symbol indices, incorrect annotations,
an old format, a truncated line, a mismatched object and overwriting a file.

For a manual Windows example use lean-symbol.exe from the new Windows
subdirectory. From this package directory, supply a fresh destination.
    lean-symbol.exe build Windows/Original.s New.o
    lean-symbol.exe dump New.o New.s
    lean-symbol.exe check New.o Windows/Original.s
The Linux executable has the same arguments. Always use trusted inputs.
