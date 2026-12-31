# SPDX-License-Identifier: Apache-2.0
# Reflexivity, witness, empty and singleton schemas share this reader.
# The types, constructors, dependent eliminators and computation rules
# are validated as syntax, never accepted by spelling or cached hashes.
#   R : {A : Sort u} -> A -> A -> Prop
#   C : {A : Sort u} -> (a : A) -> R a a
#   J : (A a) -> (M : (b : A) -> R a b -> Sort v) ->
#       M a (C a) -> (b : A) -> (h : R a b) -> M b h

# The second schema has the additional index B : Sort u before b : B.
# Trusted, finite prefix trees. Bytes 0..7 mean de Bruijn variables.
.equ IX_P,8
.equ IX_U,9
.equ IX_V,10
.equ IX_R,11
.equ IX_C,12
.equ IX_APP,13
.equ IX_PI,14
.equ IX_LAM,15
.equ IX_Z,16                          # nullary predicate (no levels)
.equ IX_INTRO,17                      # its unique constructor (no levels)
.equ IX_TYPE0,18                      # Sort (succ zero)
.equ IX_BRANCH,19                     # constant triples for a checked sum
.equ IX_FIRST,20
.equ IX_SECOND,21
.equ IX_DATA,22
.equ IX_PRED,23
.equ IX_MONO,24                      # monomorphic nullary data
.equ IX_POINT,25
.equ IX_ALTCTOR,29                    # right constructor of a polymorphic variant
.ifdef CACHE_V5
.equ IX_ORDER,42                       # checked order on this Peano domain
.equ IX_REFL,43
.equ IX_STEP,44
.equ IX_VAR8,45                        # ninth binder in the history step
.equ BR_BELOW,6
.equ REQUIRE_ORDER,6
.equ IX_BOUND_TEST,38                 # a closed, checked expression D -> D -> Prop
.equ IX_IMAGE_SUM,39                   # the carrier of a two-constructor family
.equ IX_IMAGE_DOMAIN,40                # the common constructor domain
.equ IX_IMAGE_TAG,41                   # the selected constructor
.equ BR_IMAGE,5                        # an indexed proposition, no computational rules
.endif
.equ IX_NAT,35                        # structurally checked Peano domain
.equ IX_SUCC,36                       # that domain's second constructor
.equ IX_LE_SELF,37                    # v2 recursive proof rule
.equ IX_THIRD,34                      # third constructor of a checked enumeration
.equ IX_IDENTITY,33                   # identity at an exact universe expression
.equ IX_RESULT,31                     # checked monomorphic family
.equ IX_CONTAINER,32                  # checked unary family at the parent level
.equ IX_RECURSE,30                    # list rule, motive level followed by element level
.equ IX_SELF,28                       # recursive head of a validated rule only
.equ IX_SORTTREE,27                   # followed by a fixed level expression
.equ IX_EQFIELD,26                    # single-level relation in a proof field
.section .rodata
.Lix_type:
    .byte IX_PI,IX_U, IX_PI,0, IX_PI,1, IX_P
.Lix_ctor:
    .byte IX_PI,IX_U, IX_PI,0, IX_APP,IX_APP,IX_APP,IX_R,1,0,0
.macro ix_motive
    .byte IX_PI,1, IX_PI,IX_APP,IX_APP,IX_APP,IX_R,2,1,0, IX_V
.endm
.macro ix_minor
    .byte IX_APP,IX_APP,0,1, IX_APP,IX_APP,IX_C,2,1
.endm
.Lix_elim:
    .byte IX_PI,IX_U, IX_PI,0, IX_PI
    ix_motive
    .byte IX_PI
    ix_minor
    .byte IX_PI,3, IX_PI,IX_APP,IX_APP,IX_APP,IX_R,4,3,0
    .byte IX_APP,IX_APP,3,1,0
.Lix_rhs:
    .byte IX_LAM,IX_U, IX_LAM,0, IX_LAM
    ix_motive
    .byte IX_LAM
    ix_minor
    .byte 0
.Lhix_type:
    .byte IX_PI,IX_U, IX_PI,0, IX_PI,IX_U, IX_PI,0, IX_P
.Lhix_ctor:
    .byte IX_PI,IX_U, IX_PI,0, IX_APP,IX_APP,IX_APP,IX_APP,IX_R,1,0,1,0
.macro hix_motive
    .byte IX_PI,IX_U, IX_PI,0, IX_PI,IX_APP,IX_APP,IX_APP,IX_APP,IX_R,3,2,1,0, IX_V
.endm
.macro hix_minor
    .byte IX_APP,IX_APP,IX_APP,0,2,1, IX_APP,IX_APP,IX_C,2,1
