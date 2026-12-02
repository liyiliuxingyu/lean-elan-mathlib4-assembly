# Included by the root Makefile after its generic assembly rule.
.PHONY: test-expr-data test-expr-data-oracle
test: test-expr-data
test-upstream: test-expr-data-oracle

$(runtime)/expr-data-test: $(runtime)/expr-data-test.o $(runtime)/expr-data.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-expr-data: $(runtime)/expr-data-test
	"$<"

$(runtime)/expr-data-oracle.o: lean4/expr-data-oracle.c | $(runtime)
	@set -eu; prefix=$$("$(LEAN)" --print-prefix); \
	$(CC) $(CPPFLAGS) $(CFLAGS) -I"$$prefix/include" -c -o "$@" "$<"

test-expr-data-oracle: $(runtime)/expr-data-oracle.o $(runtime)/expr-data.o
	@set -eu; \
	commit=$$("$(LEAN)" --githash); \
	test "$$commit" = 6caaee842e9495688c1567e78c0e68dbb96942aa || \
	  { echo 'test-expr-data-oracle requires the Lean v4.19.0 Linux x86-64 release' >&2; exit 1; }; \
	prefix=$$("$(LEAN)" --print-prefix); \
	libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	$(CC) $(LDFLAGS) -o "$(runtime)/expr-data-stock" \
	  "$(runtime)/expr-data-oracle.o" -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	$(CC) $(LDFLAGS) -o "$(runtime)/expr-data-asm" \
	  "$(runtime)/expr-data-oracle.o" "$(runtime)/expr-data.o" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	"$(runtime)/expr-data-stock" > "$(runtime)/expr-data-stock.txt"; \
	"$(runtime)/expr-data-asm" > "$(runtime)/expr-data-asm.txt"; \
	cmp "$(runtime)/expr-data-stock.txt" "$(runtime)/expr-data-asm.txt"; \
	test "$$(wc -l < "$(runtime)/expr-data-stock.txt")" -eq 47656; \
	echo 'Lean v4.19.0 Expr.Data ABI: 47,656 comparisons passed'
