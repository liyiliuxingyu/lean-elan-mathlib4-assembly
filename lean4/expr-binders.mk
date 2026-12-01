# Included by the root Makefile after its generic assembly rules.
.PHONY: test-expr-binders test-expr-binders-oracle

test: test-expr-binders
test-upstream: test-expr-binders-oracle

$(runtime)/expr-binders-test: $(runtime)/expr-binders-test.o $(runtime)/expr-binders.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-expr-binders: $(runtime)/expr-binders-test
	"$<"
	@status=0; "$<" oom || status=$$?; 	test "$$status" -eq 73

test-expr-binders-oracle: $(runtime)/expr-binders-oracle.o $(runtime)/expr-binders.o
	@set -eu; \
	commit=$$("$(LEAN)" --githash); \
	test "$$commit" = 6caaee842e9495688c1567e78c0e68dbb96942aa || \
	  { echo 'test-expr-binders-oracle requires the Lean v4.19.0 Linux x86-64 release' >&2; exit 1; }; \
	prefix=$$("$(LEAN)" --print-prefix); \
	libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	$(CC) $(LDFLAGS) -o "$(runtime)/expr-binders-stock" \
	  "$(runtime)/expr-binders-oracle.o" -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	$(CC) $(LDFLAGS) -o "$(runtime)/expr-binders-asm" \
	  "$(runtime)/expr-binders-oracle.o" "$(runtime)/expr-binders.o" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	"$(runtime)/expr-binders-stock" > "$(runtime)/expr-binders-stock.txt"; \
	"$(runtime)/expr-binders-asm" > "$(runtime)/expr-binders-asm.txt"; \
	cmp "$(runtime)/expr-binders-stock.txt" "$(runtime)/expr-binders-asm.txt"; \
	test "$$(wc -l < "$(runtime)/expr-binders-stock.txt")" -eq 970; \
	echo 'Lean v4.19.0 binder and metadata traversals: 970 comparisons passed'