.endm
.Lhix_elim:
    .byte IX_PI,IX_U, IX_PI,0, IX_PI
    hix_motive
    .byte IX_PI
    hix_minor
    .byte IX_PI,IX_U, IX_PI,0, IX_PI,IX_APP,IX_APP,IX_APP,IX_APP,IX_R,5,4,1,0
    .byte IX_APP,IX_APP,IX_APP,4,2,1,0
.Lhix_rhs:
    .byte IX_LAM,IX_U, IX_LAM,0, IX_LAM
    hix_motive
    .byte IX_LAM
    hix_minor
    .byte 0
.Lempty_elim:
    .byte IX_PI,IX_PI,IX_Z,IX_V, IX_PI,IX_Z,IX_APP,1,0
.Lunit_elim:
    .byte IX_PI,IX_PI,IX_Z,IX_V, IX_PI,IX_APP,0,IX_INTRO, IX_PI,IX_Z,IX_APP,2,0
.Lunit_rhs:
    .byte IX_LAM,IX_PI,IX_Z,IX_V, IX_LAM,IX_APP,0,IX_INTRO,0
.text

.macro ix_template part
    lea rbx,[rip+.Lix_\part]
    cmp qword ptr [r12+IX_INDICES],3
    je 1f
    lea rbx,[rip+.Lhix_\part]
1:
.endm

.macro ix_family part
    cmp qword ptr [r12+IX_INDICES],1
    jne 2f
    lea rbx,[rip+.Lhas_\part]
    cmp qword ptr [r12+IX_PARAMS],3
    je 3f
    lea rbx,[rip+.Lexists_\part]
    jmp 3f
2:
    ix_template \part
3:
.endm

# Scratch owned by .Lindexed_symbol. All serialized addresses are local to
# view R14. R12 points at the canonical family instance, R13 at this frame.
.equ XI_REQ,0
.equ XI_VAL,8
.equ XI_CV,16
.equ XI_PARENT,24
.equ XI_IND,32
.equ XI_IND_CV,40
.equ XI_ULABEL,48
.equ XI_VLABEL,56
.equ XI_U,64
.equ XI_V,72
.equ XI_RULE,80
.equ XI_ARITY,88
.equ XI_KIND,96
.equ XI_W,104
.equ XI_WLABEL,112
.ifdef CACHE_V5
.equ XI_X,120                         # optional third record level
.equ XI_XLABEL,128
.equ XI_LOCAL,144
.else
.equ XI_LOCAL,128
.endif
.equ XI_FRAME,XI_LOCAL+((IX_BYTES+15)&-16)
.if BR_BYTES > (XI_FRAME-XI_LOCAL)
    .error "indexed scratch too small for branch"
.endif

# Check one non-anonymous level name, returning its serialized pointer.
.Lix_name:
    cmp rsi,1
    je .Lix_null
    push rsi
    mov rdi,r14
    lea rdx,[rip+.Lname_space]
    mov ecx,4096
    call mathlib_olean_name_format
    test eax,eax
    pop rax
    jle .Lix_null
    ret
.Lix_one_param:
    sub rsp,8
    call .Lsingleton_ptr
    add rsp,8
    test rax,rax
    jz .Lix_null
    mov rsi,rax
    jmp .Lix_name
.Lix_null:
    xor eax,eax
    ret

# RSI is serialized, never a dereferenceable host address. Require both
# compact layout and constructor before accessing any constructor field.
.macro ix_node tag,fields,size
    mov rdi,r14
    mov edx,\size
.ifdef CACHE_V5
    .if (\tag==6) || (\tag==7)
        mov edx,41
    .endif
.endif
    call mathlib_olean_object
    test rax,rax
    jz .Lix_expr_fail
.ifdef CACHE_V5
    cmp word ptr [rax+4],dx
.else
    cmp word ptr [rax+4],\size
.endif
    jne .Lix_expr_fail
    cmp word ptr [rax+6],((\tag)<<8)|(\fields)
    jne .Lix_expr_fail
.endm

# Match exactly the next tree at RBX and produce an owned fresh Expr.
# Only recursion through a trusted template is possible. All variable
# indices, argument orders and level parameter uses are part of the match.
.Lix_expr:
    test r15d,r15d
    jz .Lix_null
    dec r15d
    sub rsp,40
    mov qword ptr [rsp+24],1
    movzx eax,byte ptr [rbx]
    inc rbx
    mov [rsp+8],eax
    cmp eax,IX_APP
    je .Lix_app
    cmp eax,IX_PI
    je .Lix_pi
    cmp eax,IX_LAM
    je .Lix_lam
    cmp eax,IX_SORTTREE
    je .Lbx_sort
    cmp eax,IX_TYPE0
    je .Lix_type0
.ifdef CACHE_V5
    cmp eax,IX_BOUND_TEST
    je .Lbound_test
    cmp eax,IX_VAR8
    jne 1f
    mov dword ptr [rsp+8],8
    jmp .Lix_bvar
