.PHONY: cache-check test-cache-check-oracle test-cache-check-imports
all: cache-check
cache-check: $(runtime)/lean-cache-check $(runtime)/lean-v5-check

# Keep the v5 view and checked pointer translations out of the v2 programs.
v5_reader := $(addprefix $(runtime)/v5-,olean_read.o olean_term_data.o olean_index.o olean_search_path.o catalog_input.o catalog_memory.o)
$(runtime)/v5-catalog_input.o $(runtime)/v5-catalog_memory.o: mathlib4/catalog_layout.inc
$(runtime)/v5-%.o: mathlib4/%.s mathlib4/olean_layout.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym CACHE_V5=1 -I mathlib4 -o "$@" "$<"

$(runtime)/cache-share.o: share_flags := --defsym SHARE_EXPR=1
$(runtime)/cache-share-small.o: share_flags := --defsym SHARE_EXPR=1 --defsym XC_MAX=1 --defsym XC_BUCKETS=1
$(runtime)/cache-share-collide.o: share_flags := --defsym SHARE_EXPR=1 --defsym XC_BUCKETS=1
$(runtime)/cache-v5.o $(runtime)/cache-share.o $(runtime)/cache-share-small.o $(runtime)/cache-share-collide.o: lean4/cache-check.s lean4/cache-sharing.inc lean4/cache-v5.inc lean4/cache-library-io.inc lean4/cache-rigid.inc lean4/cache-propext.inc lean4/cache-local.inc lean4/cache-batch.inc lean4/cache-explain.inc lean4/cache-metadata.inc lean4/cache-literal.inc lean4/cache-tagged.inc lean4/cache-heterogeneous.inc lean4/cache-bound.inc lean4/cache-image.inc lean4/cache-dag.inc lean4/cache-names.inc lean4/cache-path.inc lean4/record-layout.inc lean4/cache-resolve.inc lean4/cache-values.inc lean4/cache-record.inc lean4/cache-indexed.inc lean4/cache-branch.inc lean4/cache-alternatives.inc lean4/cache-peano.inc lean4/cache-order.inc lean4/cache-variant.inc lean4/cache-witness.inc lean4/cache-decision.inc lean4/cache-nullary.inc lean4/cache-singleton.inc lean4/cache-product.inc lean4/cache-operation.inc lean4/cache-dual.inc mathlib4/olean_layout.inc mathlib4/v5_regions.inc mathlib4/v5_records.inc mathlib4/v5_versions.inc mathlib4/v5_stream.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym CACHE_V5=1 $(share_flags) -I mathlib4 -I lean4 -o "$@" "$<"

$(runtime)/lean-v5-check: $(runtime)/cache-v5.o $(v5_reader) $(standalone)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^

.PHONY: share-check share-stress share-fields
share-check: cache-check $(runtime)/lean-v5-share
share-fields: share-check fieldview elf-link
	python3 -B tools/share_fields.py --ar "$(AR)" --ld "$(LD)" "$(runtime)" $(runtime)/cache-share.o $(v5_reader) $(standalone)
share-stress: share-check $(runtime)/lean-v5-share-small $(runtime)/lean-v5-share-collide
$(runtime)/lean-v5-share: $(runtime)/cache-share.o $(v5_reader) $(standalone)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^
$(runtime)/lean-v5-share-%: $(runtime)/cache-share-%.o $(v5_reader) $(standalone)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^

# The record reader and its extended core travel together. Keep the default
# archive untouched so the older entry points retain their original ABI.
records_lib := $(runtime)/liblean-asm-records.a
records_members := $(runtime)/records-core.o $(filter-out $(runtime)/core-check.o,$(standalone_objects))
$(runtime)/records-core.o: lean4/core-check.s lean4/core-structure.inc lean4/structure-layout.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym STRUCTURE_CHECK=1 -o "$@" lean4/core-check.s
$(records_lib): $(records_members) Makefile linux/build.mk lean4/cache-check.mk
	$(AR) rcsD "$@.records" $(filter %.o,$^)
	mv "$@.records" "$@"

