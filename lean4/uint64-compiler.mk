.PHONY: test-uint64-compiler test-uint64-compiler-oracle
all: $(runtime)/lean-u64-compile
test: test-uint64-compiler
test-upstream: test-uint64-compiler-oracle test-uint64-bit-matrix test-uint64-control-matrix

$(runtime)/u64-main.o: lean/frontend/main.s lean/frontend/defs.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend --defsym U64_COMPILER=1 -o "$@" "$<"

$(runtime)/u64-lexer.o: lean/frontend/lexer.s lean/frontend/defs.inc lean/frontend/init-words.inc lean4/uint64-compiler.mk | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend --defsym U64_COMPILER=1 -o "$@" "$<"

$(runtime)/uint64-compiler.o: lean4/uint64-compiler.s lean4/uint64-x64.inc lean4/uint64-decode.inc lean4/uint64-assemble.inc lean4/uint64-program.inc linux/uint64-image.inc linux/uint64-format.inc lean/frontend/defs.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend -I lean4 -I linux -o "$@" "$<"

$(runtime)/lean-u64-compile: $(runtime)/u64-main.o $(runtime)/u64-lexer.o $(runtime)/uint64-compiler.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-uint64-compiler: $(runtime)/lean-u64-compile $(runtime)/lean
	NATIVE_LEAN="$(runtime)/lean" sh tests/uint64/check.sh "$<"
	python3 -B tests/uint64/program.py "$(runtime)/lean"
	python3 -B tests/uint64/numerals.py "$(runtime)/lean" "$<"
	python3 -B tests/uint64/conditions.py "$(runtime)/lean" "$<"

test-uint64-compiler-oracle: $(runtime)/lean-u64-compile
	sh tests/uint64/check.sh "$<" "$(LEAN)"

.PHONY: test-uint64-bit-matrix
test-uint64-bit-matrix: $(runtime)/lean-u64-compile
	python3 tests/uint64/bit-matrix.py "$<" "$(LEAN)"

.PHONY: test-uint64-control-matrix
test-uint64-control-matrix: $(runtime)/lean-u64-compile
	python3 tests/uint64/bit-matrix.py "$<" "$(LEAN)" --control

# Optional standalone reader. No C frontend or C library is linked in.
.PHONY: c-u64 test-c-u64
c-u64: $(runtime)/lean-c-u64

$(runtime)/c-u64-main.o: lean/frontend/main.s lean/frontend/defs.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend --defsym U64_COMPILER=1 --defsym U64_FROM_C=1 -o "$@" "$<"

$(runtime)/c-u64-compiler.o: lean4/uint64-compiler.s lean4/uint64-x64.inc lean4/uint64-decode.inc lean4/uint64-assemble.inc lean4/uint64-program.inc linux/uint64-image.inc linux/uint64-format.inc lean/frontend/defs.inc lean4/uint64-c.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend -I lean4 -I linux --defsym U64_FROM_C=1 -o "$@" "$<"

$(runtime)/lean-c-u64: $(runtime)/c-u64-main.o $(runtime)/c-u64-compiler.o
	$(LD) -m elf_x86_64 $(LDFLAGS) --build-id=none -s -o "$@" $^

test-c-u64: $(runtime)/lean-c-u64 $(runtime)/lean
	test -n "$(C_SAMPLE)" || { echo "Use C_SAMPLE=<exported reference folder>" >&2; exit 2; }
	python3 -B tests/uint64/from-c/c_output.py "$<" "$(runtime)/lean" --scratch "$(output)" --sample "$(C_SAMPLE)"

.PHONY: c-scalar
c-scalar: $(runtime)/lean-c-scalar

$(runtime)/c-scalar-main.o: lean/frontend/main.s lean/frontend/defs.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend --defsym U64_COMPILER=1 --defsym U64_FROM_C=1 --defsym C_SCALAR=1 -o "$@" "$<"

