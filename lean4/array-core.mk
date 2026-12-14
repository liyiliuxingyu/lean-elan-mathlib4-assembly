.PHONY: test-array-core test-array-core-oracle

test: test-array-core
test-upstream: test-array-core-oracle

$(runtime)/array-core-test: $(runtime)/array-core-test.o $(runtime)/array-core.o $(runtime)/standalone-memory.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-array-core: $(runtime)/array-core-test
	@set -eu; \
	"$<"; \
	for args in 'overflow' 'heap nat'; do \
	  status=0; "$<" $$args 2>"$<.err" || status=$$?; \
	  test "$$status" = 1; grep -q 'out of memory' "$<.err"; \
	done; \
	echo 'Standalone Array: growth, ownership, List conversion and size guards passed'

$(runtime)/array-core-oracle.o: lean4/array-core-oracle.c | $(runtime)
	@set -eu; prefix=$$("$(LEAN)" --print-prefix); \
	$(CC) $(CPPFLAGS) $(CFLAGS) -I"$$prefix/include" -c -o "$@" "$<"

$(runtime)/array-core-renamed.o: $(runtime)/array-core.o
	nm -g --defined-only "$<" | awk '{print $$3, "asm_" $$3}' > "$@.map"
	$(OBJCOPY) --redefine-syms="$@.map" "$<" "$@"
	rm -f "$@.map"

test-array-core-oracle: $(runtime)/array-core-oracle.o $(runtime)/array-core-renamed.o
	@set -eu; \
	test "$$("$(LEAN)" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa || \
	  { echo 'test-array-core-oracle requires Lean v4.19.0 Linux x86-64' >&2; exit 1; }; \
	prefix=$$("$(LEAN)" --print-prefix); libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	exe="$(runtime)/array-core-oracle"; \
	$(CC) $(LDFLAGS) -o "$$exe" $^ -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	"$$exe" stock > "$$exe.stock"; "$$exe" asm > "$$exe.asm"; \
	cmp "$$exe.stock" "$$exe.asm"; \
	test "$$(wc -l < "$$exe.stock")" -eq 4950; \
	echo 'Lean v4.19.0 Array and List: 4,950 ownership and content records matched'
