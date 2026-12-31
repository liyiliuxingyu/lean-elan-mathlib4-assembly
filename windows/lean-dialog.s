# SPDX-License-Identifier: Apache-2.0
# Compile this project's UTF-8 DIALOGEX source and manifest to an AMD64
# COFF resource object. Same parser on the Windows and Linux hosts.
.intel_syntax noprefix
.equ PIE_TEXT_OUTPUT,1
.equ RC_LIMIT,65536
.equ RC_OUTPUT,327680
.ifdef WIN64
.section .rdata,"dr"
.else
.section .rodata
.endif
rc_help:
    .ascii "Usage: lean-dialog --field   STUDIO.rc APP.manifest NEW.o\n"
    .ascii "       lean-dialog --classic STUDIO.rc APP.manifest NEW.o\n"
    .ascii "Compile one trusted LeanAsm dialog and a manifest into AMD64 COFF.\n"
    .asciz "Supports the project's RC subset only. No includes or commands are executed.\n"
rc_ok:     .asciz "PASS - compiled the dialog and manifest as an AMD64 resource object.\n"
rc_open:   .asciz "Cannot read a nonempty input of at most 64 KiB.\n"
rc_out:    .asciz "Cannot write output. Use a new file in a writable directory.\n"
rc_error:  .asciz "Unsupported script, invalid UTF-8 label or inconsistent resource fields.\n"
rc_full:   .asciz "Out of memory or dialog is too large.\n"
rc_arg1:   .asciz "--field"
rc_arg2:   .asciz "--classic"
rc_arg3:   .asciz "--help"

# The spelling of the includes is checked but the compiler takes no paths
# from this file. Both input paths come directly from the command line.
rc_pragma:   .asciz "#pragma code_page(65001)"
rc_include:  .asciz "#include <windows.h>"
rc_language: .asciz "LANGUAGE LANG_NEUTRAL, SUBLANG_NEUTRAL"
rc_manifest: .asciz "1 RT_MANIFEST \"application.manifest\""
rc_dialog:   .asciz "100 DIALOGEX"
rc_style:    .asciz "STYLE"
rc_if:       .asciz "#ifdef FIELD_DRIVER"
rc_else:     .asciz "#else"
rc_endif:    .asciz "#endif"
rc_caption:  .asciz "CAPTION"
rc_font:     .asciz "FONT"
rc_begin:    .asciz "BEGIN"
rc_end:      .asciz "END"

# Keyword, bit, use mask (dialog 1, static 2, edit 4, button 8).
.macro rc_flag name, bits, uses
    .asciz "\name"
    .long \bits,\uses
.endm
rc_flags:
    rc_flag DS_CENTER,         0x00000800,1
    rc_flag DS_SETFONT,        0x00000040,1
    rc_flag WS_THICKFRAME,     0x00040000,1
    rc_flag WS_MAXIMIZEBOX,    0x00010000,1
    rc_flag WS_MINIMIZEBOX,    0x00020000,1
    rc_flag WS_POPUP,          0x80000000,1
    rc_flag WS_CAPTION,        0x00c00000,1
    rc_flag WS_SYSMENU,        0x00080000,1
    rc_flag SS_NOPREFIX,       0x00000080,2
    rc_flag ES_MULTILINE,      0x00000004,4
    rc_flag ES_WANTRETURN,     0x00001000,4
    rc_flag ES_READONLY,       0x00000800,4
    rc_flag ES_AUTOVSCROLL,    0x00000040,4
    rc_flag ES_AUTOHSCROLL,    0x00000080,4
    rc_flag WS_HSCROLL,        0x00100000,4
    rc_flag WS_VSCROLL,        0x00200000,4
    rc_flag WS_TABSTOP,        0x00010000,14
    .byte 0

# Built-in class ordinal, default style, explicit-style base, use mask.
.macro rc_control name, class, style, base, uses
    .asciz "\name"
    .long \class,\style,\base,\uses
.endm
rc_controls:
    rc_control LTEXT,         0x82,0x50020000,0x50000000,2
    rc_control RTEXT,         0x82,0x50020002,0x50000002,2
    rc_control EDITTEXT,      0x81,0x50810000,0x50810000,4
    rc_control PUSHBUTTON,    0x80,0x50010000,0x50000000,8
    rc_control DEFPUSHBUTTON, 0x80,0x50010001,0x50000001,8
    rc_control GROUPBOX,      0x80,0x50000007,0x50000007,8
    rc_control AUTOCHECKBOX,  0x80,0x50010003,0x50000003,8
    .byte 0

.balign 4
rc_header:
    .short 0x8664,1
    .long 0,0,1
    .short 0,4
    .ascii ".rsrc\0\0\0"
    .long 0,0,0,60,0,0
    .short 2,0
    .long 0x40300040
.include "windows/dialog-tree.inc"
.if (.-rc_header)!=188
.error "bad AMD64 resource object layout"
.endif
rc_footer:
    .long 128,0
    .short 3
    .long 144,0
    .short 3
    .ascii ".rsrc\0\0\0"
    .long 0
    .short 1,0
    .byte 3,0
    .long 4
.set RC_TAIL,.-rc_footer