$(runtime)/c-scalar-compiler.o: lean4/uint64-compiler.s lean4/uint64-x64.inc lean4/uint64-decode.inc lean4/uint64-assemble.inc lean4/uint64-program.inc linux/uint64-image.inc linux/uint64-format.inc lean/frontend/defs.inc lean4/uint64-c.inc lean4/c-scalar.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend -I lean4 -I linux --defsym U64_FROM_C=1 --defsym C_SCALAR=1 -o "$@" "$<"

$(runtime)/lean-c-scalar: $(runtime)/c-scalar-main.o $(runtime)/c-scalar-compiler.o
	$(LD) -m elf_x86_64 $(LDFLAGS) --build-id=none -s -o "$@" $^


.PHONY: scalar-images
scalar-images: $(runtime)/lean-object-scalar $(runtime)/lean-assemble-scalar

$(runtime)/lean-object-scalar.o: linux/lean-object.s $(runtime)/lean-object.o | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym SCALAR_ELF=1 -o "$@" "$<"

$(runtime)/lean-assemble-scalar.o: linux/lean-assemble.s $(runtime)/lean-assemble.o | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym SCALAR_ELF=1 -o "$@" "$<"

$(runtime)/lean-object-scalar $(runtime)/lean-assemble-scalar: $(runtime)/%-scalar: $(runtime)/%-scalar.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^

.PHONY: scalar-link
scalar-link: $(runtime)/lean-link-scalar

$(runtime)/lean-link-scalar.o: linux/lean-link-scalar.s linux/uint64-format.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"

$(runtime)/lean-link-scalar: $(runtime)/lean-link-scalar.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^

.PHONY: test-scalar
test-scalar: c-scalar scalar-link scalar-images $(runtime)/lean
	test -n "$(SCALAR_C)" && test -n "$(SCALAR_ELF)" && test -n "$(SCALAR_OUT)" || { echo 'Set SCALAR_C, SCALAR_ELF and SCALAR_OUT' >&2; exit 2; }
	sh tests/uint64/scalar/linux.sh "$(runtime)" "$(SCALAR_C)" "$(SCALAR_ELF)" "$(SCALAR_OUT)"

.PHONY: c-flow
c-flow: $(runtime)/lean-c-flow

$(runtime)/c-flow-main.o: lean/frontend/main.s lean/frontend/defs.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend --defsym U64_COMPILER=1 --defsym U64_FROM_C=1 --defsym C_SCALAR=1 --defsym C_FLOW=1 -o "$@" "$<"

$(runtime)/c-flow-compiler.o: lean4/uint64-compiler.s lean4/uint64-x64.inc lean4/uint64-decode.inc lean4/uint64-assemble.inc lean4/uint64-program.inc linux/uint64-image.inc linux/uint64-format.inc lean/frontend/defs.inc lean4/uint64-c.inc lean4/c-scalar.inc lean4/c-flow.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend -I lean4 -I linux --defsym U64_FROM_C=1 --defsym C_SCALAR=1 --defsym C_FLOW=1 -o "$@" "$<"

$(runtime)/lean-c-flow: $(runtime)/c-flow-main.o $(runtime)/c-flow-compiler.o
	$(LD) -m elf_x86_64 $(LDFLAGS) --build-id=none -s -o "$@" $^

.PHONY: c-tags
c-tags: $(runtime)/lean-c-tags

$(runtime)/c-tags-main.o: lean/frontend/main.s lean/frontend/defs.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend --defsym U64_COMPILER=1 --defsym U64_FROM_C=1 --defsym C_SCALAR=1 --defsym C_FLOW=1 --defsym C_TAGS=1 -o "$@" "$<"

$(runtime)/c-tags-compiler.o: lean4/uint64-compiler.s lean4/uint64-x64.inc lean4/uint64-decode.inc lean4/uint64-assemble.inc lean4/uint64-program.inc linux/uint64-image.inc linux/uint64-format.inc lean/frontend/defs.inc lean4/uint64-c.inc lean4/c-scalar.inc lean4/c-flow.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend -I lean4 -I linux --defsym U64_FROM_C=1 --defsym C_SCALAR=1 --defsym C_FLOW=1 --defsym C_TAGS=1 -o "$@" "$<"

