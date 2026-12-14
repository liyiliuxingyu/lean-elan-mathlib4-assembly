# SPDX-License-Identifier: Apache-2.0
# Included from the repository root. No upstream Lean runtime is linked.
core_front := $(runtime)/core-frontend
core_sources := $(addprefix $(core_front)/,main.o lexer.o core.o)

.PHONY: core-frontend test-core-frontend test-core-frontend-oracle
all: core-frontend
test: test-core-frontend
test-upstream: test-core-frontend-oracle
core-frontend: $(runtime)/lean-core-check

$(core_front):
	mkdir -p "$@"

$(core_front)/%.o: lean/frontend/%.s lean/frontend/defs.inc lean/frontend/core.inc | $(core_front)
	$(AS) --64 $(ASFLAGS) -I lean/frontend --defsym CORE_CHECK=1 -o "$@" "$<"

$(core_front)/lexer.o: lean/frontend/init-words.inc

$(runtime)/lean-core-check: $(core_sources) $(standalone)
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-core-frontend: $(runtime)/lean-core-check
	sh tests/frontend/core.sh "$<"

test-core-frontend-oracle: $(runtime)/lean-core-check
	sh tests/frontend/core.sh "$<" "$(LEAN)"
