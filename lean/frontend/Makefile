BUILD_DIR ?= ../../build/lean4/frontend
out := $(abspath $(BUILD_DIR))
LEAN ?= lean
objects := $(addprefix $(out)/,main.o lexer.o parser.o types.o implicit.o prelude.o checker.o)
.DEFAULT_GOAL := all
.DELETE_ON_ERROR:
.PHONY: all test test-upstream test-vocabulary
all: $(out)/lean-check

$(out):
	mkdir -p "$@"

$(out)/%.o: %.s defs.inc | $(out)
	$(AS) --64 $(ASFLAGS) -I . -o "$@" "$<"

$(out)/lexer.o: init-words.inc

$(out)/lean-check: $(objects)
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test: all
	../../tests/frontend/check.sh "$(out)/lean-check"

test-upstream: all test-vocabulary
	../../tests/frontend/check.sh "$(out)/lean-check" "$(LEAN)"
	../../tests/frontend/connective-matrix.sh "$(out)/lean-check" "$(LEAN)"
	python3 ../../tests/frontend/goal-matrix.py "$(out)/lean-check" "$(LEAN)"

test-vocabulary: | $(out)
	LEAN="$(LEAN)" ./vocabulary.sh >"$(out)/init-words-reference.inc"
	cmp init-words.inc "$(out)/init-words-reference.inc"