$(runtime)/lean-c-tags: $(runtime)/c-tags-main.o $(runtime)/c-tags-compiler.o
	$(LD) -m elf_x86_64 $(LDFLAGS) --build-id=none -s -o "$@" $^

.PHONY: c-ctz
c-ctz: $(runtime)/lean-c-ctz

$(runtime)/c-ctz-main.o: lean/frontend/main.s lean/frontend/defs.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend --defsym U64_COMPILER=1 --defsym U64_FROM_C=1 --defsym C_SCALAR=1 --defsym C_CTZ=1 -o "$@" "$<"

$(runtime)/c-ctz-compiler.o: lean4/uint64-compiler.s lean4/uint64-x64.inc lean4/uint64-decode.inc lean4/uint64-assemble.inc lean4/uint64-program.inc linux/uint64-image.inc linux/uint64-format.inc lean/frontend/defs.inc lean4/uint64-c.inc lean4/c-scalar.inc lean4/c-ctz.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend -I lean4 -I linux --defsym U64_FROM_C=1 --defsym C_SCALAR=1 --defsym C_CTZ=1 -o "$@" "$<"

$(runtime)/lean-c-ctz: $(runtime)/c-ctz-main.o $(runtime)/c-ctz-compiler.o
	$(LD) -m elf_x86_64 $(LDFLAGS) --build-id=none -s -o "$@" $^

.PHONY: c-chars
c-chars: $(runtime)/lean-c-chars

$(runtime)/c-chars-main.o: lean/frontend/main.s lean/frontend/defs.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend --defsym U64_COMPILER=1 --defsym U64_FROM_C=1 --defsym C_SCALAR=1 --defsym C_CHARS=1 -o "$@" "$<"

$(runtime)/c-chars-compiler.o: lean4/uint64-compiler.s lean4/uint64-x64.inc lean4/uint64-decode.inc lean4/uint64-assemble.inc lean4/uint64-program.inc linux/uint64-image.inc linux/uint64-format.inc lean/frontend/defs.inc lean4/uint64-c.inc lean4/c-scalar.inc lean4/c-chars.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend -I lean4 -I linux --defsym U64_FROM_C=1 --defsym C_SCALAR=1 --defsym C_CHARS=1 -o "$@" "$<"

$(runtime)/lean-c-chars: $(runtime)/c-chars-main.o $(runtime)/c-chars-compiler.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 $(LDFLAGS) --build-id=none -s -o "$@" $^

.PHONY: c-closed
c-closed: $(runtime)/lean-c-closed

$(runtime)/c-closed-main.o: lean/frontend/main.s lean/frontend/defs.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend --defsym U64_COMPILER=1 --defsym U64_FROM_C=1 --defsym C_SCALAR=1 --defsym C_CLOSED=1 -o "$@" "$<"

$(runtime)/c-closed-compiler.o: lean4/uint64-compiler.s lean4/uint64-x64.inc lean4/uint64-decode.inc lean4/uint64-assemble.inc lean4/uint64-program.inc linux/uint64-image.inc linux/uint64-format.inc lean/frontend/defs.inc lean4/uint64-c.inc lean4/c-scalar.inc lean4/c-closed.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend -I lean4 -I linux --defsym U64_FROM_C=1 --defsym C_SCALAR=1 --defsym C_CLOSED=1 -o "$@" "$<"

$(runtime)/lean-c-closed: $(runtime)/c-closed-main.o $(runtime)/c-closed-compiler.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 $(LDFLAGS) --build-id=none -s -o "$@" $^

.PHONY: c-pair
c-pair: $(runtime)/lean-c-pair

$(runtime)/c-pair-main.o: lean/frontend/main.s lean/frontend/defs.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend --defsym U64_COMPILER=1 --defsym U64_FROM_C=1 --defsym C_SCALAR=1 --defsym C_FLOW=1 --defsym C_PAIR=1 -o "$@" "$<"

