# SPDX-License-Identifier: Apache-2.0
# Additional Init signatures. See replay-rules11-iff-init.inc for the prefix
# language. IF20_ARG3 names the fourth actual argument counted from the end.
.equ IF20_EXISTS, 13
.equ IF20_APP, 14
.equ IF20_B0, 15
.equ IF20_B1, 16
.equ IF20_NE, 17
.equ IF20_ARG3, 18
.equ IF20_LAMBDA, 19
.equ IF20_EXINTRO, 20
.equ IF20_SUBTYPE, 21
.equ IF20_SUBMK, 22
.equ IF20_PROD, 23
.equ IF20_PRODMK, 24
.equ SORT20, 1
.equ NONEMPTY20, 2
.equ SUBSINGLETON20, 3
.Lne20: .asciz "Ne"
.Lnonempty20: .asciz "Nonempty"
.Lsubsingleton20: .asciz "Subsingleton"
.Lexintro20: .asciz "Exists.intro"
.Lsubtype20: .asciz "Subtype"
.Lsubmk20: .asciz "Subtype.mk"
.Lprod20: .asciz "Prod"
.Lprodmk20: .asciz "Prod.mk"
.Lprodall20: .asciz "Prod.forall"
.Lprodpattern20:
    .byte IF12_ARROW,IF20_PROD,2,1,IF20_APP,0,IF20_B0
    .byte IF12_ARROW,2,IF12_ARROW,1,IF20_APP,0,IF20_PRODMK,2,1,IF20_B1,IF20_B0
.macro poly20 label, spelling, argc, extra, shape:vararg
    .pushsection .rodata.replay_signatures,"a",@progbits
.Lname20_\label:  .asciz "\spelling"
.Lshape20_\label: .byte \shape
    .popsection
    iff_init_rule .Lname20_\label, .Lshape20_\label, \argc, 1, \extra
.endm