1:
.endif
    cmp eax,IX_R
    jae .Lix_const
    cmp eax,IX_P
    jae .Lix_sort
.Lix_bvar:
    ix_node 0,1,24
    mov edi,[rsp+8]
    lea edi,[rdi*2+1]
    cmp [rax+8],rdi
    jne .Lix_expr_fail
    call lean_expr_mk_bvar
    jmp .Lix_expr_done
.Lix_sort:
    ix_node 3,1,24
    mov rsi,[rax+8]
    cmp dword ptr [rsp+8],IX_P
    jne .Lix_level
    cmp rsi,1
    jne .Lix_expr_fail
    mov edi,1
    call lean_expr_mk_sort
    jmp .Lix_expr_done
.Lix_type0:
    ix_node 3,1,24
    mov rsi,[rax+8]
    ix_node 1,1,24
    cmp qword ptr [rax+8],1
    jne .Lix_expr_fail
    mov edi,1
    call lean_level_mk_succ
    mov rdi,rax
    call lean_expr_mk_sort
    jmp .Lix_expr_done
.Lix_const:
    ix_node 4,2,32
    cmp dword ptr [rsp+8],IX_IDENTITY
    je .Ldual_annotation
    cmp dword ptr [rsp+8],IX_RECURSE
    je .Lvx_self
    cmp dword ptr [rsp+8],IX_ALTCTOR
    je .Lix_poly_const
    cmp dword ptr [rsp+8],IX_SELF
    je .Lpe_self
    cmp dword ptr [rsp+8],IX_RESULT
    je .Lop_result
    cmp dword ptr [rsp+8],IX_CONTAINER
    je .Lss_relation
    cmp dword ptr [rsp+8],IX_EQFIELD
    je .Lss_relation
    cmp dword ptr [rsp+8],IX_Z
    jb .Lix_poly_const
    cmp qword ptr [rax+16],1
    jne .Lix_expr_fail
    mov ecx,[rsp+8]
.ifdef CACHE_V5
    cmp ecx,IX_ORDER
    je .Lbelow_order
    cmp ecx,IX_REFL
    je .Lbelow_ctor
    cmp ecx,IX_STEP
    je .Lbelow_ctor
    cmp ecx,IX_IMAGE_SUM
    jae .Limage_constant
.endif
    cmp ecx,IX_NAT
    je .Lle_nat
    cmp ecx,IX_SUCC
    je .Lle_succ
.ifndef CACHE_V5
    cmp ecx,IX_LE_SELF
    je .Lle_self
.endif
    cmp ecx,IX_THIRD
    jne 1f
    cmp qword ptr [r12+BR_SHAPE],BR_ENUM
    jne .Lix_expr_fail
    mov rdi,[r12+BR_THIRD]
    mov rcx,[r12+BR_THIRD_NAME]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    jmp .Lix_retain
1:
    cmp ecx,IX_MONO
    jae .Lz_constant
    cmp ecx,IX_DATA
    jae .Ldc_external
    sub ecx,IX_BRANCH
    jb .Lix_record_const
    cmp ecx,2
    ja .Lix_expr_fail
    mov rdi,[r12+BR_TYPE+rcx*8]
    mov rcx,[r12+BR_NAME+rcx*8]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    jmp .Lix_retain
.Lix_record_const:
    mov rcx,[r12+REC_NAME]
    mov rdi,[r12+REC_TYPE]
    cmp dword ptr [rsp+8],IX_INTRO
    cmove rcx,[r12+REC_CTOR_NAME]
    cmove rdi,[r12+REC_CTOR]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    jmp .Lix_retain
.Lix_poly_const:
    mov rcx,[r12+IX_NAME]
    cmp dword ptr [rsp+8],IX_C
    cmove rcx,[r12+IX_CONAME]
    cmp dword ptr [rsp+8],IX_ALTCTOR
    cmove rcx,[r12+IX_ALTNAME]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    mov rsi,[rax+16]
    cmp qword ptr [r13+XI_W],0
    jne .Lbx_levels
    call .Lsingleton_ptr                     # singleton List Level
    test rax,rax
    jz .Lix_expr_fail
    mov rsi,rax
.Lix_level:
    ix_node 4,1,24                      # Level.param
    mov rcx,[r13+XI_ULABEL]
    mov rdi,[r13+XI_U]
    cmp dword ptr [rsp+8],IX_V
    cmove rcx,[r13+XI_VLABEL]
    cmove rdi,[r13+XI_V]
    cmp [rax+8],rcx
    jne .Lix_expr_fail
    cmp dword ptr [rsp+8],IX_R
    jb .Lix_mk_sort
.Lix_family_key:
    mov rdi,[r12+IX_TYPE]
    cmp dword ptr [rsp+8],IX_C
    cmove rdi,[r12+IX_CTOR]
    cmp dword ptr [rsp+8],IX_ALTCTOR
    cmove rdi,[r12+IX_ALT]
