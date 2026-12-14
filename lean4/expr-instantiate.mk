# Reuse the walker across shifts, substitution and beta reduction.
$(runtime)/expr-shift.o: lean4/expr-instantiate.inc
instantiate_objects := $(runtime)/expr-shift.o $(runtime)/expr-beta.o $(runtime)/expr-app.o $(runtime)/expr-head-beta.o $(runtime)/name-basic.o

# Give the assembler routines private names so a single process can invoke
# the original shared library and the replacement on the same input graph.
$(runtime)/expr-instantiate-renamed.o: $(instantiate_objects) $(runtime)/expr-replace.o $(runtime)/expr-construct.o $(runtime)/mix-hash.o $(runtime)/hash.o $(runtime)/array-core.o
	$(LD) -r $(LDFLAGS) -o "$@.tmp" $^
	nm -g --defined-only "$@.tmp" | awk '{print $$3, "asm_" $$3}' > "$@.map"
	$(OBJCOPY) --redefine-syms="$@.map" "$@.tmp" "$@"
	rm -f "$@.tmp" "$@.map"

.PHONY: test-expr-instantiate-oracle test-expr-abstract-oracle
test-upstream: test-expr-instantiate-oracle test-expr-abstract-oracle
test-expr-abstract-oracle: $(runtime)/expr-instantiate-renamed.o lean4/expr-abstract-oracle.c
	@set -eu; $(shift_lean_environment); \
	bin="$(runtime)/expr-abstract-oracle"; \
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -I"$$prefix/include" -o "$$bin" \
	    lean4/expr-abstract-oracle.c "$<" -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	"$$bin"

test-expr-instantiate-oracle: $(runtime)/expr-instantiate-renamed.o lean4/expr-instantiate-oracle.c
	@set -eu; $(shift_lean_environment); \
	bin="$(runtime)/expr-instantiate-oracle"; \
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -I"$$prefix/include" -o "$$bin" \
	    lean4/expr-instantiate-oracle.c "$<" -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	"$$bin"; \
	for case_id in 0 1 2 3 4 5; do \
	  for impl in stock asm; do \
	    status=0; "$$bin" "$$impl" "$$case_id" > "$$bin.$$impl" 2>&1 || status=$$?; \
	    test "$$status" -eq 1; \
	    grep -q '^INTERNAL PANIC: invalid range for Expr.instantiate' "$$bin.$$impl"; \
	  done; \
	  cmp "$$bin.stock" "$$bin.asm"; \
	done; \
	echo 'Lean v4.19.0 invalid substitution ranges: 6 diagnostic and exit-code comparisons passed'

.PHONY: test-expr-instantiate
test: test-expr-instantiate
$(runtime)/expr-instantiate-test: $(runtime)/expr-instantiate-test.o $(instantiate_objects)
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^
test-expr-instantiate: $(runtime)/expr-instantiate-test
	"$<"
