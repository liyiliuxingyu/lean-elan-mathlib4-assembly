# SPDX-License-Identifier: Apache-2.0
.macro stCheck root, rec, verdict
    lea rdi, [rip+.Lview]
    mov esi, \root - .Limage
    mov edx, \rec - .Limage
    call mathlib_replay_closed_decl
    result \verdict, "statement \root with record \rec expected \verdict"
.endm
    stCheck stMapOk, stOkRec, 1
    stCheck stPredOk, stPredRec, 1
    stCheck eqTT, stMonoRec, 1
    closed stMapOk, 0               # the legacy ABI supplies no universe parameters
    stCheck stMapOk, stMissingRec, 0
    stCheck stMapOk, stDupRec, 0
    stCheck stMapOk, stListCycleRec, 0
    stCheck stMapOk, stBadNameRec, 0
    stCheck stWrongLevel, stBadURec, 0
    stCheck stWrongLhs, stLeftRec, 0
    stCheck stWrongRhs, stRightRec, 0
    stCheck stBadApply, stApplyRec, 0
    stCheck stBadCarrier, stCarrierRec, 0
    stCheck stMetavar, stMetaRec, 0
    stCheck stCycle, stCycleRec, 0
    stCheck stPredBad, stPredBadRec, 0
    stCheck stMapOk, stPredRec, 0    # record belongs to another type
    stCheck truth, .Limage, 0        # missing required ConstantInfo offset
    stCheck truth, .Lend, 0
