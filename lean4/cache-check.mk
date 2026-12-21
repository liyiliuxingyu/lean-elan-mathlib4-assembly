.PHONY: cache-check test-cache-check-oracle test-cache-check-imports
all: cache-check
cache-check: $(runtime)/lean-cache-check

$(runtime)/cache-check.o: lean4/cache-check.s lean4/cache-path.inc lean4/record-layout.inc lean4/cache-values.inc lean4/cache-record.inc mathlib4/olean_layout.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I mathlib4 -I lean4 -o "$@" "$<"

# Avoid simultaneous recursive builds of the archive decoder.
$(mathlib_out)/lean-cache-reader.o: mathlib4
	$(MAKE) -C mathlib4 BUILD_DIR="$(mathlib_out)" lean-cache-reader

$(runtime)/lean-cache-check: $(runtime)/cache-check.o $(mathlib_out)/lean-cache-reader.o $(standalone)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^

test-cache-check-oracle: $(runtime)/lean-cache-check
	sh tests/core-check/cache.sh "$<" "$(LEAN)" "$(LEANTAR)" "$(runtime)/cache-oracle"

test-cache-check-imports: $(runtime)/lean-cache-check
	sh tests/core-check/imports.sh "$<" "$(LEAN)" "$(LEANTAR)" "$(runtime)/cache-imports"

.PHONY: test-cache-check-real test-cache-check-init test-cache-check-invalid test-cache-native
test: test-cache-check-invalid
test-upstream: test-cache-check-init test-cache-check-imports test-cache-native
test-cache-native: $(runtime)/lean-cache-check
	@set -eu; $(shift_lean_environment); \
	python3 tests/core-check/native.py "$<" --lean "$$prefix/bin/lean" --scratch "$(runtime)"

test-cache-check-invalid: $(runtime)/lean-cache-check
	@set -eu; \
	test -z "$$(nm -u "$<")"; \
	rc=0; "$<" /dev/null bad 2>/dev/null || rc=$$?; test "$$rc" = 2; \
	rc=0; "$<" 2>/dev/null || rc=$$?; test "$$rc" = 2

test-cache-check-init: $(runtime)/lean-cache-check
	@set -eu; $(shift_lean_environment); \
	"$<" "$$libdir/Init/Core.olean" imp_intro; \
	"$<" "$$libdir/Init/PropLemmas.olean" forall_imp; \
	rc=0; "$<" "$$libdir/Init/Core.olean" imp_self 2>/dev/null || rc=$$?; test "$$rc" = 1; \
	echo 'Lean v4.19.0 Init: imp_intro and forall_imp verified, unsupported imp_self rejected'

$(runtime)/cache-names.o: mathlib4/ltar_corpus_names.s | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"

test-cache-check-real: $(runtime)/lean-cache-check $(runtime)/cache-names.o
	@set -eu; $(shift_lean_environment); \
	test -n "$(LTAR_CORPUS)" || { echo 'set LTAR_CORPUS to the pinned archive directory' >&2; exit 1; }; \
	$(CC) $(LDFLAGS) -o "$(runtime)/cache-names" "$(runtime)/cache-names.o" \
	  -L"$$libdir" -Wl,-rpath,"$$libdir" -lleanshared; \
	sh tests/core-check/mathlib.sh "$<" "$(runtime)/cache-names" "$(LEANTAR)" "$(LTAR_CORPUS)"

.PHONY: test-cache-dependencies
test-cache-dependencies:
	@set -eu; $(shift_lean_environment); \
	python3 tests/core-check/dependencies.py toolchain "$$libdir"
