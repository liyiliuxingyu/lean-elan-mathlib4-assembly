.PHONY: test-nat-arith test-nat-arith-oracle
test: test-nat-arith
test-upstream: test-nat-arith-oracle

$(runtime)/nat-arith-vectors.inc: lean4/nat-arith-test.py | $(runtime)
	python3 "$<" > "$@"

$(runtime)/nat-arith-test.o: lean4/nat-arith-test.s $(runtime)/nat-arith-vectors.inc
	$(AS) --64 $(ASFLAGS) -I"$(runtime)" -o "$@" "$<"

$(runtime)/nat-arith-reference.o: lean4/nat-arith-test.s $(runtime)/nat-arith-vectors.inc
	$(AS) --64 $(ASFLAGS) -I"$(runtime)" --defsym REFERENCE=1 -o "$@" "$<"

$(runtime)/nat-arith-test: $(runtime)/nat-arith-test.o $(runtime)/nat-arith.o $(runtime)/standalone-memory.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

test-nat-arith: $(runtime)/nat-arith-test
	"$<"
	@set -eu; \
	for op in shiftl pow; do \
	  for mode in '' heap; do \
	    status=0; "$<" "$$op" $$mode 2>"$<.err" || status=$$?; \
	    test "$$status" -eq 1; \
	    grep -Fq "Nat.$$op exponent is too big" "$<.err"; \
	  done; \
	done
	@echo "Standalone Lean Nat arithmetic passed $$(tail -1 "$(runtime)/nat-arith-vectors.inc" | cut -c3-), final release and four exponent rejections"

# Distinct executables keep the two allocators and their MPZ destructors apart.
test-nat-arith-oracle: test-nat-arith $(runtime)/nat-arith-reference.o lean4/nat-arith-reference.c
	@set -eu; \
	test "$$("$(LEAN)" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa || \
	  { echo 'test-nat-arith-oracle requires Lean v4.19.0 Linux x86-64/GMP' >&2; exit 1; }; \
	prefix=$$("$(LEAN)" --print-prefix); \
	libdir="$$prefix/lib/lean"; \
	export LD_LIBRARY_PATH="$$libdir$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -I"$$prefix/include" \
	  lean4/nat-arith-reference.c "$(runtime)/nat-arith-reference.o" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared -o "$(runtime)/nat-arith-stock"; \
	"$(runtime)/nat-arith-stock"; \
	echo 'Lean v4.19.0 Nat arithmetic passed the same vectors and final release'