.Lix_retain:
    mov [rsp],rdi
    call lean_inc
    mov rax,[rsp]
    jmp .Lix_expr_done
.Lix_mk_sort:
    mov [rsp],rdi
    call lean_inc
    mov rdi,[rsp]
    call lean_expr_mk_sort
    jmp .Lix_expr_done
.Lix_lam:
    ix_node 6,3,48
    jmp .Lix_binder
.Lix_pi:
    ix_node 7,3,48
.Lix_binder:
    cmp byte ptr [rax+40],3
    ja .Lix_expr_fail
    mov rsi,[rax+16]
    mov rcx,[rax+24]
    jmp .Lix_two
.Lix_app:
    ix_node 5,2,32
    mov rsi,[rax+8]
    mov rcx,[rax+16]
.Lix_two:
    mov [rsp+16],rcx
    call .Lix_expr
    test rax,rax
    jz .Lix_expr_fail
    mov [rsp+24],rax
    mov rsi,[rsp+16]
    call .Lix_expr
    test rax,rax
    jz .Lix_expr_fail
    mov rdi,[rsp+24]
    mov rsi,rax
    cmp dword ptr [rsp+8],IX_APP
    jne .Lix_mk_binder
    call lean_expr_mk_app
    jmp .Lix_expr_done
.Lix_mk_binder:
    mov rdx,rax
    mov rsi,rdi
    mov edi,1
    xor ecx,ecx
    cmp dword ptr [rsp+8],IX_PI
    je .Lix_mk_pi
    call lean_expr_mk_lambda
    jmp .Lix_expr_done
.Lix_mk_pi:
    call lean_expr_mk_forall
    jmp .Lix_expr_done
.Lix_expr_fail:
    mov rdi,[rsp+24]
    call lean_dec
    xor eax,eax
.Lix_expr_done:
    add rsp,40
    ret

# Input RDI: mapped ConstantInfo. RBP names the request, including caller
# levels reified before switching views. Return a borrowed canonical symbol.
.Lindexed_symbol:
    push rbx
    push r12
    push r13
    sub rsp,XI_FRAME
    mov r13,rsp
    mov qword ptr [r13+XI_KIND],0
    call .Lparts
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_VAL],rax
    mov [r13+XI_CV],rdx
    mov rcx,[rdx+8]
    mov [r13+XI_REQ],rcx
    cmp qword ptr [rbp+NARGS],1
    jb .Lix_bad
    mov rcx,[rbp+ARGS]
    mov [r13+XI_U],rcx
    mov qword ptr [r13+XI_V],1
    mov qword ptr [r13+XI_VLABEL],0
    mov qword ptr [r13+XI_W],0
.ifdef CACHE_V5
    mov qword ptr [r13+XI_X],0
.endif
    cmp qword ptr [rbp+RESULT_KIND],7
    je .Lix_rec_request
    cmp qword ptr [rbp+NARGS],1
    je .Lix_value_levels
    cmp qword ptr [rbp+NARGS],2
.ifdef CACHE_V5
    je .Lix_value_second
    cmp qword ptr [rbp+NARGS],3
    jne .Lix_bad
    mov rcx,[rbp+ARGS+16]
    mov [r13+XI_X],rcx
.Lix_value_second:
.else
    jne .Lix_bad
.endif
    mov rcx,[rbp+ARGS+8]
    mov [r13+XI_W],rcx
.Lix_value_levels:
    cmp qword ptr [rbp+RESULT_KIND],5
    je .Lix_inductive
    mov rsi,[rax+16]
    jmp .Lix_find_ind
.Lix_rec_request:
    cmp qword ptr [rbp+NARGS],1
    jne .Lix_two_levels
    cmp qword ptr [rax+24],1           # no parameters
    je .Lix_nullary
    jmp .Lix_load_parent
.Lix_two_levels:
    cmp qword ptr [rbp+NARGS],2
    je .Lix_motive
    cmp qword ptr [rbp+NARGS],3
.ifdef CACHE_V5
    je .Lix_motive_second
    cmp qword ptr [rbp+NARGS],4
    jne .Lix_bad
    mov rsi,[rbp+ARGS+24]
    mov [r13+XI_X],rsi
.Lix_motive_second:
.else
    jne .Lix_bad
.endif
    mov rsi,[rbp+ARGS+16]
    mov [r13+XI_W],rsi
.Lix_motive:
    mov [r13+XI_V],rcx
    mov rcx,[rbp+ARGS+8]
    mov [r13+XI_U],rcx
.Lix_load_parent:
    mov rsi,[rax+16]
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_bad
    mov rsi,rax
.Lix_find_ind:
    mov [r13+XI_PARENT],rsi
    call .Lunique_member
    test rax,rax
    jz .Lix_bad
    cmp byte ptr [rax+7],5
    jne .Lix_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Lix_bad
    mov rcx,[rdx+8]
    cmp rcx,[r13+XI_PARENT]
    jne .Lix_bad
