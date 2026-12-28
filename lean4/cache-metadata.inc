# SPDX-License-Identifier: Apache-2.0
# V5 only. Recognize a singleton List (Name x DataValue) containing a Bool.
# R14 = the active module view, RSI = serialized nonempty list pointer.
# Never pass a file-backed pointer to the kernel. Metadata has no effect on
# definitional equality. After validation, reconstruct the wrapper with [].
.Lmetadata_bool:
    sub rsp,8
    mov rdi,r14
    mov edx,24
    call mathlib_olean_object
    test rax,rax
    jz .Lmetadata_bad
    cmp dword ptr [rax+4],0x01020018   # List.cons, two fields
    jne .Lmetadata_bad
    cmp qword ptr [rax+16],1           # List.nil
    jne .Lmetadata_bad
    mov rsi,[rax+8]
    mov rdi,r14
    mov edx,24
    call mathlib_olean_object
    test rax,rax
    jz .Lmetadata_bad
    cmp dword ptr [rax+4],0x00020018   # Prod.mk
    jne .Lmetadata_bad
    mov rsi,[rax+8]
    cmp rsi,1                          # require a named key
    jbe .Lmetadata_bad
    mov rax,[rax+16]
    mov [rsp],rax
    mov rdi,r14
    lea rdx,[rip+.Lname_space]
    mov ecx,4096
    call mathlib_olean_name_format
    test eax,eax
    jle .Lmetadata_bad
    mov rsi,[rsp]
    mov rdi,r14
    mov edx,16
    call mathlib_olean_object
    test rax,rax
    jz .Lmetadata_bad
    cmp dword ptr [rax+4],0x01000010   # DataValue.ofBool, no object fields
    jne .Lmetadata_bad
    cmp qword ptr [rax+8],1            # false/true with zero padding
    ja .Lmetadata_bad
    mov eax,1
    add rsp,8
    ret
.Lmetadata_bad:
    xor eax,eax
    add rsp,8
    ret
