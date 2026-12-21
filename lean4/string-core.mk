# The portable runtime probe includes the UTF-8 and String diagnostics.
$(runtime)/closure-test.o: lean4/string-selftest.inc

.PHONY: test-strings test-strings-oracle
test: test-strings
test-strings: $(runtime)/lean-runtime-check
	@set -eu; \
	(ulimit -s 256; "$<" strings); \
	for arg in position bytes; do \
	  want='invalid String.Pos at String.get!'; \
	  if test "$$arg" = bytes; then want='out of memory'; fi; \
	  rc=0; msg=$$("$<" "$$arg" 2>&1) || rc=$$?; \
	  test "$$rc" = 1 && test "$$msg" = "INTERNAL PANIC: $$want" || exit 1; \
	done; \
	echo 'String: UTF-8, embedded NUL, shared edits, list and ByteArray conversions passed'

test-upstream: test-strings-oracle
test-strings-oracle: lean4/string-oracle.c $(standalone)
	@set -eu; $(shift_lean_environment); \
	base="$(runtime)/strings"; \
	$(CC) $(CPPFLAGS) $(CFLAGS) -std=gnu11 -O2 -fno-strict-aliasing \
	  -I"$$prefix/include" "$<" $(LDFLAGS) -o "$$base-stock" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	$(CC) $(CPPFLAGS) $(CFLAGS) -std=gnu11 -O2 -fno-strict-aliasing \
	  -DASM_STRINGS "$<" "$(standalone)" $(LDFLAGS) -o "$$base-native"; \
	"$$base-stock" > "$$base-stock.txt"; \
	"$$base-native" > "$$base-native.txt"; \
	cmp "$$base-stock.txt" "$$base-native.txt"; \
	test "$$(wc -l < "$$base-native.txt")" = 70402; \
	echo 'Lean v4.19.0: 70402 String records matched'
