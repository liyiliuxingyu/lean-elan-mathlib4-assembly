LeanAsm 151 | Windows and Linux x86-64 | .field64

Extract the whole package to a short writable path. Leave 9 GB free for
each target. Check the archive SHA-256 first. Keep Notices.zip and LICENSE.
Generated objects do not need to be placed inside this package.

Index.html searches the catalog and contains the Mathlib.Data.Bool.Basic
example. Select or drop a local .s or .o to compare it with the catalog.
Use a modern browser. File matching is local, without a web service.
No browser is required to assemble or run the sample checks.

The target indicates what an object can be linked with. The host specifies
which assembler to use. Both included tools support both targets.

Windows x64
  Win7-Test.cmd checks the sample inputs in both directions.
  For one file drag a trusted .s onto Rebuild.cmd and compare SHA256.txt
  in the newly created folder with the reference digest in the index.
  Windows 7 SP1 x64 compatibility has only been checked statically.
  Run Win7-Test.cmd on that OS to check the actual machine.

Linux x86-64
  Run sh Linux.sh from a writable, executable filesystem.
  If needed first run chmod +x Tools/Linux/lean-fields.
  Run sha256sum -c SHA256SUMS.txt to verify the unpacked files.

Single-file examples from this directory, with fresh output names
  Tools/Linux/lean-fields build Modules/07355.s New.o
  Tools/Linux/lean-fields check New.o Modules/07355.s
  Tools/Linux/lean-fields dump New.o New.s
On Windows substitute Tools\Windows\lean-fields.exe.

For a full restore use tools/table_restore.py from the stage 151 or later
repository, with Python 3.10 or newer, a trusted package and a separate
output folder. Catalog.tsv contains the original and listing hashes.
The bundled tests cover examples only. Exit status 0 indicates success.

The source contains instructions, headers, section fields, symbols, fixups
and typed data directives. Literal integers preserve bytes without implying
an original source type. Compressed data retain the compressed form. The
.o files are relocatable and still require the matching linker and inputs.
