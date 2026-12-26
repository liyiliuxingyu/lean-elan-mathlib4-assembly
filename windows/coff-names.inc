# SPDX-License-Identifier: Apache-2.0
.include "lean4/asm-names.inc"

# Queue a long name only once. Local jump and section aliases are never
# inserted into the actual COFF string table.
.Lca_long_name:
    cmp dword ptr [rax+CN_LEN],8
    jbe .Lca_ret
    cmp dword ptr [rax+CN_STR],0
    jne .Lca_ret
    mov dword ptr [rax+CN_STR],-1
    mov ecx,[rip+ca_long]
    lea rdx,[rip+ca_order]
    mov [rdx+rcx*8],rax
    inc dword ptr [rip+ca_long]
    ret

# References are kept in first-use order. Later definitions remove an
# entry from the undefined-symbol list without changing that order.
.Lca_reference:
    cmp dword ptr [rax+CN_ROLE],0
    jne .Lca_ret
    mov dword ptr [rax+CN_ROLE],1
    mov ecx,[rip+ca_undef]
    lea rdx,[rip+ca_external]
    mov [rdx+rcx*8],rax
    inc dword ptr [rip+ca_undef]
    ret

# RAX name, EDX section offset, ESI width, R8D kind, RCX signed addend.
.Lca_fixup:
    mov edi,[rip+ca_nrel]
    cmp edi,CA_MAX_REFS
    jae .Lca_full
    imul edi,edi,24
    lea r9,[rip+ca_refs]
    add rdi,r9
    mov [rdi+CF_NAME],rax
    mov [rdi+CF_OFFSET],edx
    mov [rdi+CF_KIND],r8w
    mov [rdi+CF_WIDTH],si
    mov [rdi+CF_ADD],rcx
    inc dword ptr [rip+ca_nrel]
    inc dword ptr [r14+CS_REFS]
    ret

.include "lean4/asm-strings.inc"
