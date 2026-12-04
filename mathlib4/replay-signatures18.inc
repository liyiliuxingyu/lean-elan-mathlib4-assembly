# SPDX-License-Identifier: Apache-2.0
# Each row declares the pinned name, the number of explicit proposition
# arguments, and both endpoint trees. Leaves are numbered last argument first.
.equ IF18_IFF, 11
.equ IF18_PROP_EQ, 12
.macro signature18 spelling, argc, shape:vararg
    .pushsection .rodata.replay_signatures,"a",@progbits
.Lname18_\spelling:  .asciz "\spelling"
.Lshape18_\spelling: .byte \shape
    .popsection
    iff_init_rule .Lname18_\spelling, .Lshape18_\spelling, \argc, 0
.endm

.macro iff18_entries
    signature18 imp_false, 1, IF12_ARROW,0,IF12_FALSE, IF12_NOT,0
    signature18 true_imp_iff, 1, IF12_ARROW,IF11_TRUE,0, 0
    signature18 false_imp_iff, 1, IF12_ARROW,IF12_FALSE,0, IF11_TRUE
    signature18 eq_iff_iff, 2, IF18_PROP_EQ,1,0, IF18_IFF,1,0
    signature18 or_self_iff, 1, IF12_OR,0,0, 0
    signature18 or_assoc, 3, IF12_OR,IF12_OR,2,1,0, IF12_OR,2,IF12_OR,1,0
    signature18 or_left_comm, 3, IF12_OR,2,IF12_OR,1,0, IF12_OR,1,IF12_OR,2,0
    signature18 iff_comm, 2, IF18_IFF,1,0, IF18_IFF,0,1
    signature18 and_or_left, 3, IF11_AND,2,IF12_OR,1,0, IF12_OR,IF11_AND,2,1,IF11_AND,2,0
    signature18 or_and_right, 3, IF11_AND,IF12_OR,2,1,0, IF12_OR,IF11_AND,2,0,IF11_AND,1,0
    signature18 or_and_left, 3, IF12_OR,2,IF11_AND,1,0, IF11_AND,IF12_OR,2,1,IF12_OR,2,0
    signature18 and_or_right, 3, IF12_OR,IF11_AND,2,1,0, IF11_AND,IF12_OR,2,0,IF12_OR,1,0
.endm

.macro prop_eq18_entries
    signature18 and_true,  1, IF11_AND,0,IF11_TRUE, 0
    signature18 true_and,  1, IF11_AND,IF11_TRUE,0, 0
    signature18 and_false, 1, IF11_AND,0,IF12_FALSE, IF12_FALSE
    signature18 false_and, 1, IF11_AND,IF12_FALSE,0, IF12_FALSE
    signature18 and_self,  1, IF11_AND,0,0, 0
    signature18 or_true,   1, IF12_OR,0,IF11_TRUE, IF11_TRUE
    signature18 true_or,   1, IF12_OR,IF11_TRUE,0, IF11_TRUE
    signature18 or_false,  1, IF12_OR,0,IF12_FALSE, 0
    signature18 false_or,  1, IF12_OR,IF12_FALSE,0, 0
    signature18 or_self,   1, IF12_OR,0,0, 0
    signature18 iff_self,  1, IF18_IFF,0,0, IF11_TRUE
    signature18 iff_true,  1, IF18_IFF,0,IF11_TRUE, 0
    signature18 true_iff,  1, IF18_IFF,IF11_TRUE,0, 0
    signature18 iff_false, 1, IF18_IFF,0,IF12_FALSE, IF12_NOT,0
    signature18 false_iff, 1, IF18_IFF,IF12_FALSE,0, IF12_NOT,0
    signature18 false_implies, 1, IF12_ARROW,IF12_FALSE,0, IF11_TRUE
    signature18 true_implies, 1, IF12_ARROW,IF11_TRUE,0, 0
    signature18 not_false_eq_true, 0, IF12_NOT,IF12_FALSE, IF11_TRUE
    signature18 not_true_eq_false, 0, IF12_NOT,IF11_TRUE, IF12_FALSE
.endm
