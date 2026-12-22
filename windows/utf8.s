# SPDX-License-Identifier: Apache-2.0
# A PE resource directory with one RT_MANIFEST (24), ID 1, language 0x0409.
# Keep narrow startup arguments and environment strings in UTF-8 on modern
# Windows. This resource is only used by the modern Lean toolchain.
.section .rsrc,"dr"
.balign 4
.Lroot:
    .long 0, 0
    .short 0, 0, 0, 1
    .long 24, 0x80000000 + (.Ltype - .Lroot)
.Ltype:
    .long 0, 0
    .short 0, 0, 0, 1
    .long 1, 0x80000000 + (.Lid - .Lroot)
.Lid:
    .long 0, 0
    .short 0, 0, 0, 1
    .long 0x409, .Lentry - .Lroot
.Lentry:
    .rva .Lxml
    .long .Lend - .Lxml, 65001, 0
.Lxml:
    .ascii "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>\n"
    .ascii "<assembly xmlns=\"urn:schemas-microsoft-com:asm.v1\" manifestVersion=\"1.0\">\n"
    .ascii "  <application xmlns=\"urn:schemas-microsoft-com:asm.v3\">\n"
    .ascii "    <windowsSettings>\n"
    .ascii "      <activeCodePage xmlns=\"http://schemas.microsoft.com/SMI/2019/WindowsSettings\">UTF-8</activeCodePage>\n"
    .ascii "    </windowsSettings>\n"
    .ascii "  </application>\n"
    .ascii "</assembly>\n"
.Lend:
.balign 4
