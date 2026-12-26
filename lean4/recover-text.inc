# SPDX-License-Identifier: Apache-2.0
# Bounded Intel assembly text output. Each caller supplies rc_limit and
# the non-returning error path .Lrc_full. Keep helper placement explicit.
.macro rcput text
    lea rsi,[rip+\text]
    call .Lrc_text
.endm
.macro rcchar value
    cmp rdi,[rip+rc_limit]
    jae .Lrc_full
    mov byte ptr [rdi],\value
    inc rdi
.endm

.macro rc_text_helpers
# Text helpers. The character and string forms preserve the scratch registers
# except RAX and RSI. The numeric forms may also change RCX and RDX.
.Lrc_text:
    lodsb
    test al,al
    jz 1f
    cmp rdi,[rip+rc_limit]
    jae .Lrc_full
    stosb
    jmp .Lrc_text
1:  ret

.Lrc_delta:
    test rax,rax
    jz .Lrc_ret
    js 1f
    rcchar 43
    jmp .Lrc_number
1:  rcchar 45
    neg rax
.Lrc_number:
    sub rsp,32
    lea rsi,[rsp+31]
    mov byte ptr [rsi],0
    mov ecx,10
1:  xor edx,edx
    div rcx
    add dl,48
    dec rsi
    mov [rsi],dl
    test rax,rax
    jnz 1b
    call .Lrc_text
    add rsp,32
.Lrc_ret:
    ret
.endm