.bss
.balign 16
rc_args:    .skip 8
rc_xml:     .skip 8
rc_xmlsize: .skip 4
rc_field:   .skip 4
rc_seen:    .skip 8192
# A sentinel and fixed look-ahead space follow the 64 KiB script.
rc_script:  .skip RC_LIMIT+128
.balign 16
rc_file:    .skip RC_OUTPUT
.set rc_tree,rc_file+60
.set rc_dlg,rc_tree+160

.text
.include "linux/pie-io.inc"

# Option check. RDI is ASCII. The host argument in RSI may use UTF-16.
.Lrc_option:
    xor eax,eax
.ifdef WIN64
    lodsw
.else
    lodsb
.endif
    cmp eax,127
    ja .Lrc_no
    cmp al,[rdi]
    jne .Lrc_no
    inc rdi
    test eax,eax
    jnz .Lrc_option
    ret
.Lrc_no:
    or eax,1
    ret

.Lpie_main:
    cld
    mov [rip+rc_args],rsi
    cmp edi,2
    jne .Lrc_arguments
    mov rsi,[rsi+8]
    lea rdi,[rip+rc_arg3]
    call .Lrc_option
    jnz .Lpie_usage
    xor ebx,ebx
    lea rsi,[rip+rc_help]
    jmp .Lpie_exit
.Lrc_arguments:
    cmp edi,5
    jne .Lpie_usage
    mov rsi,[rsi+8]
    lea rdi,[rip+rc_arg1]
    call .Lrc_option
    jne .Lrc_classic
    mov dword ptr [rip+rc_field],1
    jmp .Lrc_load
.Lrc_classic:
    mov rsi,[rip+rc_args]
    mov rsi,[rsi+8]
    lea rdi,[rip+rc_arg2]
    call .Lrc_option
    jnz .Lpie_usage
.Lrc_load:
    mov rax,[rip+rc_args]
    mov rdi,[rax+16]
    mov esi,RC_LIMIT
    call .Lpie_load
    lea rdi,[rip+rc_script]
    mov rsi,rax
    mov ecx,edx
    rep movsb
    lea rdi,[rip+rc_script]
    mov ecx,edx
    xor eax,eax
    repne scasb
    je .Lrc_bad
    mov rax,[rip+rc_args]
    mov rdi,[rax+24]
    mov esi,RC_LIMIT
    call .Lpie_load
    mov [rip+rc_xml],rax
    mov [rip+rc_xmlsize],edx
    # The manifest is opaque. Reject embedded NUL and an empty/non-XML prefix.
    cmp byte ptr [rax],'<'
    jne .Lrc_bad
    mov rdi,rax
    mov ecx,edx
    xor eax,eax
    repne scasb
    je .Lrc_bad
    lea rsi,[rip+rc_header]
    lea rdi,[rip+rc_file]
    mov ecx,188
    rep movsb
    mov dword ptr [rip+rc_tree+128],160
    lea rsi,[rip+rc_script]
    mov eax,[rsi]
    and eax,0xffffff
    cmp eax,0xbfbbef
    jne 1f
    add rsi,3
1:  call .Lrc_parse
    # Dialog and manifest start on eight-byte section boundaries. The
    # four-byte alignments inside DLGTEMPLATEEX are relative to its start.
    lea rbx,[rip+rc_tree]
    sub rdi,rbx
    lea eax,[rdi-160]
    mov [rip+rc_tree+132],eax
    add edi,7
    and edi,-8
    mov [rip+rc_tree+144],edi
    mov ecx,[rip+rc_xmlsize]
    mov [rip+rc_tree+148],ecx
    lea rax,[rdi+rcx+7]
    and eax,-8
    cmp eax,RC_OUTPUT-60-RC_TAIL
    ja .Lpie_mem_bad
    mov [rip+rc_file+36],eax
    lea edx,[rax+60]
    mov [rip+rc_file+44],edx
    add edx,20
    mov [rip+rc_file+8],edx
    lea rdi,[rbx+rdi]
    mov rsi,[rip+rc_xml]
    rep movsb
    lea rdi,[rbx+rax]
    lea rsi,[rip+rc_footer]
    mov ecx,RC_TAIL
    rep movsb
    lea rsi,[rip+rc_file]
    mov rdx,rdi
    sub rdx,rsi
    mov rax,[rip+rc_args]
    mov rdi,[rax+32]
    call .Lpie_write
    xor ebx,ebx
    lea rsi,[rip+rc_ok]
    jmp .Lpie_exit

.Lpie_usage:
    mov ebx,2
    lea rsi,[rip+rc_help]
    jmp .Lpie_exit
.Lpie_open_bad:
    lea rsi,[rip+rc_open]
    jmp .Lrc_fail
.Lpie_out_bad:
    lea rsi,[rip+rc_out]
    jmp .Lrc_fail
.Lpie_mem_bad:
    lea rsi,[rip+rc_full]
    jmp .Lrc_fail
.Lrc_bad:
    lea rsi,[rip+rc_error]
.Lrc_fail:
    mov ebx,1
    jmp .Lpie_exit

.include "windows/dialog-parse.inc"
.ifndef WIN64
.section .note.GNU-stack,"",@progbits
.endif
