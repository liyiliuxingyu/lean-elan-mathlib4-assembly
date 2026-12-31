LeanAsm 147 | Rebuild both sample archives or link seven Linux programs

Use a short writable local directory on x86-64. Keep inputs together.
Use only a package from a trusted source. The checksums detect changes to
the recorded files. They do not authenticate a download on their own.

On Windows x64, double-click Win7-Test.cmd. For logs without a prompt,
run Win7-Test.cmd --batch. This uses cmd.exe, fc.exe and findstr.exe.
The seven tool programs passed a static Windows 7 x64 compatibility check.
The test still needs a real Windows 7 SP1 x64 system for confirmation.
It does not start a Windows build of Lean.

On x86-64 Linux use sh Linux.sh with coreutils, or BusyBox providing
sha256sum, mktemp and cmp. If the extractor did not restore permissions,
first run chmod +x Linux/lean-reloc Linux/lean-link-elf. Use an executable
filesystem. Each host starts from its own two small seed programs.
Every run creates a separate Repack-* directory. Check Report.txt and
the exit status. A failed run may contain intermediate results.

The short test rebuilds 17 objects. Windows links twelve programs and
compares all four supplied seeds. Linux links five Linux programs and
compares the two Linux seeds. Both also reassemble the three musl startup
objects, rebuild 14 modules per platform and export both samples again.
This exercises the archive index, drivers and original relocation order.
The reconstructed tool listings and catalogs must match byte for byte.

The large Linux kit also has Full.cmd and Full.sh. Run Full.cmd --batch
or sh Full.sh for 12120 Linux modules, 172 supporting units and seven
x86-64 musl executables in the new bin directory. Allow 20 GiB of space
for extraction and one run. Verify SHA256SUMS.txt before use. Each layout
contains fixed metadata from the reference build. Dynamic libraries are
required to run the linked programs and are not included.

On Linux, sh Smoke.sh Repack-Linux-XXXXXX /path/to/musl-sysroot
runs the linked Lean, Lake and Everything programs. Substitute the result
directory printed by your run. Shared.sha256 identifies the exact loader
and ten libraries in the sysroot. The script copies them under the required
names into a fresh directory. It checks a correct proof, a wrong proof,
C output, 264 numeric cases and a nonnumeric argument. The small test kit
does not contain these large program inputs or the Smoke.sh runner.

The .s inputs are project assembly listings with .reloc64 directives.
They require the included tools. Do not feed them directly to GNU as.
See tools/REPACK.md in the repository for construction and limitations.