.Lix_inductive:
    mov [r13+XI_IND],rax
    mov [r13+XI_IND_CV],rdx
    mov rcx,[rdx+8]
    mov [r13+XI_PARENT],rcx
    lea r12,[rip+.Lfamilies+8]
    mov rbx,[rip+.Lfamilies]
.Lix_find:
    test rbx,rbx
    jz .Lix_new
    cmp [r12+IX_VIEW],r14
    jne .Lix_next
    mov rcx,[r13+XI_PARENT]
    cmp [r12+IX_NAME],rcx
    jne .Lix_next
    mov rdi,[r12+IX_LEVEL]
    mov rsi,[r13+XI_U]
    cmp rdi,rsi
    je .Lix_second_level
    test rdi,rdi
    jz .Lix_bad
    test rsi,rsi
    jz .Lix_bad
    call asm_core_same_level
    test eax,eax
    jz .Lix_next
.Lix_second_level:
    mov rdi,[r12+IX_LEVEL2]
    mov rsi,[r13+XI_W]
    cmp rdi,rsi
.ifdef CACHE_V5
    je .Lix_last_level
.else
    je .Lix_select
.endif
    test rdi,rdi
    jz .Lix_bad
    test rsi,rsi
    jz .Lix_bad
    call asm_core_same_level
    test eax,eax
.ifdef CACHE_V5
    jz .Lix_next
.Lix_last_level:
    # The last slot is a second constructor name for variants. Read
    # it as a level only for the two validated three-parameter schemas.
    mov rsi,[r13+XI_X]
    cmp qword ptr [r12+IX_FORM],BX_HET
    je .Lix_match_x
    cmp qword ptr [r12+IX_FORM],BX_HET_OUT
    je .Lix_match_x
    test rsi,rsi
    jnz .Lix_bad
    jmp .Lix_select
.Lix_match_x:
    test rsi,rsi
    jz .Lix_bad
    mov rdi,[r12+IX_LEVEL3]
    cmp rdi,rsi
    je .Lix_select
    call asm_core_same_level
    test eax,eax
.endif
    jnz .Lix_select
.Lix_next:
    add r12,IX_BYTES
    dec rbx
    jmp .Lix_find
.Lix_new:
.ifdef STRUCTURE_CHECK
    mov rcx,[r13+XI_PARENT]
    st_reserved rcx,.Lix_bad
.endif
    cmp qword ptr [rip+.Lfamilies],IX_LIMIT
    jae .Lix_bad
    mov [r12+IX_VIEW],r14
    mov qword ptr [r12+IX_DOMAIN],0
    mov qword ptr [r12+IX_REL],0
    mov qword ptr [r12+IX_RELNAME],0
    mov rcx,[r13+XI_PARENT]
    mov [r12+IX_NAME],rcx
    mov rcx,[r13+XI_U]
    mov [r12+IX_LEVEL],rcx
    mov rcx,[r13+XI_W]
    mov [r12+IX_LEVEL2],rcx
    mov qword ptr [r12+IX_FORM],0
    mov rbx,[r13+XI_IND]
    mov rax,[rbx+16]
    mov [r12+IX_PARAMS],rax
    mov [r12+IX_FIELDS],rax
    mov rcx,[rbx+24]
    cmp qword ptr [r13+XI_W],0
    jne .Lbx_dimensions
    cmp rax,1
    je .Lz_family
    cmp qword ptr [r12+IX_LEVEL],0
    je .Lix_bad
    cmp rcx,1                         # unindexed witness
    jne .Lix_with_indices
    cmp rax,3
    je .Lix_indices
    cmp rax,5
    je .Lix_indices
    jmp .Lix_bad
.Lix_with_indices:
    cmp rax,5                         # 2 parameters
    jne .Lix_bad
    cmp rcx,3                         # 1 index
    je .Lix_indices
    cmp rcx,5                         # 2 indices
    jne .Lix_bad
.Lix_indices:
    mov [r12+IX_INDICES],rcx
    cmp qword ptr [rbx+48],1          # no nested inductives
    jne .Lix_bad
.ifdef CACHE_V5
    cmp qword ptr [r13+XI_X],0
    jne .Lix_single_ctor
.endif
    cmp rcx,1
    je .Lvx_probe
.Lix_single_ctor:
    cmp word ptr [rbx+56],0           # non-recursive, safe
    jne .Lix_bad
    cmp qword ptr [r13+XI_W],0
    jne .Lbx_flags
.ifdef CACHE_V5
    cmp rcx,1
    jne .Lix_reflexive_flags
    cmp byte ptr [rbx+58],0
    je .Lss_flags
    cmp byte ptr [rbx+58],1           # impredicative, Prop elimination only
    jne .Lix_bad
    cmp dword ptr [rbx+59],0
    jne .Lix_bad
    jmp .Lix_flags_ok
