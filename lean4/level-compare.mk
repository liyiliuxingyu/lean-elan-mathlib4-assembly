level_compare_objects := $(runtime)/level-compare.o $(runtime)/kernel-data.o $(runtime)/name-basic.o
# Included by the root Makefile after its generic assembly rule.
.PHONY: test-level-compare test-level-compare-oracle
test: test-level-compare
test-upstream: test-level-compare-oracle

$(runtime)/level-compare-test: $(runtime)/level-compare-test.o $(level_compare_objects)
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-level-compare: $(runtime)/level-compare-test
	"$<"

$(runtime)/level-compare-oracle.o: lean4/level-compare-oracle.c | $(runtime)
	@set -eu; prefix=$$("$(LEAN)" --print-prefix); \
	$(CC) $(CPPFLAGS) $(CFLAGS) -I"$$prefix/include" -c -o "$@" "$<"

test-level-compare-oracle: $(runtime)/level-compare-oracle.o $(level_compare_objects)
	@set -eu; \
	commit=$$("$(LEAN)" --githash); \
	test "$$commit" = 6caaee842e9495688c1567e78c0e68dbb96942aa || \
	  { echo 'test-level-compare-oracle requires the Lean v4.19.0 Linux x86-64 release' >&2; exit 1; }; \
	prefix=$$("$(LEAN)" --print-prefix); \
	libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	$(CC) $(LDFLAGS) -o "$(runtime)/level-compare-stock" \
	  "$(runtime)/level-compare-oracle.o" -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	$(CC) $(LDFLAGS) -o "$(runtime)/level-compare-asm" \
	  "$(runtime)/level-compare-oracle.o" $(level_compare_objects) \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	"$(runtime)/level-compare-stock" > "$(runtime)/level-compare-stock.txt"; \
	"$(runtime)/level-compare-asm" > "$(runtime)/level-compare-asm.txt"; \
	cmp "$(runtime)/level-compare-stock.txt" "$(runtime)/level-compare-asm.txt"; \
	test "$$(wc -l < "$(runtime)/level-compare-stock.txt")" -eq 4755; \
	echo 'Lean v4.19.0 universe equality and constructor queries: 4,755 comparisons passed'
