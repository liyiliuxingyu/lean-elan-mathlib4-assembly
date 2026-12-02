# Included after the root assembly rules; official runtime is optional.
.PHONY: test-name-basic test-name-basic-oracle test-name-recognize-oracle

test: test-name-basic
test-upstream: test-name-basic-oracle test-name-recognize-oracle

$(runtime)/name-basic-test: $(runtime)/name-basic-test.o $(runtime)/name-basic.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-name-basic: $(runtime)/name-basic-test
	"$<"

# Collision controls check the pinned ABI and the separate structural entry.
test-name-basic-oracle: $(runtime)/name-basic-oracle.o $(runtime)/name-basic.o
	@set -eu; \
	commit=$$("$(LEAN)" --githash); \
	test "$$commit" = 6caaee842e9495688c1567e78c0e68dbb96942aa || \
	  { echo 'test-name-basic-oracle requires Lean v4.19.0 Linux x86-64/GMP' >&2; exit 1; }; \
	prefix=$$("$(LEAN)" --print-prefix); \
	libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	$(CC) $(LDFLAGS) -o "$(runtime)/name-basic-stock" \
	  "$(runtime)/name-basic-oracle.o" -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	$(CC) $(LDFLAGS) -o "$(runtime)/name-basic-asm" \
	  "$(runtime)/name-basic-oracle.o" "$(runtime)/name-basic.o" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	"$(runtime)/name-basic-stock" > "$(runtime)/name-basic-stock.txt"; \
	"$(runtime)/name-basic-asm" > "$(runtime)/name-basic-asm.txt"; \
	cmp "$(runtime)/name-basic-stock.txt" "$(runtime)/name-basic-asm.txt"; \
	test "$$(wc -l < "$(runtime)/name-basic-stock.txt")" -eq 20480; \
	"$(runtime)/name-basic-stock" collision > "$(runtime)/name-basic-collision-stock.txt"; \
	"$(runtime)/name-basic-asm" collision > "$(runtime)/name-basic-collision-asm.txt"; \
	printf '0 1\n1 1\n2 1\n3 1\n4 1\n5 0\n' | cmp - "$(runtime)/name-basic-collision-stock.txt"; \
	cmp "$(runtime)/name-basic-collision-stock.txt" "$(runtime)/name-basic-collision-asm.txt"; \
	"$(runtime)/name-basic-asm" collision structural > "$(runtime)/name-basic-collision-structural.txt"; \
	printf '0 0\n1 0\n2 0\n3 0\n4 1\n5 0\n' | cmp - "$(runtime)/name-basic-collision-structural.txt"; \
	echo 'Lean v4.19.0 Names: 20,480 ABI/RC records matched; 6 ABI and 6 structural collision controls passed'

# Exercise the existing real caller with the assembly Name equality linked in.
test-name-recognize-oracle: test-expr-recognize-oracle $(runtime)/name-basic.o
	@set -eu; \
	prefix=$$("$(LEAN)" --print-prefix); \
	libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	$(CC) $(LDFLAGS) -o "$(runtime)/name-recognize-asm" \
	  "$(runtime)/expr-recognize-oracle.o" "$(runtime)/expr-recognize.o" "$(runtime)/name-basic.o" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	"$(runtime)/name-recognize-asm" > "$(runtime)/name-recognize-asm.txt"; \
	cmp "$(runtime)/expr-recognize-stock.txt" "$(runtime)/name-recognize-asm.txt"; \
	echo 'Lean v4.19.0 recognizers with assembly Names: 107,520 comparisons passed'