.Lix_reflexive_flags:
.endif
    cmp byte ptr [rbx+58],0
    jne .Lix_bad
.ifdef CACHE_V5
    cmp dword ptr [rbx+59],0x01000001  # K, no projections or eta, large elimination
    jne .Lix_bad
.endif
.Lix_flags_ok:
    mov rsi,[rbx+32]
    call .Lsingleton_ptr
    cmp rax,[r12+IX_NAME]
    jne .Lix_bad
    mov rsi,[rbx+40]
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_bad
    mov [r12+IX_CONAME],rax
    mov rbx,[r13+XI_IND_CV]
    mov rsi,[rbx+16]
    call .Lbx_params
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_ULABEL],rax
    mov rsi,[rbx+24]
    cmp qword ptr [r13+XI_W],0
    jne .Lbx_type
.ifdef CACHE_V5
    cmp qword ptr [r13+XI_KIND],J_PRODUCT
    je .Lbx_subtype
.endif
    ix_family type
    call .Lix_expr
    test rax,rax
    jz .Lbx_single
.Lix_insert_type:
    mov rdi,rax
    call .Linsert_global
    test rax,rax
    jz .Lix_bad
    mov [r12+IX_TYPE],rax

    mov rsi,[r12+IX_CONAME]
    call .Lunique_member
    test rax,rax
    jz .Lix_bad
    cmp byte ptr [rax+7],6
    jne .Lix_bad
    mov rdi,rax
    call .Lparts
    test rax,rax
    jz .Lix_bad
    mov rcx,[r12+IX_NAME]
    cmp [rax+16],rcx
    jne .Lix_bad
    cmp qword ptr [rax+24],1          # constructor 0
    jne .Lix_bad
    mov rcx,[r12+IX_PARAMS]
    cmp [rax+32],rcx
    jne .Lix_bad
    cmp qword ptr [r12+IX_INDICES],1
    je .Lix_field_count               # one or two fields for witnesses
    mov ecx,1                         # zero fields for reflexivity
.Lix_field_count:
    cmp qword ptr [r12+IX_FORM],BX_PROD
    jne 1f
    cmp qword ptr [rax+40],3
    jne 1f
    # The type alone is shared with ordinary products. Only a complete
    # one-field constructor may select a two-parameter operation below.
    mov qword ptr [r12+IX_FORM],BX_HAS
    mov qword ptr [r12+IX_FIELDS],3
1:
    cmp qword ptr [r12+IX_FORM],BX_HAS
    jb 2f
    mov rcx,[r12+IX_FIELDS]
2:
    cmp [rax+40],rcx
    jne .Lix_bad
    cmp byte ptr [rax+48],0
    jne .Lix_bad
    mov rcx,[r12+IX_CONAME]
    cmp [rdx+8],rcx
    jne .Lix_bad
    mov rbx,rdx
    mov rsi,[rdx+16]
    call .Lbx_params
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_ULABEL],rax
    mov rsi,[rbx+24]
    cmp qword ptr [r12+IX_FORM],0
    jne .Lbx_ctor
    ix_family ctor
    cmp qword ptr [r12+IX_INDICES],1
    jne .Lix_ctor_ready
    cmp qword ptr [r12+IX_PARAMS],3
    je .Lss_choose
.Lix_ctor_ready:
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    cmp qword ptr [r13+XI_KIND],J_CLASS
    jne .Lix_insert_ctor
.Lix_save_domain:
    mov rcx,[rax+24]
    cmp qword ptr [r12+IX_PARAMS],5
    jne 1f
    mov rcx,[rcx+24]
1:
    mov rcx,[rcx+16]                  # domain of the first field
    mov [r12+IX_DOMAIN],rcx
.Lix_insert_ctor:
    mov rdi,rax
    call .Linsert_global
    test rax,rax
    jz .Lix_bad
    mov [r12+IX_CTOR],rax
    cmp qword ptr [r13+XI_KIND],J_PRODUCT
    je .Lss_publish
    cmp qword ptr [r13+XI_KIND],J_CLASS
    je .Lss_publish
.Lix_commit:
    inc qword ptr [rip+.Lfamilies]
.Lix_select:
    cmp qword ptr [rbp+RESULT_KIND],7
    je .Lix_rec
    mov rax,[r12+IX_TYPE]
    cmp qword ptr [rbp+RESULT_KIND],5
    je .Lix_done
    mov rcx,[r13+XI_REQ]
    cmp rcx,[r12+IX_CONAME]
    jne .Lvx_other
    mov rax,[r12+IX_CTOR]
    jmp .Lix_done

# The elimination rule is registered separately for each motive universe.
.Lix_rec:
.ifdef CACHE_V5
    cmp qword ptr [r12+IX_FORM],VX_PSUM
    ja .Lbx_rec
