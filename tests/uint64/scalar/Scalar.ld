/* SPDX-License-Identifier: Apache-2.0 */
/* Independent GNU ld control for a static scalar driver and its functions. */
ENTRY(_start)
PHDRS
{
  code PT_LOAD FILEHDR PHDRS FLAGS(5);
  data PT_LOAD FLAGS(6);
  stack PT_GNU_STACK FLAGS(6);
}
SECTIONS
{
  . = 0x400000 + SIZEOF_HEADERS;
  .text ALIGN(16) : { *(.text) } :code =0x90909090
  .rodata ALIGN(16) : { *(.rodata) } :code
  . = ALIGN(4096);
  .bss (NOLOAD) : { *(.bss) } :data
  /DISCARD/ : { *(.note.GNU-stack) }
}
