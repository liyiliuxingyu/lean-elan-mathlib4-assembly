# Included by the root Makefile after its generic assembly rules.
.PHONY: test-expr-recognize test-expr-recognize-oracle

test: test-expr-recognize
test-upstream: test-expr-recognize-oracle

$(runtime)/expr-recognize-test: $(runtime)/expr-recognize-test.o $(runtime)/expr-recognize.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-expr-recognize: $(runtime)/expr-recognize-test
	"$<"

test-expr-recognize-oracle: $(runtime)/expr-recognize-oracle.o $(runtime)/expr-recognize.o
	@set -eu; \
	commit=$$("$(LEAN)" --githash); \
	test "$$commit" = 6caaee842e9495688c1567e78c0e68dbb96942aa || \
	  { echo 'test-expr-recognize-oracle requires the Lean v4.19.0 Linux x86-64 release' >&2; exit 1; }; \
	prefix=$$("$(LEAN)" --print-prefix); \
	libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	$(CC) $(LDFLAGS) -o "$(runtime)/expr-recognize-stock" \
	  "$(runtime)/expr-recognize-oracle.o" -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	$(CC) $(LDFLAGS) -o "$(runtime)/expr-recognize-asm" \
	  "$(runtime)/expr-recognize-oracle.o" "$(runtime)/expr-recognize.o" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	"$(runtime)/expr-recognize-stock" > "$(runtime)/expr-recognize-stock.txt"; \
	"$(runtime)/expr-recognize-asm" > "$(runtime)/expr-recognize-asm.txt"; \
	cmp "$(runtime)/expr-recognize-stock.txt" "$(runtime)/expr-recognize-asm.txt"; \
	test "$$(wc -l < "$(runtime)/expr-recognize-stock.txt")" -eq 107520; \
	echo 'Lean v4.19.0 name-sensitive recognizers: 107,520 comparisons passed'
