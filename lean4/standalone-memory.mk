# Standalone object lifetime. Only the differential driver needs a C compiler.
.PHONY: test-standalone-memory test-standalone-memory-oracle
test: test-standalone-memory
test-upstream: test-standalone-memory-oracle

$(runtime)/standalone-memory-test: $(runtime)/standalone-memory-test.o $(runtime)/standalone-memory.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-standalone-memory: $(runtime)/standalone-memory-test
	@set -eu; \
	test -z "$$(nm -u "$<")"; \
	(ulimit -s 256; "$<"); \
	check_failure() { \
	  status=0; msg=$$("$<" "$$1" 2>&1) || status=$$?; \
	  test "$$status" = 1 && test "$$msg" = "INTERNAL PANIC: $$2" || \
	    { printf 'unexpected exit %s: %s\n' "$$status" "$$msg" >&2; exit 1; }; \
	}; \
	check_failure oom 'out of memory'; \
	check_failure scalar 'out of memory'; \
	check_failure bytes 'out of memory'; \
	check_failure fixed 'invalid object layout'; \
	check_failure ctor 'invalid constructor layout'; \
	check_failure tag 'unsupported object tag in standalone release'; \
	echo 'Standalone memory: allocator, RC graphs, 200000-deep release and panic tests passed'

test-standalone-memory-oracle: lean4/standalone-memory-oracle.c $(runtime)/standalone-memory.o
	@set -eu; \
	test "$$("$(LEAN)" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa || \
	  { echo 'test-standalone-memory-oracle requires Lean v4.19.0 Linux x86-64' >&2; exit 1; }; \
	prefix=$$("$(LEAN)" --print-prefix); libdir="$$prefix/lib/lean"; \
	base="$(runtime)/standalone-memory"; \
	$(CC) $(CPPFLAGS) $(CFLAGS) -O2 -pthread -I"$$prefix/include" "$<" \
	  $(LDFLAGS) -o "$$base-stock" -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	$(CC) $(CPPFLAGS) $(CFLAGS) -O2 -pthread -DASM_MEMORY -I"$$prefix/include" "$<" \
	  $(LDFLAGS) -o "$$base-asm" "$$base.o"; \
	LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}" "$$base-stock" > "$$base-stock.txt"; \
	"$$base-asm" > "$$base-asm.txt"; \
	cmp "$$base-stock.txt" "$$base-asm.txt"; \
	test "$$(wc -l < "$$base-asm.txt")" = 1030; \
	echo 'Lean v4.19.0 object lifetime: 1024 graphs, 6 concurrent workers passed'