records_sources := lean4/cache-check.s lean4/cache-sharing.inc lean4/cache-v5.inc lean4/cache-library-io.inc lean4/cache-rigid.inc lean4/cache-propext.inc lean4/cache-local.inc lean4/cache-batch.inc lean4/cache-explain.inc lean4/cache-metadata.inc lean4/cache-literal.inc lean4/cache-tagged.inc lean4/cache-heterogeneous.inc lean4/cache-bound.inc lean4/cache-image.inc lean4/cache-dag.inc lean4/cache-names.inc lean4/cache-path.inc lean4/record-layout.inc lean4/cache-resolve.inc lean4/cache-values.inc lean4/cache-record.inc lean4/cache-indexed.inc lean4/cache-branch.inc lean4/cache-alternatives.inc lean4/cache-peano.inc lean4/cache-order.inc lean4/cache-variant.inc lean4/cache-witness.inc lean4/cache-decision.inc lean4/cache-nullary.inc lean4/cache-singleton.inc lean4/cache-product.inc lean4/cache-operation.inc lean4/cache-dual.inc mathlib4/olean_layout.inc mathlib4/v5_regions.inc mathlib4/v5_records.inc mathlib4/v5_versions.inc mathlib4/v5_stream.inc lean4/cache-structure.inc lean4/cache-declarations.inc lean4/structure-layout.inc
$(runtime)/cache-records-small.o: records_flags := --defsym XC_MAX=1 --defsym XC_BUCKETS=1 --defsym DC_MAX=0
$(runtime)/cache-records-collide.o: records_flags := --defsym XC_BUCKETS=1 --defsym DC_BUCKETS=1
$(runtime)/cache-records.o $(runtime)/cache-records-small.o $(runtime)/cache-records-collide.o: $(records_sources) | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym CACHE_V5=1 --defsym SHARE_EXPR=1 --defsym STRUCTURE_CHECK=1 $(records_flags) -I mathlib4 -I lean4 -o "$@" "$<"
$(runtime)/lean-v5-records: $(runtime)/cache-records.o $(v5_reader) $(records_lib)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^
$(runtime)/lean-v5-records-%: $(runtime)/cache-records-%.o $(v5_reader) $(records_lib)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^

.PHONY: records-check records-stress records-fields
records-check: share-check $(runtime)/lean-v5-records
records-stress: records-check $(runtime)/lean-v5-records-small $(runtime)/lean-v5-records-collide
records-fields: records-check fieldview elf-link
	python3 -B tools/share_fields.py --records --ar "$(AR)" --ld "$(LD)" "$(runtime)" $(runtime)/cache-records.o $(v5_reader) $(records_lib)

$(runtime)/cache-rules-small.o: rules_flags := --defsym XC_MAX=1 --defsym XC_BUCKETS=1 --defsym DC_MAX=0
$(runtime)/cache-rules-collide.o: rules_flags := --defsym XC_BUCKETS=1 --defsym DC_BUCKETS=1
$(runtime)/cache-rules.o $(runtime)/cache-rules-small.o $(runtime)/cache-rules-collide.o: $(records_sources) lean4/cache-eliminate.inc lean4/cache-shift.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym CACHE_V5=1 --defsym SHARE_EXPR=1 --defsym STRUCTURE_CHECK=1 --defsym STRUCTURE_ELIM=1 $(rules_flags) -I mathlib4 -I lean4 -o "$@" "$<"
$(runtime)/lean-v5-rules: $(runtime)/cache-rules.o $(v5_reader) $(records_lib)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^
$(runtime)/lean-v5-rules-%: $(runtime)/cache-rules-%.o $(v5_reader) $(records_lib)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^

.PHONY: rules-check rules-stress rules-fields
rules-check: records-check $(runtime)/lean-v5-rules
rules-stress: rules-check $(runtime)/lean-v5-rules-small $(runtime)/lean-v5-rules-collide
rules-fields: rules-check fieldview elf-link
	python3 -B tools/share_fields.py --rules --ar "$(AR)" --ld "$(LD)" "$(runtime)" $(runtime)/cache-rules.o $(v5_reader) $(records_lib)

