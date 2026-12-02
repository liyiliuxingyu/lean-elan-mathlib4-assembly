# SPDX-License-Identifier: Apache-2.0
# Lean Init 6caaee842e9495688c1567e78c0e68dbb96942aa. Each monomorphic
# theorem has a result A ↔ B. The two preorder patterns describe A then B.
# Numbered leaves select actual arguments from last to first. In particular
# @exists_prop takes {b a : Prop}, in that order, in the pinned environment.
.equ IF12_FALSE, 6
.equ IF12_OR, 7
.equ IF12_NOT, 8
.equ IF12_ARROW, 9
.equ IF12_EXISTS_PROP, 10
.Lif_exists: .asciz "Exists"
.Lif_not: .asciz "Not"
.macro signature12 label, spelling, shape:vararg
.Lif_name_\label: .asciz "\spelling"
.Lif_shape_\label: .byte \shape
.endm
signature12 exists, exists_prop, IF12_EXISTS_PROP,0,1, IF11_AND,0,1
signature12 and_imp, and_imp, IF12_ARROW,IF11_AND,2,1,0, IF12_ARROW,2,IF12_ARROW,1,0
signature12 not_and, not_and, IF12_NOT,IF11_AND,1,0, IF12_ARROW,1,IF12_NOT,0
signature12 not_or, not_or, IF12_NOT,IF12_OR,1,0, IF11_AND,IF12_NOT,1,IF12_NOT,0
signature12 or_imp, or_imp, IF12_ARROW,IF12_OR,2,1,0, IF11_AND,IF12_ARROW,2,0,IF12_ARROW,1,0
signature12 not_false, not_false_iff, IF12_NOT,IF12_FALSE, IF11_TRUE
signature12 not_true, not_true, IF12_NOT,IF11_TRUE, IF12_FALSE
signature12 and_left, and_left_comm, IF11_AND,2,IF11_AND,1,0, IF11_AND,1,IF11_AND,2,0
signature12 or_comm, or_comm, IF12_OR,1,0, IF12_OR,0,1
signature12 imp_self, imp_self, IF12_ARROW,0,0, IF11_TRUE
signature12 and_self, and_self_iff, IF11_AND,0,0, 0
signature12 not_not14, Classical.not_not, IF12_NOT,IF12_NOT,0, 0
.purgem signature12

.macro rules12_entries
    iff_init_rule .Lif_name_exists, .Lif_shape_exists, 2, 0
    iff_init_rule .Lif_name_and_imp, .Lif_shape_and_imp, 3, 0
    iff_init_rule .Lif_name_not_and, .Lif_shape_not_and, 2, 0
    iff_init_rule .Lif_name_not_or, .Lif_shape_not_or, 2, 0
    iff_init_rule .Lif_name_or_imp, .Lif_shape_or_imp, 3, 0
    iff_init_rule .Lif_name_not_false, .Lif_shape_not_false, 0, 0
    iff_init_rule .Lif_name_not_true, .Lif_shape_not_true, 0, 0
    iff_init_rule .Lif_name_and_left, .Lif_shape_and_left, 3, 0
    iff_init_rule .Lif_name_or_comm, .Lif_shape_or_comm, 2, 0
    iff_init_rule .Lif_name_imp_self, .Lif_shape_imp_self, 1, 0
    iff_init_rule .Lif_name_and_self, .Lif_shape_and_self, 1, 0
    iff_init_rule .Lif_name_not_not14, .Lif_shape_not_not14, 1, 0
.endm
