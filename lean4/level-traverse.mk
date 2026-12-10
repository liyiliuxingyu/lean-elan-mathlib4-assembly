# Included by the root Makefile after its generic assembly rules.
.PHONY: test-level-traverse test-level-traverse-oracle

test: test-level-traverse
test-upstream: test-level-traverse-oracle

$(runtime)/level-traverse-test: $(runtime)/level-traverse-test.o $(runtime)/level-traverse.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-level-traverse: $(runtime)/level-traverse-test
	"$<"
	@status=0; "$<" oom || status=$$?; test "$$status" -eq 73

test-level-traverse-oracle: $(runtime)/level-traverse-oracle.o $(runtime)/level-traverse.o $(runtime)/liblean-asm-runtime.a
	@set -eu; \
	commit=$$("$(LEAN)" --githash); \
	test "$$commit" = 6caaee842e9495688c1567e78c0e68dbb96942aa || \
	  { echo 'test-level-traverse-oracle requires the Lean v4.19.0 Linux x86-64 release' >&2; exit 1; }; \
	prefix=$$("$(LEAN)" --print-prefix); \
	libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	$(CC) $(LDFLAGS) -o "$(runtime)/level-traverse-stock" \
	  "$(runtime)/level-traverse-oracle.o" -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	$(CC) $(LDFLAGS) -o "$(runtime)/level-traverse-asm" \
	  "$(runtime)/level-traverse-oracle.o" "$(runtime)/level-traverse.o" "$(runtime)/liblean-asm-runtime.a" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	"$(runtime)/level-traverse-stock" > "$(runtime)/level-traverse-stock.txt"; \
	"$(runtime)/level-traverse-asm" > "$(runtime)/level-traverse-asm.txt"; \
	cmp "$(runtime)/level-traverse-stock.txt" "$(runtime)/level-traverse-asm.txt"; \
	test "$$(wc -l < "$(runtime)/level-traverse-stock.txt")" -eq 4608; \
	echo 'Lean v4.19.0 universe level traversals: 4,608 comparisons passed'
