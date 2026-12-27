# SPDX-License-Identifier: Apache-2.0
# Reference files from tools/image-inputs.json. All names are fixed literals.
# Each record is a 64-byte hex digest followed by a NUL-terminated name.
# Runtime and metadata are checked before creating the destination.
rp_win_records:
    .ascii "097cad44085ae4ff1569bc7dad92a6f627924b31722e9c413e2a968dfa7c07b3"
    .asciz "libLeanCoreAsm.a"
    .ascii "f1c160e524cba4c1def72b7d397b6fa501e658c1d3478ba4a501a20774426610"
    .asciz "libLeanRuntimeAsm.a"
    .ascii "710473aab16eef98f1f54fe653fbb90893c9620e2776ec783644332bda6a7db5"
    .asciz "libcadical.a"
rp_win_drivers:
    .ascii "b0fe78152ce95c28f2b06f56df07162b5a5f5fce0eebf5923a6f2345f37c1005"
    .asciz "Everything.o"
    .ascii "00b4b8fb744ff578eeee5ce05a7e15390976e3bc91de05115ab3816492d536ae"
    .asciz "ReplayModules.o"
    .ascii "6780dc93197a17eba6ce5de66ea0f91dab6dbf9766ed59f06605abec8736808e"
    .asciz "Solver.o"
    .ascii "0b6d207c6c9c6904c634e019b3373b473ad8dcff35175e39557f3f5d5a87681a"
    .asciz "lean.o"
    .ascii "a8bd36813266715c38cd16c96c14ed116188973ade8d9bba839b471a230ff64d"
    .asciz "replay_budget.o"
    .ascii "0eae0c87776ce77b57e390112f3eab19527eaf45a4e1fca996991100bde5e9ca"
    .asciz "shell.o"
    .ascii "8d02191393a1bda11e42c3caf0dcba77b2c494c03b9dab0778d9b67c3134c579"
    .asciz "utf8.o"
    .byte 0
rp_win_meta:
    .ascii "8b28515ffffc5c0fe2807d8ae3735b00b324d9b7ce807dd63ff6ac8922fbce7e"
    .asciz "LICENSE"
    .ascii "9caaed67d8cd9d1c0744ad533b3ed95af756aa54c0402e38746be1f85a4e176c"
    .asciz "LICENSES/CaDiCaL/LICENSE"
    .ascii "8b28515ffffc5c0fe2807d8ae3735b00b324d9b7ce807dd63ff6ac8922fbce7e"
    .asciz "LICENSES/Lean/LICENSE"
    .ascii "0b3a608e1a0026e69d27a994a57717e2a31d0540104a86b4cdd1134f46f304aa"
    .asciz "LICENSES/Lean/LICENSES"
    .ascii "b40930bbcf80744c86c46a12bc9da056641d722716c378f5659b9e555ef833e1"
    .asciz "LICENSES/Mathlib/LICENSE"
    .ascii "30f407b845e5dabeb0962865092cb741be7b0e0d490f5afc752751eb9982a567"
    .asciz "RUNTIME.json"
    .ascii "b07fae0f3956d8f99ae1c4d7a350448efb4708e4f2e904bb8993dc621287dc39"
    .asciz "SOLVER.json"
    .ascii "d6d482873f2deb7ea26e2f0b886f4ad9c67dc889fa29d6458eb43dd8e3ff8429"
    .asciz "SUITE.json"
    .byte 0
rp_win_dirs:
    .asciz "LICENSES"
    .asciz "LICENSES/CaDiCaL"
    .asciz "LICENSES/Lean"
    .asciz "LICENSES/Mathlib"
    .byte 0
rp_elf_records:
    .ascii "d40bdc8bf67f0e0f295ad3b292eb73c1ce58b7fb03c8ad7b050051a280f5dcd3"
    .asciz "libLeanCoreAsm.a"
    .ascii "b296da67f5b5de374883b6d1182af1e0eb575c2f7e8d60788dd9f5742edb3642"
    .asciz "libLeanRuntimeAsm.a"
    .ascii "b208589ac78396a600b54664224084098618c6c2f0ebdb690972d32d8d1674f9"
    .asciz "libCadicalAsm.a"
rp_elf_drivers:
    .ascii "4605404999d00027a6d5e6f1bcd75c4ae3354792b4d36fe41684bfdfac8d9618"
    .asciz "Everything.o"
    .ascii "6706de87694f0e000b8035c6c5a411cd7487c8c88d05ad229e77d4c3c6b85152"
    .asciz "dso-handle.o"
    .ascii "8c662325f73093ceecfb763f057d3f56f5c2b743c66ebbd9834ce1737a2cb17f"
    .asciz "lean.o"
    .ascii "8be5a97ff519bb2fa4dae6385378f4ad004cd3531564cc7ce468a70de9d47de3"
    .asciz "platform.o"
    .ascii "bf2971af5927a6ff3f516838a18b62c96479ea35adb4798b95102068c66ee50e"
    .asciz "shell.o"
    .byte 0
rp_elf_meta:
    .ascii "c329507181c0968b35a151363a42c9cb3b4ca6ec177bc5e53f2634b1410ed193"
    .asciz "RUNTIME.json"
    .ascii "9caaed67d8cd9d1c0744ad533b3ed95af756aa54c0402e38746be1f85a4e176c"
    .asciz "sources/LICENSES/CaDiCaL/LICENSE"
    .ascii "8b28515ffffc5c0fe2807d8ae3735b00b324d9b7ce807dd63ff6ac8922fbce7e"
    .asciz "sources/LICENSES/Lean/LICENSE"
    .ascii "0b3a608e1a0026e69d27a994a57717e2a31d0540104a86b4cdd1134f46f304aa"
    .asciz "sources/LICENSES/Lean/LICENSES"
    .byte 0
rp_elf_dirs:
    .asciz "sources"
    .asciz "sources/LICENSES"
    .asciz "sources/LICENSES/CaDiCaL"
    .asciz "sources/LICENSES/Lean"
    .byte 0
