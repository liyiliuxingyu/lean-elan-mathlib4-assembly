# Verify closure of the whole standalone library, including normally unused
# members. Undefined runtime symbols or dynamic loading fail the build.
.PHONY: test-core-static test-expr-construct-oracle test-core-oracle test-core-cases
test: test-core-static test-core-levels test-core-keys
test-upstream: test-expr-construct-oracle test-core-oracle

$(runtime)/core-check-test.o: lean4/core-cache-test.inc lean4/core-open-test.inc
$(runtime)/core-check.o $(runtime)/core-key-test.o $(runtime)/records-core.o $(runtime)/depth-core.o: lean4/core-cache.inc lean4/core-open.inc lean4/core-whnf.inc lean4/core-record.inc lean4/core-unit.inc lean4/core-product.inc lean4/core-indexed.inc lean4/core-branch.inc lean4/core-peano.inc lean4/core-variant.inc lean4/core-witness.inc lean4/core-level.inc lean4/record-layout.inc

$(runtime)/core-key-test.o: lean4/core-check.s

$(runtime)/core-key-test: $(runtime)/core-key-test.o $(standalone)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" "$<" "$(standalone)"

.PHONY: test-core-keys
test-core-keys: $(runtime)/core-key-test
	"$<"
	@echo 'PASS - application keys, WHNF, collisions, full banks and lifetime'
	@echo 'PASS - syntax, binders, collisions, constants and depth limits'

$(runtime)/core-level-test: $(runtime)/core-level-test.o $(standalone)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" "$<" "$(standalone)"

.PHONY: test-core-levels
test-core-levels: $(runtime)/core-level-test
	python3 -B tests/core-check/levels.py "$<"

$(runtime)/core-check-test: $(runtime)/core-check-test.o $(standalone)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" "$<" --whole-archive "$(standalone)" --no-whole-archive

test-core-static: $(runtime)/core-check-test
	@set -eu; \
	test -z "$$(nm -u "$<")"; \
	if readelf -lW "$<" | grep -Eq 'INTERP|DYNAMIC'; then exit 1; fi; \
	"$<"; \
	status=0; "$<" invalid-index 2>"$<.err" || status=$$?; \
	test "$$status" = 1; grep -q 'looseBVarRange exceeds 20 bits' "$<.err"; \
	echo 'Standalone static Lean fragment: 1024 proof, rejection, beta and lifetime cycles passed'

test-core-cases: $(standalone)
	sh tests/core-check/check.sh "$<" "$(runtime)/core-cases"

test-core-oracle: $(standalone)
	sh tests/core-check/oracle.sh "$<" "$(LEAN)" "$(runtime)/core-oracle"

test-expr-construct-oracle: lean4/expr-construct-oracle.c $(runtime)/expr-construct.o $(runtime)/mix-hash.o $(runtime)/hash.o $(standalone)
	@set -eu; $(shift_lean_environment); \
	base="$(runtime)/expr-construct"; \
	for mode in stock asm independent; do \
	  case $$mode in \
	    stock) set -- -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared ;; \
	    asm) set -- $(filter %.o,$^) -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared ;; \
	    independent) set -- -DSTANDALONE "$(standalone)" ;; \
	  esac; \
	  $(CC) $(CPPFLAGS) $(CFLAGS) -I"$$prefix/include" -o "$$base-$$mode" "$<" $(LDFLAGS) "$$@"; \
	  "$$base-$$mode" > "$$base-$$mode.txt"; \
	done; \
	cmp "$$base-stock.txt" "$$base-asm.txt"; \
	cmp "$$base-stock.txt" "$$base-independent.txt"; \
	test "$$(wc -l < "$$base-stock.txt")" = 14649; \
	echo 'Lean v4.19.0 Expr constructors: 14,649 records matched both assemblies'

.PHONY: test-core-source-matrix
test-upstream: test-core-source-matrix
test-core-source-matrix: $(runtime)/lean
	@set -eu; $(shift_lean_environment); \
	python3 tests/core-check/source-matrix.py "$<" "$(LEAN)"
