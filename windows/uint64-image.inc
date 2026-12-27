# SPDX-License-Identifier: Apache-2.0
# Standalone PE32+ console image. Use only the desktop APIs also imported
# by the portable programs. No C runtime, temporary library or external ld.
# File layout    RVA        content
# 0000..0200     0000       headers incl. the section table
# 0200..0400     1000       imports, two unwind descriptors, entry pointer
# 0400..0600     2000       two RUNTIME_FUNCTION records
# 0600..0800     3000       one DIR64 base relocation for the entry pointer
# 0800..1000     4000       command-line adapter
# 1000..end      4800       native object code, including the Win64 wrapper
.equ UX_BASE,0x140000000
.equ UX_DATA,0x1000
.equ UX_ENTRY,0x4000
.equ UX_BODY,0x4800
.equ UX_GAP,(UX_ENTRY-0x800)-(UX_DATA-0x200)
.section .rodata
.balign 16
.Lprogram_template:
    .ascii "MZ"
    .zero 58
    .long 64
    .ascii "PE\0\0"
    .short 0x8664,4
    .long 0,0,0
    .short 240,0x22
    .short 0x20b
    .byte 0,0
.Lux_size_code:
    .long 0,0x600,0
    .long UX_ENTRY,UX_ENTRY
    .quad UX_BASE
    .long 0x1000,0x200
    .short 6,1,0,0,6,1
    .long 0
.Lux_size_image:
    .long 0,0x200,0
    .short 3,0x8140                  # console, ASLR, NX, terminal server aware
    .quad 33554432,4194304,1048576,4096
    .long 0,16
    .quad 0
    .long UX_DATA,.Lux_import_end-.Lux_data
    .quad 0
    .long 0x2000,24
    .quad 0
    .long 0x3000,12
    .zero 6*8
    .long UX_DATA+(.Lux_iat-.Lux_data),.Lux_iat_end-.Lux_iat
    .zero 3*8
    .ascii ".rdata\0\0"
    .long .Lux_data_end-.Lux_data,UX_DATA,0x200,0x200,0,0
    .short 0,0
    .long 0x40000040
    .ascii ".pdata\0\0"
    .long 24,0x2000,0x200,0x400,0,0
    .short 0,0
    .long 0x40000040
    .ascii ".reloc\0\0"
    .long 12,0x3000,0x200,0x600,0,0
    .short 0,0
    .long 0x42000040
    .ascii ".text\0\0\0"
.Lux_code_header:
    .long 0,UX_ENTRY,0,0x800,0,0
    .short 0,0
    .long 0x60000020
    .zero 24
.if (.-.Lprogram_template) != 0x200
    .error "invalid program section table"
.endif
.Lux_data:
    .long UX_DATA+(.Lux_kilt-.Lux_data),0,0
    .long UX_DATA+(.Lux_kernel-.Lux_data),UX_DATA+(.Lux_iat-.Lux_data)
    .long UX_DATA+(.Lux_silt-.Lux_data),0,0
    .long UX_DATA+(.Lux_shell-.Lux_data),UX_DATA+(.Lux_siat-.Lux_data)
    .zero 20
.Lux_import_end:
    .zero 4
.macro ux_kernel_imports
    .irp name,GetCommandLineW,LocalFree,GetStdHandle,WriteFile,ExitProcess
        .quad UX_DATA+(.Lux_\name-.Lux_data)
    .endr
    .quad 0
.endm
.Lux_kilt:
    ux_kernel_imports
.Lux_silt:
    .quad UX_DATA+(.Lux_CommandLineToArgvW-.Lux_data),0
.Lux_iat:
    ux_kernel_imports
.Lux_siat:
    .quad UX_DATA+(.Lux_CommandLineToArgvW-.Lux_data),0
.Lux_iat_end:
.Lux_eval:
    .quad UX_BASE+UX_BODY
.Lux_unwind:
    .byte 1,7,2,0,7,1
    .short 168/8                     # UWOP_ALLOC_LARGE, one extra slot
.Lux_wrapper_info:
    .zero 12                         # populated from the COFF .xdata
.Lux_kernel: .asciz "KERNEL32.dll"
.Lux_shell: .asciz "SHELL32.dll"
    .irp name,GetCommandLineW,LocalFree,GetStdHandle,WriteFile,ExitProcess,CommandLineToArgvW
        .balign 2
.Lux_\name:
        .short 0
        .asciz "\name"
    .endr
.Lux_data_end:
    .zero 0x400-(.-.Lprogram_template)
