# The release oracle supplies the allocator, reference counting and heartbeats.
level_construct_objects := $(runtime)/level-construct.o $(runtime)/mix-hash.o $(runtime)/name-basic.o
.PHONY: test-level-construct test-level-construct-oracle
test: test-level-construct
test-upstream: test-level-construct-oracle

$(runtime)/level-construct-test: $(runtime)/level-construct-test.o $(level_construct_objects) $(runtime)/standalone-memory.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-level-construct: $(runtime)/level-construct-test
	@set -eu; \
	"$<" 2>"$<.err"; \
	printf '%s\n' 'PANIC at Lean.Level.mkData Lean.Level:46:35: universe level depth is too big' | cmp - "$<.err"; \
	echo 'Lean universe constructors: shared children, 65536 successors, depth boundary and release passed'

$(runtime)/level-construct-oracle.o: lean4/level-construct-oracle.c | $(runtime)
	@set -eu; prefix=$$("$(LEAN)" --print-prefix); \
	$(CC) $(CPPFLAGS) $(CFLAGS) -I"$$prefix/include" -c -o "$@" "$<"

test-level-construct-oracle: $(runtime)/level-construct-oracle.o $(level_construct_objects)
	@set -eu; \
	commit=$$("$(LEAN)" --githash); \
	test "$$commit" = 6caaee842e9495688c1567e78c0e68dbb96942aa || \
	  { echo 'test-level-construct-oracle requires the Lean v4.19.0 Linux x86-64 release' >&2; exit 1; }; \
	prefix=$$("$(LEAN)" --print-prefix); \
	libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir"; \
	unset LEAN_ABORT_ON_PANIC; export LEAN_BACKTRACE=0; \
	for mode in stock asm; do \
	  set --; if [ "$$mode" = asm ]; then set -- $(level_construct_objects); fi; \
	  exe="$(runtime)/level-construct-$$mode"; \
	  $(CC) $(LDFLAGS) -o "$$exe" "$<" "$$@" -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	  "$$exe" > "$$exe.txt" 2>"$$exe.err"; \
	done; \
	base="$(runtime)/level-construct"; \
	cmp "$$base-stock.txt" "$$base-asm.txt"; \
	cmp "$$base-stock.err" "$$base-asm.err"; \
	test "$$(wc -l < "$$base-stock.txt")" -eq 2998; \
	test "$$(wc -l < "$$base-stock.err")" -eq 5; \
	echo 'Lean v4.19.0 universe constructors and Level.Data: 2,998 rows and 5 overflow diagnostics matched'