$(runtime)/c-pair-compiler.o: lean4/uint64-compiler.s lean4/uint64-x64.inc lean4/uint64-decode.inc lean4/uint64-assemble.inc lean4/uint64-program.inc linux/uint64-image.inc linux/uint64-format.inc lean/frontend/defs.inc lean4/uint64-c.inc lean4/c-scalar.inc lean4/c-flow.inc lean4/c-pair.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend -I lean4 -I linux --defsym U64_FROM_C=1 --defsym C_SCALAR=1 --defsym C_FLOW=1 --defsym C_PAIR=1 -o "$@" "$<"

$(runtime)/lean-c-pair: $(runtime)/c-pair-main.o $(runtime)/c-pair-compiler.o
	$(LD) -m elf_x86_64 $(LDFLAGS) --build-id=none -s -o "$@" $^

.PHONY: test-add8
test-add8: c-flow scalar-link scalar-images $(runtime)/lean
	test -n "$(ADDER_C)" && test -n "$(ADDER_ELF)" && test -n "$(ADDER_OUT)" || { echo 'Set ADDER_C, ADDER_ELF and ADDER_OUT' >&2; exit 2; }
	sh tests/uint64/scalar/adder/linux.sh "$(runtime)" "$(ADDER_C)" "$(ADDER_ELF)" "$(ADDER_OUT)"

.PHONY: test-c-pair
test-c-pair: c-pair $(runtime)/lean
	test -n "$(PAIR_OUT)" || { echo 'Set PAIR_OUT to a new directory' >&2; exit 2; }
	python3 -B tests/uint64/scalar/check_pair_bounds.py "$(runtime)/lean-c-pair" "$(runtime)/lean" --out "$(PAIR_OUT)"

.PHONY: test-signs
test-signs: c-pair scalar-link scalar-images $(runtime)/lean
	test -n "$(PAIRS_DIR)" && test -n "$(SIGNS_OUT)" || { echo 'Set PAIRS_DIR and SIGNS_OUT' >&2; exit 2; }
	sh tests/uint64/scalar/signs/linux.sh "$(runtime)" "$(PAIRS_DIR)" "$(PAIRS_DIR)/Modules/Linux/SignVariations/Direct.o" "$(PAIRS_DIR)/Modules/Linux/Defs/Direct.o" "$(SIGNS_OUT)"

.PHONY: test-c-tags
test-c-tags: c-tags $(runtime)/lean
	@test -n "$(TAGS_OUT)" || { echo 'Set TAGS_OUT to a new test directory' >&2; exit 2; }
	python3 -B tests/uint64/scalar/check_tags.py "$(runtime)/lean-c-tags" "$(runtime)/lean" --out "$(TAGS_OUT)"

.PHONY: test-c-ctz
test-c-ctz: c-ctz $(runtime)/lean
	@test -n "$(CTZ_OUT)" || { echo 'Set CTZ_OUT to a new test directory' >&2; exit 2; }
	python3 -B tests/uint64/scalar/check_ctz.py "$(runtime)/lean-c-ctz" "$(runtime)/lean" --out "$(CTZ_OUT)"

.PHONY: test-c-chars
test-c-chars: c-chars $(runtime)/lean
	@test -n "$(CHARS_OUT)" -a -n "$(CHARS_DIR)" || { echo 'Set CHARS_OUT and CHARS_DIR' >&2; exit 2; }
	python3 -B tests/uint64/scalar/check_chars.py "$(runtime)/lean-c-chars" "$(runtime)/lean" --ir "$(CHARS_DIR)" --out "$(CHARS_OUT)"

.PHONY: test-c-closed
test-c-closed: c-closed $(runtime)/lean
	@test -n "$(CLOSED_OUT)" -a -n "$(CLOSED_DIR)" || { echo 'Set CLOSED_OUT and CLOSED_DIR' >&2; exit 2; }
	python3 -B tests/uint64/scalar/check_closed.py "$(runtime)/lean-c-closed" "$(runtime)/lean" --ir "$(CLOSED_DIR)" --out "$(CLOSED_OUT)"
