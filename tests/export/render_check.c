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
static void segment_sources(void) {
    static const char *const alu[] = {"add", "or", "adc", "sbb", "and", "sub", "xor", "cmp"};
    static const char *const reg[] = {
        "rax", "rcx", "rdx", "rbx", "rsp", "rbp", "rsi", "rdi",
        "r8", "r9", "r10", "r11", "r12", "r13", "r14", "r15"
    };
    for (unsigned s = 0; s < 2; ++s) {
        for (unsigned op = 0; op < 8; ++op) {
            for (unsigned r = 0; r < 16; ++r) {
                /* Includes GCC's 64 48 2b 14 25 28 00 00 00 stack check. */
                const unsigned char code[] = {
                    0x64 + s, 0x48 + (r >> 3) * 4, 3 + op * 8, 4 + (r & 7) * 8,
                    0x25, 40, 0, 0, 0
                };
                char line[80];
                snprintf(line, sizeof line, "\t%s\t%s, qword ptr %cs:[40]", alu[op], reg[r], s ? 'g' : 'f');
                roundtrip(line, code, sizeof code);
            }
        }
    }
}

int main(void) {
    segment_sources();
    CASE("sub\trdx, qword ptr fs:[rbx + 40]", "\x64\x48\x2b\x53\x28");
    CASE("cmp\tr10, qword ptr gs:[r9 - 8]", "\x65\x4d\x3b\x51\xf8");
    CASE("xor\trax, qword ptr fs:[rip]", "\x64\x48\x33\x05\0\0\0\0");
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
    CASE("cmpnltpd\txmm5, xmm0", "\x66\x0f\xc2\xe8\x05");
    CASE("{disp8} aesenclast\txmm2, xmmword ptr [rsp]", "\x66\x0f\x38\xdd\x54\x24\x00");
    CASE("data16 adcx\tr12, r8", "\x66\x66\x4d\x0f\x38\xf6\xe0");
    CASE("addr32 addr32 mov\trdx, r8", "\x67\x67\x4c\x89\xc2");
    CASE("addr32 vpaddq\tymm9, ymm9, ymm10", "\x67\xc4\x41\x35\xd4\xca");
    CASE("ds jne\t37", "\x3e\x75\x25");
    CASE("{disp32} ds mulx\tr12, rax, qword ptr [rsi + 32]",
         "\x3e\xc4\x62\xfb\xf6\xa6\x20\0\0\0");
    CASE("data16 mov\trbx, qword ptr [rdi]", "\x66\x48\x8b\x1f");
    CASE("rep\t\tmovsw\tword ptr es:[rdi], word ptr [rsi]", "\xf3\x66\xa5");

    /* Independent GNU as vectors. Only compare bytes, never execute them. */
    CASE("{evex} vpxord\tzmm31 {k6} {z}, zmm17, zmm28", "\x62\x01\x75\xc6\xef\xfc");
    CASE("{evex} vpxorq\txmm17 {k3}, xmm21, xmm23", "\x62\xa1\xd5\x03\xef\xcf");
    CASE("{evex} vpsubq\tymm24 {k2}, ymm4, ymmword ptr [r12 + 4*r13 - 4096]", "\x62\x01\xdd\x2a\xfb\x44\xac\x80");
    CASE("{evex} vmovdqa32\tzmm17, zmmword ptr [r13 + 8128]", "\x62\xc1\x7d\x48\x6f\x4d\x7f");
    CASE("{evex} vmovdqa32\tzmm17, zmmword ptr [r13 + 8192]", "\x62\xc1\x7d\x48\x6f\x8d\x00\x20\x00\x00");
    CASE("{evex} vmovdqu8\tzmmword ptr [r11 + 63] {k3}, zmm31", "\x62\x41\x7f\x4b\x7f\xbb\x3f\x00\x00\x00");
    CASE("{evex} vmovdqu64\txmm16 {k4} {z}, xmmword ptr [r9 - 2048]", "\x62\xc1\xfe\x8c\x6f\x41\x80");
    CASE("{evex} vpbroadcastq\tzmm9, qword ptr [rbx - 1024]", "\x62\x72\xfd\x48\x59\x4b\x80");
    CASE("{evex} vpbroadcastq\tzmm31, r9", "\x62\x42\xfd\x48\x7c\xf9");
    CASE("{evex} vpsrlq\tzmm29, zmm30, 21", "\x62\x91\x95\x40\x73\xd6\x15");
    CASE("{evex} vextracti64x4\tymmword ptr [r11 + 64], zmm21, 1", "\x62\xc3\xfd\x48\x3b\x6b\x02\x01");
    CASE("{evex} vinserti32x4\tzmm1, zmm29, xmmword ptr [r11 - 64], 2", "\x62\xd3\x15\x40\x38\x4b\xfc\x02");
    CASE("{evex} vpcmpuq\tk3, zmm16, zmm31, 2", "\x62\x93\xfd\x40\x1e\xdf\x02");
    CASE("vprotd\txmm1, xmm13, 27", "\x8f\xc8\x78\xc2\xcd\x1b");
    CASE("rorx\tr11, r10, 3", "\xc4\x43\xfb\xf0\xda\x03");
    CASE("shrx\tr9, r10, r11", "\xc4\x42\xa3\xf7\xca");
    CASE("{evex} {load} vmovq\txmm18, qword ptr [r8 + 8]", "\x62\xc1\xfd\x08\x6e\x50\x01");
    CASE("{evex} {store} vmovq\tqword ptr [r9 - 8], xmm23", "\x62\xc1\xfd\x08\x7e\x79\xff");
    CASE("vpmovzxdq\tymm12, xmmword ptr [r8 + 16]", "\xc4\x42\x7d\x35\x60\x10");
    CASE("fcomip\tst, st(4)", "\xdf\xf4");
    CASE("fyl2x", "\xd9\xf1");
    CASE("mov\tqword ptr gs:[ecx], rdx", "\x65\x67\x48\x89\x11");
    CASE("mov\trax, cr3", "\x0f\x20\xd8");
    CASE("data16 rep\t\tinsw\tword ptr es:[rdi], dx", "\x66\xf3\x6d");

    const char *bad[] = {
        "mov rax, rip", "addr32 mov rax, qword ptr [rcx]", "addr32 ret",
        "addr32 addr32 addr32 addr32 mov r8, r9", "ds mov r8, r9",
        "{disp8} mov rax, rcx", "{disp8} mov rax, qword ptr [rip]",
        "{disp8} mov rax, qword ptr [rax + 128]", "{disp8} .nops 4",
        "{evex} .nops 4", "{evex} ret", "vpxor xmm17, xmm1, xmm3",
        "vpxord zmm0, zmm1, zmm2", "{evex} vpxord zmm32, zmm1, zmm2",
        "{evex} vpxord zmm0 {k0}, zmm1, zmm2", "{evex} vpxord zmm0 {k8}, zmm1, zmm2",
        "{evex} vpxord zmm0 {z}, zmm1, zmm2", "{evex} vpxord zmm0 {k1} {k2}, zmm1, zmm2",
        "{evex} vpxord zmm0, zmm1 {k1}, zmm2", "{evex} vpxord zmm0 {k",
        "{evex} vpxord zmm0 {k1} {z", "{evex} vpxord zmm0, zmm1, ymm2",
        "{evex} vmovdqu8 zmmword ptr [r11] {k1} {z}, zmm31",
        "{evex} {load} vmovq qword ptr [rax], xmm17",
        "{evex} {store} vmovq xmm17, qword ptr [rax]",
        "{evex} vpsrlq zmm28, zmm31, 256", "{evex} vpbroadcastq zmm1, rip",
        "{disp8} {evex} vmovdqa32 zmm17, zmmword ptr [r13 + 8192]",
        "{disp8} {evex} vmovdqa32 zmm17, zmmword ptr [r13 + 63]",
        "shld eax, esi, dl", "lea r9d, [edx + rsi]", "rep movsb", "vzeroupper xmm0",
        "blendvps xmm3, xmm5, xmm1", "vpxor xmm0, ymm1, xmm2", "shrx eax, ecx, rdx",
        "vpsrlq ymm1, dword ptr [rdi], 1", "vpslld ymm0, ymm1, 256",
        "vblendvps ymm0, ymm1, ymm2, xmm3", "vblendvps ymm0, ymm1, ymm2, ymm3, ymm4",
        "vpbroadcastw ymm2, dword ptr [rip + 64]", "vextracti128 ymm1, ymm2, 0",
        "rex64 ret", "rex64 inc rax", "rex64 jmp 0", "rex64 .nops 3",
        "data16 ret", "data16 data16 call 0", "data16 lea rdi, [rbx]",
        "data16 data16 rex64 jmp 0", "data16 data16 rex64 .nops 8",
        "sub rdx, dword ptr fs:[40]", "sub edx, dword ptr fs:[40]",
        "xor qword ptr fs:[40], rax", "add qword ptr gs:[40], 7",
        "sub rdx, qword ptr ds:[40]", "sub rdx, qword ptr fs:gs:[40]",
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
        {0x48,0x90}, {0x65,0x48,0x8b,0xc0}, {0x66,0x0f,0xc2,0xe8,0x7f},
        {0x66,0x0f,0x72,0xe8,0x08}, {0x0f,0x18,0xd9},
        {0x66,0x0f,0xd7,0x10}, {0x66,0x0f,0x17,0xca},
    };
    const unsigned char unsupported[][5] = {
        {0x64,0x48,0x2b,0xd2},       /* register operand without memory */
        {0x65,0x48,0x29,0x10},       /* memory destination */
        {0x64,0x48,0x31,0x10},       /* memory destination */
        {0x64,0x2b,0x10},            /* 32-bit load */
        {0x64,0x65,0x48,0x2b,0x10}, /* duplicate segment */
    };
    char line[224];
    for (size_t i = 0; i < sizeof unsupported / sizeof unsupported[0]; ++i)
        CHECK(!lean_asm_render_x64(unsupported[i], sizeof unsupported[i], line, sizeof line));
    for (size_t i = 0; i < sizeof unknown / sizeof unknown[0]; ++i)
        CHECK(!lean_asm_render_x64(unknown[i], sizeof unknown[i], line, sizeof line));
    const unsigned char reserved[][7] = {
        {0x62,0xf1,0x7d,0xc8,0xef,0xc0}, /* zeroing without a mask */
        {0x62,0xf1,0x7d,0x68,0xef,0xc0}, /* LL=3 */
        {0x62,0xf1,0x7d,0x58,0xef,0xc0}, /* unsupported broadcast/rounding */
        {0x62,0xf1,0x79,0x48,0xef,0xc0}, /* P1 fixed bit */
        {0x62,0xf9,0x7d,0x48,0xef,0xc0}, /* P0 reserved bit */
        {0x62,0xf1,0x75,0x48,0x6f,0xc0}, /* unused vvvv */
        {0x62,0xf1,0x7d,0x40,0x6f,0xc0}, /* unused V' */
        {0x62,0xe3,0xfd,0x48,0x1e,0xc0,0x01}, /* would name k16 */
        {0x62,0xb2,0xfd,0x48,0x7c,0xc0}, /* would name GPR 16 */
        {0x62,0xe1,0xfd,0x48,0x73,0xd0,0x01}, /* extended /digit */
    };
    for (size_t i = 0; i < sizeof reserved / sizeof reserved[0]; ++i)
        CHECK(!lean_asm_render_x64(reserved[i], sizeof reserved[i], line, sizeof line));
    puts("OK: exact x86-64 spelling and rejection cases");
    return 0;
}