.Lux_functions:
    .long UX_ENTRY,UX_ENTRY+(.Lux_end-.Lux_start),UX_DATA+(.Lux_unwind-.Lux_data)
.Lux_wrapper:
    .long 0,0,UX_DATA+(.Lux_wrapper_info-.Lux_data)
    .zero 0x600-(.-.Lprogram_template)
    .long UX_DATA,12
    .short 0xa000+(.Lux_eval-.Lux_data),0
    .zero 0x800-(.-.Lprogram_template)

# The template is stored contiguously here. At load time the PE section
# alignment changes the separation between code and read-only data.
.macro ux_import index
    call qword ptr [rip+.Lux_iat+8*\index-UX_GAP]
.endm
.Lux_start:
    sub rsp,168                       # 32-byte shadow space and local storage
    ux_import 0                       # GetCommandLineW
    mov rcx,rax
    lea rdx,[rsp+104]
    call qword ptr [rip+.Lux_siat-UX_GAP]
    test rax,rax
    jz .Lux_io
    mov [rsp+96],rax
    mov r11d,[rsp+104]
    dec r11d
    lea r10,[rax+8]
    ux_arguments 2
    mov rcx,[rsp+96]
    ux_import 1                       # LocalFree
    mov rcx,[rsp+48]
    mov rdx,[rsp+56]
    mov r8,[rsp+64]
    mov r9,[rsp+72]
    mov rax,[rsp+80]
    mov [rsp+32],rax
    mov rax,[rsp+88]
    mov [rsp+40],rax
    call qword ptr [rip+.Lux_eval-UX_GAP]
    ux_decimal
    mov ecx,-11                       # STD_OUTPUT_HANDLE
    mov dword ptr [rsp+136],0
    jmp .Lux_send
.Lux_bad:
    mov rcx,[rsp+96]
    ux_import 1
    lea r9,[rip+.Lux_error]
    mov r10d,OFFSET FLAT:UX_ERROR_SIZE
    mov ecx,-12                       # STD_ERROR_HANDLE
    mov dword ptr [rsp+136],2
.Lux_send:
    mov [rsp+112],r9
    mov [rsp+120],r10d
    ux_import 2                       # GetStdHandle
    mov [rsp+128],rax
.Lux_write:
    mov rcx,[rsp+128]
    mov rdx,[rsp+112]
    mov r8d,[rsp+120]
    lea r9,[rsp+108]
    mov qword ptr [rsp+32],0
    ux_import 3                       # WriteFile
    test eax,eax
    jz .Lux_io
    mov eax,[rsp+108]
    test eax,eax
    jz .Lux_io
    add [rsp+112],rax
    sub [rsp+120],eax
    jb .Lux_io
    jnz .Lux_write
    mov ecx,[rsp+136]
    jmp .Lux_exit
.Lux_io:
    mov ecx,1
.Lux_exit:
    ux_import 4                       # ExitProcess
    ud2
.Lux_end:
    ux_diagnostic
    .zero PROGRAM_PREFIX-(.-.Lprogram_template)

.text
.Lprogram_finish:
    add qword ptr [rsi+(.Lux_eval-.Lprogram_template)],rax
    add eax,UX_BODY
    mov [rsi+(.Lux_wrapper-.Lprogram_template)],eax
    lea eax,[rdx+UX_BODY]
    mov [rsi+(.Lux_wrapper-.Lprogram_template)+4],eax
    add eax,4095
    and eax,-4096
    mov [rsi+(.Lux_size_image-.Lprogram_template)],eax
    lea eax,[rdx+0x800]
    mov [rsi+(.Lux_code_header-.Lprogram_template)],eax
    add eax,511
    and eax,-512
    mov [rsi+(.Lux_size_code-.Lprogram_template)],eax
    mov [rsi+(.Lux_code_header-.Lprogram_template)+8],eax
    lea r14,[rax+0x800]
    # The input has already passed the complete COFF layout check. Use
    # its own unwind bytes and discard the rest of the object trailer.
    lea eax,[rdx+15]
    and eax,-16
    lea rdi,[rsi+PROGRAM_PREFIX+rax]
    mov rax,[rdi]
    mov [rsi+(.Lux_wrapper_info-.Lprogram_template)],rax
    mov eax,[rdi+8]
    mov [rsi+(.Lux_wrapper_info-.Lprogram_template)+8],eax
    lea rdi,[rsi+PROGRAM_PREFIX+rdx]
    mov rcx,r14
    sub rcx,rdx
    sub rcx,PROGRAM_PREFIX
    xor eax,eax
    rep stosb
    ret
