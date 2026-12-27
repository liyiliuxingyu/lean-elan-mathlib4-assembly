/* SPDX-License-Identifier: Apache-2.0
 * Small lossless x86-64 rendering checks, independent of LLVM and the archives. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern __attribute__((sysv_abi)) int lean_asm_render_x64(
    const unsigned char *, size_t, char *, size_t);
extern __attribute__((sysv_abi)) int lean_asm_encode_x64(
    const char *, size_t, unsigned char *, void *);

#define CHECK(expr) do { if (!(expr)) { \
    fprintf(stderr, "line %d: %s\n", __LINE__, #expr); exit(1); } } while (0)

static void roundtrip(const char *expected, const unsigned char *bytes, size_t size) {
    char line[224];
    unsigned char out[16], fix[32];
    CHECK(lean_asm_render_x64(bytes, size, line, sizeof line - 1) == 0);
    for (size_t n = 0; n < size; ++n)
        CHECK(lean_asm_render_x64(bytes, n, line, sizeof line) == 0);
    CHECK(lean_asm_render_x64(bytes, size, line, sizeof line) == (int)size);
    CHECK(!strcmp(line, expected));
    CHECK(lean_asm_encode_x64(line, strlen(line), out, fix) == (int)size);
    CHECK(!memcmp(out, bytes, size));
}

#define CASE(text, bytes) roundtrip("\t" text, (const unsigned char *)(bytes), sizeof(bytes) - 1)
int main(void) {
    CASE("mov\trdx, qword ptr gs:[88]", "\x65\x48\x8b\x14\x25\x58\0\0\0");
    CASE("mov\trax, qword ptr fs:[0]", "\x64\x48\x8b\x04\x25\0\0\0\0");
    CASE("{disp32} mov\trax, qword ptr [rax]", "\x48\x8b\x80\0\0\0\0");
    CASE("{disp32} inc\tqword ptr [rsp - 1]", "\x48\xff\x84\x24\xff\xff\xff\xff");
    CASE("data16 lea\trdi, [rip]", "\x66\x48\x8d\x3d\0\0\0\0");
    CASE("data16 data16 rex64 call\t0", "\x66\x66\x48\xe8\0\0\0\0");
    CASE("rex64 jmp\tr12", "\x49\xff\xe4");
    CASE("rex64 jmp\tqword ptr [rax + 8]", "\x48\xff\x60\x08");
    CASE("psrlq\txmm9, xmm2", "\x66\x44\x0f\xd3\xca");
    CASE("psrlq\txmm1, 1", "\x66\x0f\x73\xd1\x01");
    CASE("shld\teax, esi, 1", "\x0f\xa4\xf0\x01");
    CASE("cmpneqpd\txmm5, xmm0", "\x66\x0f\xc2\xe8\x04");
    CASE("cmpxchg\tqword ptr [rcx + 8*r15], rbp", "\x4a\x0f\xb1\x2c\xf9");
    CASE("cvtsi2sd\txmm0, dword ptr [rcx + 4312]", "\xf2\x0f\x2a\x81\xd8\x10\0\0");
    CASE("pause", "\xf3\x90");
    CASE("ud2", "\x0f\x0b");
    CASE(".nops 2", "\x66\x90");
    CASE("{disp32} jmp\t0", "\xe9\0\0\0\0");
    const char *bad[] = {
        "rex64 ret", "rex64 inc rax", "rex64 jmp 0", "rex64 .nops 3",
        "data16 ret", "data16 data16 call 0", "data16 lea rdi, [rbx]",
        "data16 data16 rex64 jmp 0", "data16 data16 rex64 .nops 8",
        "mov rax, qword ptr ds:[0]", "mov eax, dword ptr gs:[0]",
        "mov qword ptr gs:[8], rax", "mov rax, qword ptr gs:fs:[0]",
        "{disp32} mov rax, rcx", "{disp32} rex64 jmp rax",
        "movhpd xmm1, xmm2", "psrad dword ptr [rax], 1",
        "movmskps ecx, xmmword ptr [rdi]", "pextrw eax, xmm2, 256"
    };
    unsigned char out[16], fix[32];
    for (size_t i = 0; i < sizeof bad / sizeof bad[0]; ++i) {
        if (lean_asm_encode_x64(bad[i], strlen(bad[i]), out, fix)) {
            fprintf(stderr, "unexpectedly accepted %s\n", bad[i]);
            return 1;
        }
    }
    /* Ignored REX in a NOP or an unknown CMP predicate must not silently
     * change an instruction. Reject even when a decoder can name it. */
    const unsigned char unknown[][5] = {
        {0x48,0x90}, {0x65,0x48,0x8b,0xc0}, {0x66,0x0f,0xc2,0xe8,0x05},
        {0x66,0x0f,0x72,0xf0,0x08}, {0x0f,0x18,0xd9},
        {0x66,0x0f,0xd7,0x10}, {0x66,0x0f,0x17,0xca},
    };
    char line[224];
    for (size_t i = 0; i < sizeof unknown / sizeof unknown[0]; ++i)
        CHECK(!lean_asm_render_x64(unknown[i], sizeof unknown[i], line, sizeof line));
    puts("OK: exact x86-64 spelling and rejection cases");
    return 0;
}
