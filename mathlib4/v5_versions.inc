# SPDX-License-Identifier: Apache-2.0
# Fixed 33-byte version field and 40-byte build ID in the v5 header.
.section .rodata
.Lv5_nightly:
    .asciz "4.39.0-nightly-2026-12-19"
    .zero 33-(.-.Lv5_nightly)
    .ascii "d633083e56e123dccdbeb6ca4e392fa47ad54e5a"
.Lv5_pre:
    .asciz "4.39.0-pre"
    .zero 33-(.-.Lv5_pre)
    .ascii "fed0884904026e1ec30c1dc41ea8f0be88d9ad12"
