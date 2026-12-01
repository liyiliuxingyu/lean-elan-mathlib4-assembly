# SPDX-License-Identifier: Apache-2.0
# Independent serialized statements; no proof terms or ExprData evidence.
.intel_syntax noprefix
.include "olean_layout.inc"
.equ BASE, 0x5dec00000000
.section .rodata
.balign 8
.Limage: .zero 96
.equ P_nil, 1
.macro node label, size, fields, tag
    .balign 8
\label:
    .equ P_\label, BASE + \label - .Limage
    .long 0
    .word \size
    .byte \fields, \tag
.endm
.macro name label, spelling, prefix=nil
    node text_\label, 1, 0, 249
    .quad 2f-1f,2f-1f,2f-1f-1
1: .asciz "\spelling"
2: node \label, 32, 2, 1
    .quad P_\prefix,P_text_\label,0
.endm
.macro cnst label, n, univs=nil
    node \label,32,2,4
    .quad P_\n,P_\univs,0
.endm
.macro app label, fn, arg
    node \label,32,2,5
    .quad P_\fn,P_\arg,0
.endm
.macro all label, dom, body, info=0
    node \label,48,3,7
    .quad 1,P_\dom,P_\body,0,\info
.endm
.macro var label, index
    node \label,24,1,0
    .quad 2*(\index)+1,0
.endm
name nTrue,True
name nFalse,False
name nNot,Not
name nAnd,And
name nOr,Or
name nIff,Iff
name nUnknown,Unknown
name nSpoof,True,nAnd
node uOne,24,2,1
    .quad 1,1
cnst t,nTrue
cnst f,nFalse
cnst neg,nNot
cnst conj,nAnd
cnst disj,nOr
cnst iff,nIff
cnst unknown,nUnknown
cnst spoof,nSpoof
cnst wrongUniverses,nTrue,uOne
node prop,24,1,3
    .quad 1,0
node otherSort,24,1,3
    .quad P_uOne,0
var b0,0
var b1,1
var b2,2
var b99,99
node badVar,24,1,0
    .quad P_t,0
app nt,neg,t
app nf,neg,f
app np,neg,b0
app nnp,neg,np
app andP,conj,b0
app contradiction,andP,np
app consistent,neg,contradiction
app orP,disj,b0
app emBody,orP,np
app iffP,iff,b0
app dneBody,iffP,nnp
all em,prop,emBody
all noncontradiction,prop,consistent
all doubleNegation,prop,dneBody
all idArrow,b0,b1
all identity,prop,idArrow
all returnProof,b0,b0
all badProofUse,prop,returnProof
all falseProp,prop,b0
all noProof,falseProp,f
all tt,t,t
all tf,t,f
all ff,f,f
all higherTrue,prop,t
app andT,conj,t
app conjunction,andT,t
app andF,conj,f
app falseConjunction,andF,t
app orT,disj,t
app trueOrUnknown,orT,unknown
all falseImpliesUnknown,f,unknown
all invalidInfo,t,t,4
all invalidDomain,otherSort,t
app partialAnd,conj,t
app overAnd,conjunction,t
app wrongNot,t,t
app unknownNot,neg,unknown
app cycle,neg,cycle
node badHeader,32,1,4
    .quad P_nTrue,1,0
node badBinderName,48,3,7
    .quad P_t,P_t,P_t,0,0

# Context indices shift under proof binders, including both connective operands.
app andPQHead,conj,b1
app andPQ,andPQHead,b0
app andQPHead,conj,b1
app andQP,andQPHead,b2
all commuteArrow,andPQ,andQP
all commuteQ,prop,commuteArrow
all commuteP,prop,commuteQ
all wrongArrow,b1,b1
all wrongQ,prop,wrongArrow
all wrongP,prop,wrongQ
app closedAndHead,conj,higherTrue
app leakingContext,closedAndHead,b0

# A deep finite chain and duplicate-edge DAG separately exhaust depth and work.
.balign 8
.Lchain:
all chainFirst,t,t
.rept 129
1: .long 0
    .word 48
    .byte 3,7
    .quad 1,P_t,BASE+1b-48-.Limage,0,0
.endr
.equ shallow,.Lchain+48*20
.equ deep,.Lchain+48*129
.balign 8
.Lquant:
all quantFirst,prop,t
.rept 12
1: .long 0
    .word 48
    .byte 3,7
    .quad 1,P_prop,BASE+1b-48-.Limage,0,0
.endr
.equ twelve,.Lquant+48*11
.equ thirteen,.Lquant+48*12
app dagPartial,conj,t
app dagFirst,dagPartial,t
.Ldag:
.rept 13
1: .long 0
    .word 32
    .byte 2,5
    .quad P_conj,BASE+1b-32-.Limage,0
2: .long 0
    .word 32
    .byte 2,5
    .quad BASE+1b-.Limage,BASE+1b-32-.Limage,0
.endr
.equ dagSmall,.Ldag+64*3+32
.equ dagLarge,.Ldag+64*12+32
.equ P_dagWork,BASE+.Ldag+64*5+32-.Limage
all evalFirst,prop,dagWork
.rept 11
1: .long 0
    .word 48
    .byte 3,7
    .quad 1,P_prop,BASE+1b-48-.Limage,0,0
.endr
.equ evalLimited,.-48
node truncated,32,2,4
    .quad P_nTrue
.Lend:
.balign 8
.Lview:
    .quad .Limage,.Lend-.Limage,BASE
    .zero VIEW_BYTES-24
.text
.globl _start
.type _start,@function
_start:
.macro check root, expected
    lea rdi,[rip+.Lview]
    mov esi,\root-.Limage
    call mathlib_decide_prop
    cmp eax,\expected
    je 9f
    .pushsection .rodata
7: .ascii "prop_decide: \root\n"
8:
    .popsection
    mov edi,2
    lea rsi,[rip+7b]
    mov edx,8b-7b
    mov eax,1
    syscall
    mov edi,1
    jmp .Lexit
9:
.endm
    check t,1
    check f,0
    check nt,0
    check nf,1
    check b0,0
    check b99,0
    check badVar,0
    check prop,0
    check otherSort,0
    check conjunction,1
    check falseConjunction,0
    check em,1
    check noncontradiction,1
    check doubleNegation,1
    check identity,1
    check badProofUse,0
    check falseProp,0
    check noProof,1
    check tt,1
    check tf,0
    check ff,1
    check higherTrue,1
    check trueOrUnknown,0
    check falseImpliesUnknown,0
    check invalidInfo,0
    check invalidDomain,0
    check partialAnd,0
    check overAnd,0
    check wrongNot,0
    check unknownNot,0
    check spoof,0
    check wrongUniverses,0
    check cycle,0
    check badHeader,0
    check badBinderName,0
    check commuteP,1
    check wrongP,0
    check leakingContext,0
    check shallow,1
    check deep,0
    check twelve,1
    check thirteen,0
    check dagSmall,1
    check dagLarge,0
    check evalLimited,0
    check truncated,0
    check .Lend,0
    check t+1,0
    lea rdi,[rip+.Lview]
    mov rsi,-1
    call mathlib_decide_prop
    test eax,eax
    jnz .Lfail
    xor edi,edi
    xor esi,esi
    call mathlib_decide_prop
    test eax,eax
    jnz .Lfail
    xor edi,edi
    jmp .Lexit
.Lfail:
    mov edi,1
.Lexit:
    mov eax,60
    syscall
.size _start,.-_start
.section .note.GNU-stack,"",@progbits