.endif
    cmp qword ptr [r12+IX_FORM],VX_OPTION
    jae .Lvx_rec
    cmp qword ptr [r12+IX_FORM],0
    jne .Lbx_rec
    cmp qword ptr [r12+IX_DOMAIN],0
    jne .Lss_rec
    cmp qword ptr [r12+IX_PARAMS],1
    je .Lz_rec
    mov rax,[r12+IX_INDICES]
    cmp rax,1
    je .Lw_rec
    cmp qword ptr [rbp+NARGS],2
    jne .Lix_bad
    shr rax,1
    add rax,5
    mov [r13+XI_ARITY],rax
.Lix_intern:
    lea rbx,[rip+.Lrules+8]
    imul rdx,qword ptr [rip+.Lrules],J_BYTES
    add rdx,rbx
    mov [r13+XI_RULE],rdx
.Lix_j_find:
    cmp rbx,[r13+XI_RULE]
    je .Lix_j_new
    cmp [rbx+J_FAMILY],r12
    jne .Lix_j_next
    mov rcx,[r13+XI_REQ]
    cmp [rbx+J_NAME],rcx
    jne .Lix_j_next
    mov rdi,[rbx+J_LEVEL]
    mov rsi,[r13+XI_V]
    call asm_core_same_level
    test eax,eax
    mov rax,[rbx+J_FN]
    jnz .Lix_done
.Lix_j_next:
    add rbx,J_BYTES
    jmp .Lix_j_find
.Lix_j_new:
    cmp qword ptr [rip+.Lrules],J_LIMIT
    jae .Lix_bad
    mov rbx,[r13+XI_VAL]
    cmp qword ptr [r13+XI_KIND],J_NULLARY
    je .Lz_elim
    cmp qword ptr [r13+XI_KIND],J_VARIANT
    je .Lvx_elim
    cmp qword ptr [r13+XI_KIND],J_SUM
    je .Lbr_elim
    cmp qword ptr [r13+XI_KIND],J_PRODUCT
    je .Lw_elim
    cmp qword ptr [r13+XI_KIND],J_CLASS
    je .Lw_elim
    cmp qword ptr [r13+XI_KIND],J_WITNESS
    je .Lw_elim
    cmp qword ptr [r13+XI_KIND],J_REFLECT
    je .Ldc_reflect_elim
    cmp qword ptr [rbp+NARGS],1
    je .Lix_nullary_new
    cmp qword ptr [rbx+24],5          # 2 parameters
    jne .Lix_bad
    mov rcx,[r12+IX_INDICES]
    cmp [rbx+32],rcx
    jne .Lix_bad
    cmp qword ptr [rbx+40],3          # 1 motive
    jne .Lix_bad
    cmp qword ptr [rbx+48],3          # 1 minor
    jne .Lix_bad
    cmp word ptr [rbx+64],1           # K-like recursor, safe
    jne .Lix_bad
.Lix_two_labels:

    mov rax,[r13+XI_CV]
    mov rsi,[rax+16]
    mov rdi,r14
    mov edx,24
    call mathlib_olean_object
    test rax,rax
    jz .Lix_bad
    cmp word ptr [rax+4],24
    jne .Lix_bad
    cmp word ptr [rax+6],0x0102
    jne .Lix_bad
    mov rbx,[rax+16]
    mov rsi,[rax+8]
    call .Lix_name
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_VLABEL],rax
    mov rsi,rbx
    call .Lbx_params
    test rax,rax
    jz .Lix_bad
    cmp rax,[r13+XI_VLABEL]
    je .Lix_bad
    mov [r13+XI_ULABEL],rax
    cmp qword ptr [r13+XI_KIND],J_VARIANT
    je .Lvx_rules
    cmp qword ptr [r13+XI_KIND],J_NULLARY
    je .Lz_minor
    mov rcx,[r12+IX_CONAME]
    mov [r13+XI_PARENT],rcx           # expected rule constructor
.Lix_one_rule:
    mov rax,[r13+XI_VAL]
    mov rsi,[rax+56]
    call .Lsingleton_ptr                     # singleton List RecursorRule
    test rax,rax
    jz .Lix_bad
    mov rsi,rax
    mov rdi,r14
    mov edx,32
    call mathlib_olean_object
    test rax,rax
    jz .Lix_bad
    cmp word ptr [rax+4],32
    jne .Lix_bad
    cmp word ptr [rax+6],3
    jne .Lix_bad
    mov rcx,[r13+XI_PARENT]
    cmp [rax+8],rcx
    jne .Lix_bad
    cmp qword ptr [r13+XI_KIND],J_REFLECT
    je .Ldc_reflect_rule
    cmp qword ptr [r13+XI_KIND],J_PRODUCT
    je .Lbx_rule
    cmp qword ptr [r13+XI_KIND],J_CLASS
    je .Lss_rule
