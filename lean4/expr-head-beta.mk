# Included by the root Makefile after its generic assembly rules.
.PHONY: test-expr-head-beta test-expr-head-beta-oracle

test: test-expr-head-beta
test-upstream: test-expr-head-beta-oracle

$(runtime)/expr-head-beta-test: $(runtime)/expr-head-beta-test.o $(runtime)/expr-head-beta.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-expr-head-beta: $(runtime)/expr-head-beta-test
	"$<"

test-expr-head-beta-oracle: $(runtime)/expr-head-beta-oracle.o $(runtime)/expr-head-beta.o
	@set -eu; \
	commit=$$("$(LEAN)" --githash); \
	test "$$commit" = 6caaee842e9495688c1567e78c0e68dbb96942aa || \
	  { echo 'test-expr-head-beta-oracle requires the Lean v4.19.0 Linux x86-64 release' >&2; exit 1; }; \
	prefix=$$("$(LEAN)" --print-prefix); \
	libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	$(CC) $(LDFLAGS) -o "$(runtime)/expr-head-beta-stock" \
	  "$(runtime)/expr-head-beta-oracle.o" -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	$(CC) $(LDFLAGS) -o "$(runtime)/expr-head-beta-asm" \
	  "$(runtime)/expr-head-beta-oracle.o" "$(runtime)/expr-head-beta.o" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	"$(runtime)/expr-head-beta-stock" > "$(runtime)/expr-head-beta-stock.txt"; \
	"$(runtime)/expr-head-beta-asm" > "$(runtime)/expr-head-beta-asm.txt"; \
	cmp "$(runtime)/expr-head-beta-stock.txt" "$(runtime)/expr-head-beta-asm.txt"; \
	test "$$(wc -l < "$(runtime)/expr-head-beta-stock.txt")" -eq 62200; \
	echo 'Lean v4.19.0 head beta-redex predicates: 62,200 comparisons passed'