$(runtime)/defaults-sha256.o: mathlib4/sha256.s | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/cache-defaults-small.o: defaults_flags := --defsym XC_MAX=1 --defsym XC_BUCKETS=1 --defsym DC_MAX=0
$(runtime)/cache-defaults-collide.o: defaults_flags := --defsym XC_BUCKETS=1 --defsym DC_BUCKETS=1
$(runtime)/cache-defaults.o $(runtime)/cache-defaults-small.o $(runtime)/cache-defaults-collide.o: $(records_sources) lean4/cache-eliminate.inc lean4/cache-shift.inc lean4/cache-default.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym CACHE_V5=1 --defsym SHARE_EXPR=1 --defsym STRUCTURE_CHECK=1 --defsym STRUCTURE_ELIM=1 --defsym STRUCTURE_DEFAULT=1 $(defaults_flags) -I mathlib4 -I lean4 -o "$@" "$<"
$(runtime)/lean-v5-defaults: $(runtime)/cache-defaults.o $(v5_reader) $(runtime)/defaults-sha256.o $(records_lib)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^
$(runtime)/lean-v5-defaults-%: $(runtime)/cache-defaults-%.o $(v5_reader) $(runtime)/defaults-sha256.o $(records_lib)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^

.PHONY: defaults-check defaults-stress defaults-fields
defaults-check: rules-check $(runtime)/lean-v5-defaults
defaults-stress: defaults-check $(runtime)/lean-v5-defaults-small $(runtime)/lean-v5-defaults-collide
defaults-fields: defaults-check fieldview elf-link
	python3 -B tools/share_fields.py --defaults --ar "$(AR)" --ld "$(LD)" "$(runtime)" $(runtime)/cache-defaults.o $(v5_reader) $(runtime)/defaults-sha256.o $(records_lib)

$(runtime)/cache-check.o: lean4/cache-check.s lean4/cache-explain.inc lean4/cache-path.inc lean4/record-layout.inc lean4/cache-resolve.inc lean4/cache-values.inc lean4/cache-record.inc lean4/cache-indexed.inc lean4/cache-branch.inc lean4/cache-alternatives.inc lean4/cache-peano.inc lean4/cache-order.inc lean4/cache-variant.inc lean4/cache-witness.inc lean4/cache-decision.inc lean4/cache-nullary.inc lean4/cache-singleton.inc lean4/cache-product.inc lean4/cache-operation.inc lean4/cache-dual.inc mathlib4/olean_layout.inc | $(runtime)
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
.PHONY: test-v5-proofs
test: test-v5-proofs
test-v5-proofs: $(runtime)/lean-v5-check mathlib4
	python3 -B tests/v5/proofs.py "$<" "$(mathlib_out)/mathlib-v5"
	python3 -B tests/v5/library_check.py "$<" --scratch "$(runtime)"
	python3 -B tests/v5/explain.py "$<" --scratch "$(runtime)"
	python3 -B tests/v5/literal.py "$<" --scratch "$(runtime)"
	python3 -B tests/v5/packed.py "$<" --scratch "$(runtime)"
test-upstream: test-cache-check-init test-cache-check-imports test-cache-native
test-cache-native: $(runtime)/lean-cache-check
	@set -eu; $(shift_lean_environment); \
	python3 tests/core-check/native.py "$<" --lean "$$prefix/bin/lean" --scratch "$(runtime)"; \
	python3 tests/core-check/relations.py "$<" --lean "$$prefix/bin/lean" --scratch "$(runtime)"; \
	python3 -B tests/core-check/branches.py "$<" --lean "$$prefix/bin/lean" --scratch "$(runtime)"; \
	python3 -B tests/core-check/branches.py "$<" --witness --lean "$$prefix/bin/lean" --scratch "$(runtime)"; \
	python3 -B tests/core-check/branches.py "$<" --decision --lean "$$prefix/bin/lean" --scratch "$(runtime)"