.ifndef CACHE_V5
    cmp qword ptr [r13+XI_KIND],J_WITNESS
    je .Lw_rule
.endif
    cmp qword ptr [rax+16],1          # no constructor fields
    jne .Lix_bad
    mov rsi,[rax+24]
    cmp qword ptr [r13+XI_KIND],J_NULLARY
    je .Lz_rule
    cmp qword ptr [rbp+NARGS],1
    je .Lix_unit_rule
    ix_template rhs
    jmp .Lix_match_rule
.Lix_unit_rule:
    lea rbx,[rip+.Lunit_rhs]
.Lix_match_rule:
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    mov rdi,rax
    call lean_dec
    mov rax,[r13+XI_CV]
    mov rsi,[rax+24]
    cmp qword ptr [r13+XI_KIND],J_NULLARY
    je .Lz_elim_type
    cmp qword ptr [r13+XI_KIND],J_PRODUCT
    je .Lbx_elim
    cmp qword ptr [r13+XI_KIND],J_CLASS
    je .Lss_type
    cmp qword ptr [r13+XI_KIND],J_WITNESS
    je .Lw_type
    cmp qword ptr [r13+XI_KIND],J_REFLECT
    je .Ldc_reflect_type
    lea rbx,[rip+.Lunit_elim]
    cmp qword ptr [rbp+NARGS],1
    je .Lix_match_elim
    ix_template elim
.Lix_match_elim:
    call .Lix_expr
    test rax,rax
    jz .Lix_bad
    mov rdi,rax
    call .Linsert_global
    test rax,rax
    jz .Lix_bad
    mov rbx,[r13+XI_RULE]
    mov [rbx+J_FN],rax
    mov [rbx+J_FAMILY],r12
    mov rcx,[r13+XI_REQ]
    mov [rbx+J_NAME],rcx
    mov rcx,[r13+XI_V]
    mov [rbx+J_LEVEL],rcx
    mov rcx,[r13+XI_ARITY]
    mov [rbx+J_ARITY],rcx
    mov rcx,[r13+XI_KIND]
    mov [rbx+J_KIND],rcx
    inc qword ptr [rip+.Lrules]
    jmp .Lix_done

# Empty: (M : Z -> Sort v) -> (h : Z) -> M h
# Unit:  (M : Z -> Sort v) -> M intro -> (h : Z) -> M h
# Both have exactly one motive universe. The validated parent determines
# the number of minors, flags and rules. Empty has no reduction at all.
.Lix_nullary:
    mov [r13+XI_V],rcx
    mov rsi,[rax+16]
    call .Lsingleton_ptr
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_PARENT],rax
    mov rsi,rax
    call .Lunique_member
    test rax,rax
    jz .Lix_bad
    cmp byte ptr [rax+7],5
    jne .Lix_bad
    mov rdi,rax
    call .Lrecord_symbol
    test rax,rax
    jz .Lix_bad
    mov r12,rdx
    mov rcx,[r13+XI_PARENT]
    cmp [r12+REC_NAME],rcx
    jne .Lix_bad
    cmp qword ptr [r12+REC_PARAMS],0
    jne .Lix_bad
    cmp qword ptr [r12+REC_FIELDS],0
    jne .Lix_bad
    xor eax,eax
    cmp qword ptr [r12+REC_CTOR],0
    setne al
    lea rax,[rax+rax*2]
    mov [r13+XI_ARITY],rax
    jmp .Lix_intern
.Lix_nullary_new:
    cmp qword ptr [rbx+24],1          # no parameters or indices
    jne .Lix_bad
    cmp qword ptr [rbx+32],1
    jne .Lix_bad
    cmp qword ptr [rbx+40],3          # one motive
    jne .Lix_bad
    mov rax,[r13+XI_CV]
    mov rsi,[rax+16]
    call .Lix_one_param
    test rax,rax
    jz .Lix_bad
    mov [r13+XI_VLABEL],rax
    mov rcx,[r12+REC_CTOR_NAME]
    test rcx,rcx
    jz .Lix_empty
    cmp qword ptr [rbx+48],3
    jne .Lix_bad
    cmp word ptr [rbx+64],1           # singleton K, safe
    jne .Lix_bad
    mov [r13+XI_PARENT],rcx
    jmp .Lix_one_rule
.Lix_empty:
    cmp qword ptr [rbx+48],1
    jne .Lix_bad
    cmp qword ptr [rbx+56],1          # no rules
    jne .Lix_bad
    cmp word ptr [rbx+64],0
    jne .Lix_bad
    mov rax,[r13+XI_CV]
    mov rsi,[rax+24]
    lea rbx,[rip+.Lempty_elim]
    jmp .Lix_match_elim
.Lix_bad:
    xor eax,eax
.Lix_done:
    add rsp,XI_FRAME
    pop r13
    pop r12
    pop rbx
    ret
