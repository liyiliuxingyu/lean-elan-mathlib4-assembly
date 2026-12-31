# SPDX-License-Identifier: Apache-2.0
# Fixed resource directory for one neutral dialog and one application manifest.
resource_tree:
    .zero 12
    .short 0,2
    .long 5,0x80000020,24,0x80000050    # RT_DIALOG, RT_MANIFEST
    .zero 12
    .short 0,1
    .long 100,0x80000038
    .zero 12
    .short 0,1
    .long 0,0x80                        # neutral language
    .zero 12
    .short 0,1
    .long 1,0x80000068
    .zero 12
    .short 0,1
    .long 0,0x90
.if (.-resource_tree)!=128
.error "unexpected resource directory length"
.endif
