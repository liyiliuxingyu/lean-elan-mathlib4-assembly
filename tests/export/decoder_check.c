/* SPDX-License-Identifier: Apache-2.0
 * Differential test only. The portable programs do not link LLVM or libc.
 * Build with GNU as and GCC/Clang on x86-64. One section stream per run. */
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void LLVMInitializeX86TargetInfo(void);
void LLVMInitializeX86Target(void);
void LLVMInitializeX86TargetMC(void);
void LLVMInitializeX86AsmPrinter(void);
void LLVMInitializeX86Disassembler(void);
void *LLVMCreateDisasm(const char *, void *, int, void *, void *);
int LLVMSetDisasmOptions(void *, uint64_t);
size_t LLVMDisasmInstruction(void *, uint8_t *, uint64_t, uint64_t, char *, size_t);
void LLVMDisasmDispose(void *);
extern __attribute__((sysv_abi)) int lean_asm_decode_x64(
    const unsigned char *, size_t, char *, size_t);

#define CHECK(expr) do { if (!(expr)) { \
    fprintf(stderr, "line %d: %s\n", __LINE__, #expr); exit(1); } } while (0)
#define SLOTS (1u << 21)

typedef struct { uint8_t length, bytes[15]; } Key;
static Key seen[SLOTS];
static unsigned unique, padding;
static uint64_t cuts;

static int first(const uint8_t *p, unsigned length) {
    Key key = {0};
    uint32_t h = length;
    for (unsigned j = 0; j < length; ++j) {
        key.bytes[j] = p[j];
        h = (h ^ p[j]) * 16777619u;
    }
    key.length = (uint8_t)length;
    h = (h ^ (h >> 16)) & (SLOTS - 1);
    while (seen[h].length) {
        if (memcmp(&key, &seen[h], sizeof key) == 0) return 0;
        h = (h + 1) & (SLOTS - 1);
    }
    CHECK(++unique < SLOTS * 3 / 4);
    seen[h] = key;
    return 1;
}

#ifdef TEST_ENCODER
typedef struct {
    uint32_t offset, width, length, kind;
    const char *symbol;
    int64_t addend;
} Fixup;

extern __attribute__((sysv_abi)) int lean_asm_encode_x64(
    const char *, size_t, unsigned char *, Fixup *);

#ifdef TEST_RENDER
extern __attribute__((sysv_abi)) int lean_asm_render_x64(
    const unsigned char *, size_t, char *, size_t);
#endif

static void encode(const uint8_t *p, unsigned len, const char *line) {
    char alt[256];
    unsigned char data[32];
    Fixup ref;
#ifdef TEST_RENDER
    memset(alt, 0x6f, sizeof alt);
    if (lean_asm_render_x64(p, len, alt, 224) != (int)len) {
        fprintf(stderr, "cannot render <%s>: ", line);
        for (unsigned j = 0; j < len; ++j) fprintf(stderr, "%02x", p[j]);
        fputc('\n', stderr);
        exit(1);
    }
    CHECK(memchr(alt, 0, 224) != NULL && *alt == '\t');
    CHECK(memcmp(alt + 224, "oooooooooooooooooooooooooooooooo", 32) == 0);
    line = alt;
#else
    /* Like the actual source writers, preserve the NOP size and force
     * a near branch when its target could also use a short encoding. */
    if (strstr(line, "nop")) {
        snprintf(alt, sizeof alt, "\t.nops %u", len);
        line = alt;
    } else if (*p == 0xe9 || (*p == 0x0f && len > 1 && (p[1] & 0xf0) == 0x80)) {
        CHECK(*line == '\t' && strlen(line) < 192);
        snprintf(alt, sizeof alt, "\t{disp32} %.191s", line + 1);
        line = alt;
    }
#endif
    memset(data, 0x6f, sizeof data);
    int n = lean_asm_encode_x64(line, strlen(line), data, &ref);
    CHECK(n == (int)len && ref.length == 0);
    CHECK(memcmp(p, data, len) == 0);
    CHECK(memcmp(data + 16, "oooooooooooooooo", 16) == 0);
}
#endif

static void test(const uint8_t *p, size_t available, unsigned len, const char *expected) {
    char buf[224];
    memset(buf, 0x6f, sizeof buf);
    int n = lean_asm_decode_x64(p, available, buf, 192);
    CHECK(memchr(buf, 0, 192) != NULL);
    CHECK(n == (int)len);
    int pad = strcmp(buf, expected) != 0;
    if (pad && !(strcmp(buf, "\tnop") == 0 && strstr(expected, "nop"))) {
        fprintf(stderr, "expected <%s>, got <%s>\n", expected, buf);
        exit(1);
    }
#ifdef TEST_ENCODER
    encode(p, len, expected);
#endif
    if (first(p, len)) {
        padding += pad;
        for (unsigned j = 0; j < len; ++j) {
            CHECK(lean_asm_decode_x64(p, j, buf, 192) == 0);
            ++cuts;
        }
        CHECK(lean_asm_decode_x64(p, len, buf, 191) == 0);
        CHECK(lean_asm_decode_x64(p, len, buf, 192) == (int)len);
        CHECK(strcmp(buf, pad ? "\tnop" : expected) == 0);
    }
    CHECK(memcmp(buf + 192, "oooooooooooooooooooooooooooooooo", 32) == 0);
}

int main(int argc, char **argv) {
    CHECK(argc == 3);
    FILE *in = fopen(argv[1], "rb");
    CHECK(in != NULL);
    LLVMInitializeX86TargetInfo();
    LLVMInitializeX86Target();
    LLVMInitializeX86TargetMC();
    LLVMInitializeX86AsmPrinter();
    LLVMInitializeX86Disassembler();
    void *decoder = LLVMCreateDisasm(argv[2], NULL, 0, NULL, NULL);
    CHECK(decoder && LLVMSetDisasmOptions(decoder, 6));
    uint8_t *block = NULL;
    uint32_t sections = 0, size, cap = 0;
    uint64_t total = 0;
    size_t got;
    while ((got = fread(&size, 1, sizeof size, in))) {
        CHECK(got == 4 && size && size <= 128u * 1024 * 1024);
        if (cap < size) {
            block = realloc(block, size);
            CHECK(block);
            cap = size;
        }
        CHECK(fread(block, 1, size, in) == size);
        for (uint32_t pos = 0; pos < size;) {
            char text[2048] = {0};
            size_t n = LLVMDisasmInstruction(decoder, block+pos, size-pos, pos, text, sizeof text);
            CHECK(n && n <= 15 && n <= size-pos);
            test(block+pos, size-pos, (unsigned)n, text);
            pos += (uint32_t)n;
            ++total;
        }
        ++sections;
    }
    CHECK(sections && !ferror(in) && feof(in));
    fclose(in);
    free(block);
    LLVMDisasmDispose(decoder);
#ifdef TEST_ENCODER
    printf("%" PRIu64 " exact re-encodings\n", total);
#endif
    printf("%u sections, %" PRIu64 " instructions, %u unique, %u canonical NOPs, "
           "%" PRIu64 " truncations rejected\n", sections, total, unique, padding, cuts);
    return 0;
}
