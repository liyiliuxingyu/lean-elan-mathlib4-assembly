# Boxed application and thunk forcing. The freestanding test is also a
# portable diagnostic in the Linux and Windows distributions.
.PHONY: test-closure
all: $(runtime)/lean-runtime-check
test: test-closure

$(runtime)/lean-runtime-check: $(runtime)/closure-test.o $(standalone)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^

test-closure: $(runtime)/lean-runtime-check
	@set -eu; \
	test -z "$$(nm -u "$<")"; \
	(ulimit -s 256; "$<"); \
	for input in zero m-short object null thunk; do \
	  want='invalid closure application'; \
	  if test "$$input" = thunk; then want='invalid thunk'; fi; \
	  rc=0; msg=$$("$<" "$$input" 2>&1) || rc=$$?; \
	  test "$$rc" = 1 && test "$$msg" = "INTERNAL PANIC: $$want" || exit 1; \
	done; \
	echo 'Closure application: 16 entries, 820 splits, 65535 arguments, shared captures and thunk tests passed'

.PHONY: test-closure-oracle
test-upstream: test-closure-oracle
test-closure-oracle: lean4/closure-oracle.c $(standalone)
	@set -eu; $(shift_lean_environment); \
	base="$(runtime)/closure"; \
	$(CC) $(CPPFLAGS) $(CFLAGS) -std=gnu11 -O2 -fno-strict-aliasing -pthread \
	  -I"$$prefix/include" "$<" $(LDFLAGS) -o "$$base-stock" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	$(CC) $(CPPFLAGS) $(CFLAGS) -std=gnu11 -O2 -fno-strict-aliasing -pthread \
	  -DASM_CLOSURE "$<" "$(standalone)" $(LDFLAGS) -o "$$base-native"; \
	"$$base-stock" > "$$base-stock.txt"; \
	"$$base-native" > "$$base-native.txt"; \
	cmp "$$base-stock.txt" "$$base-native.txt"; \
	test "$$(wc -l < "$$base-native.txt")" = 3600; \
	echo 'Lean v4.19.0: 3600 closure and thunk records matched, 6 concurrent readers'
