# Included by the root Makefile after its generic assembly rules.
.PHONY: test-expr-shape test-expr-shape-oracle

test: test-expr-shape
test-upstream: test-expr-shape-oracle

$(runtime)/expr-shape-test: $(runtime)/expr-shape-test.o $(runtime)/expr-shape.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-expr-shape: $(runtime)/expr-shape-test
	"$<"

test-expr-shape-oracle: $(runtime)/expr-shape-oracle.o $(runtime)/expr-shape.o
	@set -eu; \
	commit=$$("$(LEAN)" --githash); \
	test "$$commit" = 6caaee842e9495688c1567e78c0e68dbb96942aa || \
	  { echo 'test-expr-shape-oracle requires the Lean v4.19.0 Linux x86-64 release' >&2; exit 1; }; \
	prefix=$$("$(LEAN)" --print-prefix); \
	libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	$(CC) $(LDFLAGS) -o "$(runtime)/expr-shape-stock" \
	  "$(runtime)/expr-shape-oracle.o" -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	$(CC) $(LDFLAGS) -o "$(runtime)/expr-shape-asm" \
	  "$(runtime)/expr-shape-oracle.o" "$(runtime)/expr-shape.o" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	"$(runtime)/expr-shape-stock" > "$(runtime)/expr-shape-stock.txt"; \
	"$(runtime)/expr-shape-asm" > "$(runtime)/expr-shape-asm.txt"; \
	cmp "$(runtime)/expr-shape-stock.txt" "$(runtime)/expr-shape-asm.txt"; \
	test "$$(wc -l < "$(runtime)/expr-shape-stock.txt")" -eq 55296; \
	echo 'Lean v4.19.0 expression shape predicates: 55,296 comparisons passed'