.macro iff20_entries
    signature18 and_congr_right_iff, 3, IF18_IFF,IF11_AND,2,1,IF11_AND,2,0, IF12_ARROW,2,IF18_IFF,1,0
    # Init declares the arguments in the order a, c, b.
    signature18 and_congr_left_iff, 3, IF18_IFF,IF11_AND,2,1,IF11_AND,0,1, IF12_ARROW,1,IF18_IFF,2,0
    signature18 and_iff_left_iff_imp, 2, IF18_IFF,IF11_AND,1,0,1, IF12_ARROW,1,0
    signature18 and_iff_right_iff_imp, 2, IF18_IFF,IF11_AND,1,0,0, IF12_ARROW,0,1
    signature18 iff_self_and, 2, IF18_IFF,1,IF11_AND,1,0, IF12_ARROW,1,0
    signature18 iff_and_self, 2, IF18_IFF,1,IF11_AND,0,1, IF12_ARROW,1,0
    signature18 iff_def, 2, IF18_IFF,1,0, IF11_AND,IF12_ARROW,1,0,IF12_ARROW,0,1
    signature18 Iff.comm, 2, IF18_IFF,1,0, IF18_IFF,0,1
    signature18 Classical.not_imp, 2, IF12_NOT,IF12_ARROW,1,0, IF11_AND,1,IF12_NOT,0
    signature18 Classical.or_iff_not_imp_left, 2, IF12_OR,1,0, IF12_ARROW,IF12_NOT,1,0
    signature18 Classical.or_iff_not_imp_right, 2, IF12_OR,1,0, IF12_ARROW,IF12_NOT,0,1

    poly20 necomm, ne_comm, 3, 0, IF20_NE,2,1,0, IF20_NE,2,0,1
    poly20 neself, ne_self_iff_false, 2, 0, IF20_NE,1,0,0, IF12_FALSE
    poly20 imp, imp_true_iff, 1, SORT20, IF12_ARROW,0,IF11_TRUE, IF11_TRUE
    poly20 all, forall_const, 3, NONEMPTY20, IF12_ARROW,1,2, 2
    poly20 ex, exists_const, 3, NONEMPTY20, IF20_EXISTS,1,2, 2
    poly20 singleton, eq_iff_true_of_subsingleton, 4, SUBSINGLETON20, IF11_EQ,IF20_ARG3,1,0, IF11_TRUE

    # A predicate is recovered by matching its lifted application to the
    # variable introduced by this signature, never by guessing its type.
    poly20 both, forall_and, 3, SORT20, IF12_ARROW,2,IF11_AND,IF20_APP,1,IF20_B0,IF20_APP,0,IF20_B0, IF11_AND,IF12_ARROW,2,IF20_APP,1,IF20_B0,IF12_ARROW,2,IF20_APP,0,IF20_B0
    poly20 either, exists_or, 3, 0, IF20_EXISTS,2,IF12_OR,IF20_APP,1,IF20_B0,IF20_APP,0,IF20_B0, IF12_OR,IF20_EXISTS,2,IF20_APP,1,IF20_B0,IF20_EXISTS,2,IF20_APP,0,IF20_B0
    poly20 andl, exists_and_left, 3, 0, IF20_EXISTS,2,IF11_AND,0,IF20_APP,1,IF20_B0, IF11_AND,0,IF20_EXISTS,2,IF20_APP,1,IF20_B0
    poly20 andr, exists_and_right, 3, 0, IF20_EXISTS,2,IF11_AND,IF20_APP,1,IF20_B0,0, IF11_AND,IF20_EXISTS,2,IF20_APP,1,IF20_B0,0
    poly20 eximp, exists_imp, 3, 0, IF12_ARROW,IF20_EXISTS,2,IF20_APP,1,IF20_B0,0, IF12_ARROW,2,IF12_ARROW,IF20_APP,1,IF20_B0,0
    poly20 eql, exists_eq_left, 3, 0, IF20_EXISTS,2,IF11_AND,IF11_EQ,2,IF20_B0,0,IF20_APP,1,IF20_B0, IF20_APP,1,0
    poly20 eqr, exists_eq_right, 3, 0, IF20_EXISTS,2,IF11_AND,IF20_APP,1,IF20_B0,IF11_EQ,2,IF20_B0,0, IF20_APP,1,0
    poly20 eqlp, "exists_eq_left'", 3, 0, IF20_EXISTS,2,IF11_AND,IF11_EQ,2,0,IF20_B0,IF20_APP,1,IF20_B0, IF20_APP,1,0
    poly20 eqrp, "exists_eq_right'", 3, 0, IF20_EXISTS,2,IF11_AND,IF20_APP,1,IF20_B0,IF11_EQ,2,0,IF20_B0, IF20_APP,1,0
    poly20 eqall, forall_eq, 3, 0, IF12_ARROW,2,IF12_ARROW,IF11_EQ,2,IF20_B0,0,IF20_APP,1,IF20_B1, IF20_APP,1,0
    poly20 eqallp, "forall_eq'", 3, 0, IF12_ARROW,2,IF12_ARROW,IF11_EQ,2,0,IF20_B0,IF20_APP,1,IF20_B1, IF20_APP,1,0
    poly20 eqor, forall_eq_or_imp, 4, 0, IF12_ARROW,IF20_ARG3,IF12_ARROW,IF12_OR,IF11_EQ,IF20_ARG3,IF20_B0,0,IF20_APP,1,IF20_B0,IF20_APP,2,IF20_B1, IF11_AND,IF20_APP,2,0,IF12_ARROW,IF20_ARG3,IF12_ARROW,IF20_APP,1,IF20_B0,IF20_APP,2,IF20_B1
    poly20 exeqor, exists_eq_or_imp, 4, 0, IF20_EXISTS,IF20_ARG3,IF11_AND,IF12_OR,IF11_EQ,IF20_ARG3,IF20_B0,0,IF20_APP,1,IF20_B0,IF20_APP,2,IF20_B0, IF12_OR,IF20_APP,2,0,IF20_EXISTS,IF20_ARG3,IF11_AND,IF20_APP,1,IF20_B0,IF20_APP,2,IF20_B0
    poly20 index, forall_exists_index, 3, 0, IF12_ARROW,IF20_EXISTS,2,IF20_APP,1,IF20_B0,IF20_APP,0,IF20_B0, IF12_ARROW,2,IF12_ARROW,IF20_APP,1,IF20_B0,IF20_APP,0,IF20_EXINTRO,2,IF20_LAMBDA,2,IF20_APP,1,IF20_B0,IF20_B1,IF20_B0
    poly20 subtype, Subtype.forall, 3, 0, IF12_ARROW,IF20_SUBTYPE,2,IF20_LAMBDA,2,IF20_APP,1,IF20_B0,IF20_APP,0,IF20_B0, IF12_ARROW,2,IF12_ARROW,IF20_APP,1,IF20_B0,IF20_APP,0,IF20_SUBMK,2,IF20_LAMBDA,2,IF20_APP,1,IF20_B0,IF20_B1,IF20_B0
    iff_init_rule .Lprodall20, .Lprodpattern20, 3, 2
.endm