.PHONY: test-cache-relations test-cache-imported
test-cache-relations: $(runtime)/lean-cache-check
	@set -eu; $(shift_lean_environment); \
	python3 tests/core-check/relations.py "$<" --lean "$$prefix/bin/lean" \
	  --scratch "$(runtime)" --leantar "$$(command -v "$(LEANTAR)")"; \
	python3 -B tests/core-check/branches.py "$<" --lean "$$prefix/bin/lean" \
	  --scratch "$(runtime)" --leantar "$$(command -v "$(LEANTAR)")"; \
	python3 -B tests/core-check/branches.py "$<" --witness --lean "$$prefix/bin/lean" \
	  --scratch "$(runtime)" --leantar "$$(command -v "$(LEANTAR)")"; \
	python3 -B tests/core-check/branches.py "$<" --decision --lean "$$prefix/bin/lean" \
	  --scratch "$(runtime)" --leantar "$$(command -v "$(LEANTAR)")"

test-cache-imported: $(runtime)/lean-cache-check mathlib4
	@set -eu; $(shift_lean_environment); \
	test -n "$(LTAR_CORPUS)" || { echo 'set LTAR_CORPUS to the pinned archive directory' >&2; exit 1; }; \
	python3 tests/core-check/imported.py "$<" "$(mathlib_out)/mathlib-ltar" \
	  "$$libdir" "$(LTAR_CORPUS)" --scratch "$(runtime)"

test-cache-check-invalid: $(runtime)/lean-cache-check
	@set -eu; \
	test -z "$$(nm -u "$<")"; \
	rc=0; "$<" /dev/null bad 2>/dev/null || rc=$$?; test "$$rc" = 2; \
	rc=0; "$<" 2>/dev/null || rc=$$?; test "$$rc" = 2

test-cache-check-init: $(runtime)/lean-cache-check
	@set -eu; $(shift_lean_environment); \
	"$<" "$$libdir/Init/Core.olean" imp_intro; \
	"$<" "$$libdir/Init/PropLemmas.olean" forall_imp; \
	"$<" "$$libdir/Init/Prelude.olean" Eq.symm; \
	"$<" "$$libdir/Init/Prelude.olean" Eq.trans; \
	LEAN_PATH="$$libdir" "$<" "$$libdir/Init/Core.olean" id_def --lean-path; \
	LEAN_PATH="$$libdir" "$<" "$$libdir/Init/Core.olean" cast_eq --lean-path; \
	rc=0; "$<" "$$libdir/Init/Core.olean" imp_self 2>/dev/null || rc=$$?; test "$$rc" = 1; \
	echo 'Lean v4.19.0 Init: six proofs verified, imp_self without dependencies rejected'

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

# Depth checking uses its own runtime archive. Reuse the validated defaults reader.
depth_lib := $(runtime)/liblean-asm-depth.a
depth_members := $(runtime)/depth-core.o $(filter-out $(runtime)/core-check.o,$(standalone_objects))
$(runtime)/depth-core.o: lean4/core-check.s lean4/core-depth.inc lean4/core-structure.inc lean4/structure-layout.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym STRUCTURE_CHECK=1 --defsym EXTEND_DEPTH=1 -o "$@" lean4/core-check.s
$(depth_lib): $(depth_members) Makefile linux/build.mk lean4/cache-check.mk
	$(AR) rcsD "$@.depth" $(filter %.o,$^)
	mv "$@.depth" "$@"

$(runtime)/lean-v5-depth: $(runtime)/cache-defaults.o $(v5_reader) $(runtime)/defaults-sha256.o $(depth_lib)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^
$(runtime)/lean-v5-depth-%: $(runtime)/cache-defaults-%.o $(v5_reader) $(runtime)/defaults-sha256.o $(depth_lib)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^

$(runtime)/depth-edges.o: tests/v5/DepthCheck.s lean4/core-depth.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/depth-edges: $(runtime)/depth-edges.o
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $<

.PHONY: depth-check depth-stress depth-fields
depth-check: defaults-check $(runtime)/lean-v5-depth $(runtime)/depth-edges
	$(runtime)/depth-edges
depth-stress: depth-check $(runtime)/lean-v5-depth-small $(runtime)/lean-v5-depth-collide
depth-fields: depth-check fieldview elf-link
	python3 -B tools/share_fields.py --depth --ar "$(AR)" --ld "$(LD)" "$(runtime)" $(runtime)/cache-defaults.o $(v5_reader) $(runtime)/defaults-sha256.o $(depth_lib)
