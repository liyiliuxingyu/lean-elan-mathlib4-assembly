LeanAsm 150 | All ordinary AMD64 objects for the selected target

Compare the external ZIP SHA-256 before extracting to a short writable
directory. Allow 9 GB of free space per target. Keep Notices.zip with the
listings. It includes the license and attribution files for both targets.

Open Index.html offline to search by module, original unit, file path or
digest. Catalog.tsv contains the complete numerical inventory. Modules/
uses the same five-digit IDs for both targets. Each member of a library
is identified by its original byte offset as well as its name.

Each .s is a .table64 listing accepted by the supplied lean-table. It keeps
instruction boundaries, relocation fields, symbols, auxiliaries, object and
section headers, and the original string table. The remaining .hex regions
are non-executable data and padding. A rebuilt .o is a relocatable object.
It still needs a matching linker and dependencies to become a program.
Use only trusted inputs.

Windows x64
  Double-click Win7-Test.cmd to check representative listings. The two
  tools have been checked against the Windows 7 SP1 x64 static profile.
  A run on that system is still needed. For just one .s file drag it onto
  Rebuild.cmd. Each run writes to a fresh object folder. Compare the
  SHA-256 shown there with the object digest in the index.

Linux x86-64
  Run sh Linux.sh. If necessary first run chmod +x Tools/Linux/lean-table.
  For a full check of all files run sha256sum -c SHA256SUMS.txt immediately
  after extraction.

Both hosts can use either target package. Example commands for Linux
  Tools/Linux/lean-table build Modules/07355.s Example.o
  Tools/Linux/lean-table check Example.o Modules/07355.s
  Tools/Linux/lean-table dump Example.o Example.s

On Windows use Tools\Windows\lean-table.exe with the same arguments.
The sample scripts check both directions and test two expected failures.
Their return code is 0 on success. See Report.txt in the new output folder.
Short DLL import records remain available in the stage 148 library kit.
