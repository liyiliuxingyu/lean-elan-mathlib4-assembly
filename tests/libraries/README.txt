LeanAsm 148 | Windows startup objects and libraries on both x86-64 hosts

Use a trusted copy, verify the external ZIP digest and extract to a short,
writable path. Allow 1 GiB of free space. No network or compiler is needed.
Keep the folder together. Each run creates a separate Libraries-* folder.

On Windows x64 double-click Win7-Test.cmd or run Win7-Test.cmd --batch.
The five Windows tools have passed the static PE 6.1 compatibility checks.
Execution on a Windows 7 SP1 x64 system is still needed. The test does not
launch a Windows compiler, Lean or a replacement for Windows system DLLs.

On Linux x86-64 run sh Linux.sh with coreutils or BusyBox on an executable
filesystem. If the ZIP extractor discarded the permission bits, first run
chmod +x Linux/lean-link-elf Linux/lean-reloc.

The first stage reconstructs 11 tool objects with the two local seed
programs. Windows links five Windows tools and three Linux tools. Linux
links its three Linux tools. Both regenerate the supplied assembly text.
The rebuilt lean-library then produces the 32 files in Inputs. Compare
Report.txt and the exit status. Success means four PASS lines and exit 0.

Library/ contains the full .library listings. MEMBERS.tsv lists the parent
file, original offset, name, classification, byte counts and digests.
Inspect Library/crt2.o.s for .reloc64 COFF code and relocation records.
The .import records supply the hint, type, symbol, DLL and optional alias.
These inputs are for a pinned AMD64 Windows build. The two hosts produce
identical files. They do not install the libraries on your system.

The example uses crt2.o. The verifier must reject a changed symbol note,
a legacy member header, an incorrect expected digest and an occupied path.
Changed.txt and Legacy.txt are intentionally invalid test cases.
For the full Windows bootstrapping process use LeanAsm-Library/Build.cmd.
See windows/LIBRARY.md for source builds, archive formats and limitations.
