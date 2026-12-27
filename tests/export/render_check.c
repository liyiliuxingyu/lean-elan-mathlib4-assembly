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
    CASE("movsd\tdword ptr es:[rdi], dword ptr [rsi]", "\xa5");
    CASE("movsd\txmm0, qword ptr [rcx]", "\xf2\x0f\x10\x01");
    CASE("fld\ttbyte ptr [rsp + 64]", "\xdb\x6c\x24\x40");
    CASE("fstp\ttbyte ptr [r9]", "\x41\xdb\x39");
    CASE("fld\tqword ptr [rip - 22]", "\xdd\x05\xea\xff\xff\xff");
    CASE("fcomp\tqword ptr [rip - 37]", "\xdc\x1d\xdb\xff\xff\xff");
    CASE("fnstcw\tword ptr [rsp + 4]", "\xd9\x7c\x24\x04");
    CASE("fldcw\tword ptr [rsp]", "\xd9\x2c\x24");
    CASE("fld\tst(7)", "\xd9\xc7");
    CASE("fstp\tst(0)", "\xdd\xd8");
    CASE("fcmovne\tst, st(1)", "\xdb\xc9");
    CASE("fsub\tst(1), st", "\xdc\xe9");
    CASE("fsub\tst, st(2)", "\xd8\xe2");
    CASE("fnstsw\tax", "\xdf\xe0");
    CASE("fprem", "\xd9\xf8");
    CASE("wait", "\x9b");
    CASE("sahf", "\x9e");
    CASE("pause", "\xf3\x90");
    CASE("ud2", "\x0f\x0b");
    CASE(".nops 2", "\x66\x90");
    CASE("{disp32} jmp\t0", "\xe9\0\0\0\0");
    CASE("rep\t\tmovsq\tqword ptr es:[rdi], qword ptr [rsi]", "\xf3\x48\xa5");
    CASE("lea\tr9d, [edx + 1]", "\x67\x44\x8d\x4a\x01");
    CASE("shld\tr14, rbx, cl", "\x49\x0f\xa5\xde");
    CASE("xchg\tr9, rbx", "\x4c\x87\xcb");
    CASE("bswap\tr8", "\x49\x0f\xc8");
    CASE("cmpxchg16b\txmmword ptr [r9]", "\x49\x0f\xc7\x09");
    CASE("pslld\txmm0, 8", "\x66\x0f\x72\xf0\x08");
    CASE("psrldq\txmm0, 8", "\x66\x0f\x73\xd8\x08");
    CASE("blendvps\txmm3, xmm5, xmm0", "\x66\x0f\x38\x14\xdd");
    CASE("vzeroupper", "\xc5\xf8\x77");
    CASE("vmovdqa\txmm6, xmm14", "\xc5\x79\x7f\xf6");
    CASE("vmovdqa\tymm7, ymm15", "\xc5\x7d\x7f\xff");
    CASE("vmovups\tymmword ptr [r8 + 32], ymm1", "\xc4\xc1\x7c\x11\x48\x20");
    CASE("vpcmpeqb\txmm2, xmm0, xmmword ptr [r10 + rsi]", "\xc4\xc1\x79\x74\x14\x32");
    CASE("vpsrlq\tymm1, ymm13, 1", "\xc4\xc1\x75\x73\xd5\x01");
    CASE("vinserti128\tymm1, ymm1, xmm2, 1", "\xc4\xe3\x75\x38\xca\x01");
    CASE("vblendvps\tymm3, ymm6, ymm7, ymm3", "\xc4\xe3\x4d\x4a\xdf\x30");
    CASE("vpmaskmovd\tymmword ptr [rax], ymm1, ymm0", "\xc4\xe2\x75\x8e\x00");
    CASE("vpbroadcastw\tymm2, word ptr [rip + 64]", "\xc4\xe2\x7d\x79\x15\x40\0\0\0");
    CASE("shrx\trcx, r10, rcx", "\xc4\xc2\xf3\xf7\xca");
    CASE("rorx\tebx, ebx, 1", "\xc4\xe3\x7b\xf0\xdb\x01");
    const char *bad[] = {
        "shld eax, esi, dl", "lea r9d, [edx + rsi]", "rep movsb", "vzeroupper xmm0",
        "blendvps xmm3, xmm5, xmm1", "vpxor xmm0, ymm1, xmm2", "shrx eax, ecx, rdx",
        "vpsrlq ymm1, dword ptr [rdi], 1", "vpslld ymm0, ymm1, 256",
        "vblendvps ymm0, ymm1, ymm2, xmm3", "vblendvps ymm0, ymm1, ymm2, ymm3, ymm4",
        "vpbroadcastw ymm2, dword ptr [rip + 64]", "vextracti128 ymm1, ymm2, 0",
        "rex64 ret", "rex64 inc rax", "rex64 jmp 0", "rex64 .nops 3",
        "data16 ret", "data16 data16 call 0", "data16 lea rdi, [rbx]",
        "data16 data16 rex64 jmp 0", "data16 data16 rex64 .nops 8",
        "mov rax, qword ptr ds:[0]", "mov eax, dword ptr gs:[0]",
        "fld\tst(8)", "fld\tst(-1)", "faddp\tst, st(0)", "fld tbyte ptr rax",
        "fnstcw dword ptr [rdi]", "fst tbyte ptr [rdi]", "fld word ptr [rsi]",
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
        {0xc4,0xe0,0x79,0x6f,0xc0}, {0xc5,0xe9,0x6f,0xc0}, {0xc5,0xff,0x77},
        {0x66,0xdb,0x39}, {0x44,0xdd,0x00}, {0xd9,0x08},
        {0x48,0x90}, {0x65,0x48,0x8b,0xc0}, {0x66,0x0f,0xc2,0xe8,0x05},
        {0x66,0x0f,0x72,0xe8,0x08}, {0x0f,0x18,0xd9},
        {0x66,0x0f,0xd7,0x10}, {0x66,0x0f,0x17,0xca},
    };
    char line[224];
    for (size_t i = 0; i < sizeof unknown / sizeof unknown[0]; ++i)
        CHECK(!lean_asm_render_x64(unknown[i], sizeof unknown[i], line, sizeof line));
    puts("OK: exact x86-64 spelling and rejection cases");
    return 0;
}
