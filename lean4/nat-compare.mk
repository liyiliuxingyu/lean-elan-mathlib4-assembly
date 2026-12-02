# Included after root generic assembly rules and the existing caller fragments.
.PHONY: test-nat-compare test-nat-compare-oracle test-nat-callers-oracle

test: test-nat-compare
test-upstream: test-nat-compare-oracle test-nat-callers-oracle

$(runtime)/nat-compare-test: $(runtime)/nat-compare-test.o $(runtime)/nat-compare.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-nat-compare: $(runtime)/nat-compare-test
	"$<"

# The seven lean.h inline functions have test-only assembly adapters in the
# stock executable; their heap paths use the actual official runtime symbols.
test-nat-compare-oracle: $(runtime)/nat-compare-oracle.o $(runtime)/nat-compare-reference.o $(runtime)/nat-compare.o
	@set -eu; \
	commit=$$("$(LEAN)" --githash); \
	test "$$commit" = 6caaee842e9495688c1567e78c0e68dbb96942aa || \
	  { echo 'test-nat-compare-oracle requires Lean v4.19.0 Linux x86-64/GMP' >&2; exit 1; }; \
	prefix=$$("$(LEAN)" --print-prefix); \
	libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	$(CC) $(LDFLAGS) -o "$(runtime)/nat-compare-stock" \
	  "$(runtime)/nat-compare-oracle.o" "$(runtime)/nat-compare-reference.o" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	$(CC) $(LDFLAGS) -o "$(runtime)/nat-compare-asm" \
	  "$(runtime)/nat-compare-oracle.o" "$(runtime)/nat-compare.o" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	"$(runtime)/nat-compare-stock" > "$(runtime)/nat-compare-stock.txt"; \
	"$(runtime)/nat-compare-asm" > "$(runtime)/nat-compare-asm.txt"; \
	cmp "$(runtime)/nat-compare-stock.txt" "$(runtime)/nat-compare-asm.txt"; \
	test "$$(wc -l < "$(runtime)/nat-compare-stock.txt")" -eq 214144; \
	echo 'Lean v4.19.0 Nat comparisons: 214,144 ABI/RC records matched'

# Actual existing assembly callers now resolve lean_nat_big_eq to this group.
test-nat-callers-oracle: test-expr-recognize-oracle test-expr-binders-oracle $(runtime)/nat-compare.o
	@set -eu; \
	prefix=$$("$(LEAN)" --print-prefix); \
	libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	for group in expr-recognize expr-binders; do \
	  $(CC) $(LDFLAGS) -o "$(runtime)/nat-$$group-asm" \
	    "$(runtime)/$$group-oracle.o" "$(runtime)/$$group.o" "$(runtime)/nat-compare.o" \
	    -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	  "$(runtime)/nat-$$group-asm" > "$(runtime)/nat-$$group-asm.txt"; \
	  cmp "$(runtime)/$$group-stock.txt" "$(runtime)/nat-$$group-asm.txt"; \
	done; \
	echo 'Lean v4.19.0 Expr callers with assembly Nat comparison: 108,490 records matched'
