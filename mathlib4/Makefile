BUILD_DIR ?= build
LEAN ?= lean
OBJCOPY ?= objcopy

objects := $(BUILD_DIR)/verify.o $(BUILD_DIR)/nat_succ_injective.o
cache_reader := $(BUILD_DIR)/olean_read.o $(BUILD_DIR)/olean_index.o
cache_cli := $(BUILD_DIR)/olean_cli.o
cache_graph := $(BUILD_DIR)/olean_graph.o $(BUILD_DIR)/olean_search_path.o
cache_term := $(BUILD_DIR)/olean_term.o $(BUILD_DIR)/olean_term_data.o $(BUILD_DIR)/replay.o $(BUILD_DIR)/replay_statement.o $(BUILD_DIR)/prop_decide.o
cache_test := $(BUILD_DIR)/olean_test.o

.PHONY: all test test-lean test-cache test-graph test-term
all: $(BUILD_DIR)/selftest $(BUILD_DIR)/export-lean $(BUILD_DIR)/mathlib-olean $(BUILD_DIR)/mathlib-ltar $(BUILD_DIR)/mathlib-lgz

all: $(BUILD_DIR)/mathlib-v5
.PHONY: test-v5
test: test-v5
test-v5: $(BUILD_DIR)/mathlib-v5
	python3 -B ../tests/v5/check.py "$<"

$(BUILD_DIR)/module_v5.o: v5_regions.inc v5_versions.inc v5_records.inc v5_output.inc v5_stream.inc v5_expr.inc catalog_layout.inc
$(BUILD_DIR)/olean_read.o: olean_v5.inc v5_versions.inc
$(BUILD_DIR)/mathlib-v5: $(BUILD_DIR)/module_v5.o $(BUILD_DIR)/catalog_input.o $(BUILD_DIR)/catalog_memory.o
	$(LD) $(LDFLAGS) -o "$@" $^

$(BUILD_DIR):
	mkdir -p "$@"

$(objects) $(BUILD_DIR)/selftest.o $(BUILD_DIR)/export_lean.o: proof_format.inc
$(cache_reader) $(cache_cli) $(cache_test) $(cache_term) $(BUILD_DIR)/olean_graph.o: olean_layout.inc

$(BUILD_DIR)/%.o: %.s | $(BUILD_DIR)
	$(AS) --64 -I . $(ASFLAGS) -o "$@" "$<"

$(BUILD_DIR)/selftest: $(objects) $(BUILD_DIR)/selftest.o
	$(LD) $(LDFLAGS) -o "$@" $^

$(BUILD_DIR)/export-lean: $(objects) $(BUILD_DIR)/export_lean.o
	$(LD) $(LDFLAGS) -o "$@" $^

$(BUILD_DIR)/replay_module.o $(BUILD_DIR)/olean_imports.o $(BUILD_DIR)/cache_import_visit.o $(BUILD_DIR)/cache_restore_module.o: olean_layout.inc

$(BUILD_DIR)/mathlib-olean: $(BUILD_DIR)/replay_module.o $(BUILD_DIR)/olean_imports.o $(cache_cli) $(cache_reader) $(cache_graph) $(cache_term) $(BUILD_DIR)/catalog_input.o $(BUILD_DIR)/catalog_memory.o
	$(LD) $(LDFLAGS) -o "$@" $^

$(BUILD_DIR)/olean-test: $(cache_test) $(cache_reader)
	$(LD) $(LDFLAGS) -o "$@" $^

test-cache: $(BUILD_DIR)/olean-test test-graph test-term test-batch test-ltar
	"$(BUILD_DIR)/olean-test"

test-graph: $(BUILD_DIR)/mathlib-olean $(BUILD_DIR)/olean_graph_fixture.o
	@set -eu; \
	scratch=$$(mktemp -d); \
	trap 'rm -rf -- "$$scratch"' EXIT; \
	full="$$scratch/full"; shadow="$$scratch/shadow"; \
	mkdir -p "$$full/CacheTest" "$$shadow/CacheTest"; \
	fixture="$(BUILD_DIR)/olean_graph_fixture.o"; \
	$(OBJCOPY) -O binary -j .graph_root "$$fixture" "$$full/CacheTest/Root.olean"; \
	$(OBJCOPY) -O binary -j .graph_left "$$fixture" "$$full/CacheTest/Left.olean"; \
	$(OBJCOPY) -O binary -j .graph_right "$$fixture" "$$full/CacheTest/Right.olean"; \
	$(OBJCOPY) -O binary -j .graph_leaf "$$fixture" "$$full/CacheTest/Leaf.olean"; \
	reader="$(BUILD_DIR)/mathlib-olean"; root="$$full/CacheTest/Root.olean"; \
	LEAN_PATH="$$full" "$$reader" --recursive "$$root" \
		cacheTestRoot cacheTestLeft cacheTestRight cacheTestLeaf > "$$scratch/result"; \
	printf 'axiom\t%s\n' cacheTestRoot cacheTestLeft cacheTestRight cacheTestLeaf | cmp - "$$scratch/result"; \
	if LEAN_PATH="$$full" "$$reader" --recursive "$$root" \
		cacheTestLeaf cacheTestMissing > "$$scratch/result"; then exit 1; else test "$$?" -eq 1; fi; \
	printf 'axiom\tcacheTestLeaf\nmissing\tcacheTestMissing\n' | cmp - "$$scratch/result"; \
	if LEAN_PATH="$$shadow:$$full" "$$reader" --recursive "$$root" \
		cacheTestLeaf > "$$scratch/result" 2> "$$scratch/error"; then exit 1; else test "$$?" -eq 2; fi; \
	grep -Fq "$$shadow/CacheTest/Left.olean" "$$scratch/error"; \
	LEAN_PATH="$$shadow" "$$reader" --recursive "$$root" cacheTestRoot > "$$scratch/result"; \
	printf 'axiom\tcacheTestRoot\n' | cmp - "$$scratch/result"; \
	printf '%s\n' 'olean graph tests passed'

$(BUILD_DIR)/olean-term-data-test: $(BUILD_DIR)/olean_term_data_test.o $(BUILD_DIR)/olean_term_data.o
	$(LD) $(LDFLAGS) -o "$@" $^

$(BUILD_DIR)/olean_term.o: olean_term_syntax.inc

$(BUILD_DIR)/olean_term_data_test.o: olean_layout.inc

test-term: test-metadata $(BUILD_DIR)/mathlib-olean $(BUILD_DIR)/olean_graph_fixture.o $(BUILD_DIR)/olean-term-data-test
	"$(BUILD_DIR)/olean-term-data-test"
	@set -eu; \
	scratch=$$(mktemp -d); \
	trap 'rm -rf -- "$$scratch"' EXIT; \
	$(OBJCOPY) -O binary -j .graph_term "$(BUILD_DIR)/olean_graph_fixture.o" "$$scratch/Term.olean"; \
	"$(BUILD_DIR)/mathlib-olean" --term "$$scratch/Term.olean" cacheTestTerm > "$$scratch/output"; \
	awk -F '\t' 'NR == 1 { if ($$1 != "type" || $$2 <= 0) exit 1; t = $$2 } \
		NR == 2 { if ($$1 != "proof" || $$2 <= 0) exit 1; p = $$2 } \
		NR == 3 { if ($$1 != "expr" || $$2 != t || $$3 != "const" || $$4 != "True" || $$5 != 0) exit 1 } \
		NR == 4 { if ($$1 != "expr" || $$2 != p || $$3 != "const" || $$4 != "True.intro" || $$5 != 0) exit 1 } \
		END { if (NR != 4) exit 1 }' "$$scratch/output"; \
	$(OBJCOPY) -O binary -j .graph_term_cycle "$(BUILD_DIR)/olean_graph_fixture.o" "$$scratch/Cycle.olean"; \
	if "$(BUILD_DIR)/mathlib-olean" --term "$$scratch/Cycle.olean" cacheTestTermCycle \
		> "$$scratch/output" 2> "$$scratch/error"; then exit 1; else test "$$?" -eq 2; fi; \
	printf '%s\n' 'olean term tests passed'

test: $(BUILD_DIR)/selftest test-cache
	"$(BUILD_DIR)/selftest"

test-lean: $(BUILD_DIR)/export-lean
	"$(BUILD_DIR)/export-lean" > "$(BUILD_DIR)/NatSuccInjective.lean"
	"$(LEAN)" "$(BUILD_DIR)/NatSuccInjective.lean"

.PHONY: test-metadata
test-metadata: $(BUILD_DIR)/mathlib-olean $(BUILD_DIR)/olean_metadata_fixture.o
	@set -eu; \
	scratch=$$(mktemp -d); trap 'rm -rf -- "$$scratch"' EXIT; \
	fixture="$(BUILD_DIR)/olean_metadata_fixture.o"; \
	$(OBJCOPY) -O binary -j .meta_fixture "$$fixture" "$$scratch/Meta.olean"; \
	$(OBJCOPY) -O binary -j .meta_expected "$$fixture" "$$scratch/expected"; \
	"$(BUILD_DIR)/mathlib-olean" --term "$$scratch/Meta.olean" cacheMetaFixture > "$$scratch/rows"; \
	awk -F '\t' 'BEGIN{OFS="\t"} $$1=="metadata"{print $$4,$$5,($$5=="syntax" && $$6!=0 ? "@" : $$6)}' \
	    "$$scratch/rows" | cmp - "$$scratch/expected"; \
	for fault in 1 2 3; do \
	    $(AS) --64 $(ASFLAGS) --defsym META_FAULT=$$fault -o "$$scratch/fault.o" olean_metadata_fixture.s; \
	    $(OBJCOPY) -O binary -j .meta_fixture "$$scratch/fault.o" "$$scratch/Fault.olean"; \
	    status=0; "$(BUILD_DIR)/mathlib-olean" --term "$$scratch/Fault.olean" cacheMetaFixture \
	        > "$$scratch/result" 2> "$$scratch/error" || status=$$?; \
	    test "$$status" -eq 2; test -s "$$scratch/error"; \
	done; printf '%s\n' 'olean metadata tests passed'

.PHONY: test-batch
test-batch: $(BUILD_DIR)/mathlib-olean
	@set -eu; \
	scratch=$$(mktemp -d); trap 'rm -rf -- "$$scratch"' EXIT; \
	$(AS) --64 -I . $(ASFLAGS) --defsym BULK_FIXTURE=1 -o "$$scratch/bulk.o" olean_test.s; \
	$(OBJCOPY) -O binary -j .data "$$scratch/bulk.o" "$$scratch/bulk.olean"; \
	reader="$(BUILD_DIR)/mathlib-olean"; set --; \
	i=0; while test "$$i" -lt 8; do \
	    set -- "$$@" Nat.succ_injective 'Nat.«has.dot»' Nat.worker.17 absent; \
	    printf 'theorem\tNat.succ_injective\ndefinition\tNat.«has.dot»\ndefinition\tNat.worker.17\nmissing\tabsent\n'; \
	    i=$$((i+1)); done > "$$scratch/expected"; \
	for mode in local recursive; do \
	    status=0; if test "$$mode" = local; then \
	        "$$reader" "$$scratch/bulk.olean" "$$@" > "$$scratch/out" || status=$$?; \
	    else LEAN_PATH="" "$$reader" --recursive "$$scratch/bulk.olean" "$$@" > "$$scratch/out" || status=$$?; fi; \
	    test "$$status" -eq 1; cmp "$$scratch/expected" "$$scratch/out"; \
	done; \
	long=$$(awk 'BEGIN{for(i=0;i<18000;i++)printf "a"}'); \
	status=0; "$$reader" "$$scratch/bulk.olean" "$$@" "$$long" Nat.worker.17 > "$$scratch/out" || status=$$?; \
	test "$$status" -eq 1; printf 'missing\t%s\ndefinition\tNat.worker.17\n' "$$long" >> "$$scratch/expected"; \
	cmp "$$scratch/expected" "$$scratch/out"; \
	status=0; "$$reader" "$$scratch/bulk.olean" "$$@" > /dev/full 2> "$$scratch/error" || status=$$?; \
	test "$$status" -eq 2; grep -Fq 'failed to write' "$$scratch/error"; \
	sh olean-input-test.sh "$$reader" "$$scratch/bulk.olean" "$$scratch"; \
	printf '%s\n' 'olean indexed batch tests passed'

$(BUILD_DIR)/ltar-utf8.o: ../lean4/utf8.s | $(BUILD_DIR)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"

include lgz-test.mk
include zstd-test.mk
include catalog.mk

test: test-lgz test-zstd

$(BUILD_DIR)/ltar.o: ltar_payload.inc olean_layout.inc
$(BUILD_DIR)/ltar_zstd_stream.o: zstd.inc

$(BUILD_DIR)/ltar-rmdir.o: ../elan/remove_directory.s | $(BUILD_DIR)
	$(AS) --64 $(ASFLAGS) -o $@ $<

closure_objects := $(addprefix $(BUILD_DIR)/,cache_restore_module.o cache_core.o cache_manifest.o cache_snapshot.o sha256.o cache_import_visit.o)
$(BUILD_DIR)/mathlib-ltar: $(closure_objects) $(BUILD_DIR)/replay_module.o $(BUILD_DIR)/olean_imports.o $(BUILD_DIR)/ltar.o $(BUILD_DIR)/ltar_restore.o $(BUILD_DIR)/ltar_member.o $(BUILD_DIR)/ltar-rmdir.o $(archive_reader) $(cache_term)
	$(LD) $(LDFLAGS) -o "$@" $^

.PHONY: test-ltar
test-ltar: $(BUILD_DIR)/mathlib-ltar $(BUILD_DIR)/ltar_fixture.o
	@set -eu; \
	scratch=$$(mktemp -d); trap 'rm -rf -- "$$scratch"' EXIT; \
	for section in v1 v2 list_v1 list_v2 comments_v1 comments_v2 bad_size bad_text no_nul bad_tag; do \
	    $(OBJCOPY) -O binary -j .ltar_$$section "$(BUILD_DIR)/ltar_fixture.o" "$$scratch/$$section"; \
	done; reader="$(BUILD_DIR)/mathlib-ltar"; \
	for ver in v1 v2; do \
	    "$$reader" --list "$$scratch/$$ver" > "$$scratch/out"; cmp "$$scratch/list_$$ver" "$$scratch/out"; \
	    "$$reader" -k "$$scratch/$$ver" > "$$scratch/out"; cmp "$$scratch/comments_$$ver" "$$scratch/out"; \
	done; \
	for fault in bad_size bad_text no_nul bad_tag; do for flag in --list -k; do \
	    status=0; "$$reader" "$$flag" "$$scratch/$$fault" > "$$scratch/out" 2> "$$scratch/error" || status=$$?; \
	    test "$$status" -eq 2; test ! -s "$$scratch/out"; test -s "$$scratch/error"; \
	done; done; printf '%s\n' 'ltar metadata tests passed'

include metadata-test.mk

include ltar-payload-test.mk

include ltar-corpus-test.mk

include pairing.mk
include fib-test.mk

include catalog-corpus-test.mk

include catalog-nat-corpus.mk

.PHONY: test-catalog-full-corpus
test-catalog-full-corpus: $(BUILD_DIR)/mathlib-ltar $(BUILD_DIR)/mathlib-olean $(BUILD_DIR)/mathlib-catalog $(BUILD_DIR)/ltar_corpus_names.o
	@CC="$(CC)" LEAN="$(LEAN)" LEANTAR="$(LEANTAR)" BIN_DIR="$(abspath $(BUILD_DIR))" \
	  FULL_CORPUS="$(FULL_CORPUS)" FULL_JOBS="$(FULL_JOBS)" FULL_TERMS="$(FULL_TERMS)" FULL_REPLAY="$(FULL_REPLAY)" bash full-corpus-test.sh

include olean-terms.mk

include catalog-assoc.mk
include replay-test.mk

include prop-decide.mk

include certify-cli-test.mk

include graph-write.mk

.PHONY: test-replay-module
test: test-replay-module
test-replay-module: $(BUILD_DIR)/mathlib-olean $(BUILD_DIR)/mathlib-ltar
	@set -eu; tmp=$$(mktemp -d); trap 'rm -rf -- "$$tmp"' EXIT; \
	$(AS) --64 -I . $(ASFLAGS) --defsym LTAR_FIXTURE_ORDINAL=1 -o "$$tmp/fixture.o" ltar_payload_fixture.s; \
	$(OBJCOPY) -O binary -j .ltar_payload "$$tmp/fixture.o" "$$tmp/module.ltar"; \
	sh replay-module-test.sh "$(abspath $(BUILD_DIR))" "$$tmp/module.ltar"

.PHONY: test-imports test-imports-corpus
test-cache: test-imports
$(BUILD_DIR)/cache-import-visit-test.so: $(BUILD_DIR)/cache_import_visit.o $(BUILD_DIR)/olean_imports.o $(cache_reader)
	$(LD) $(LDFLAGS) -shared -Bsymbolic -o "$@" $^

test-imports: $(BUILD_DIR)/mathlib-olean $(BUILD_DIR)/mathlib-ltar $(BUILD_DIR)/cache-import-visit-test.so
	python3 test_imports.py "$(abspath $(BUILD_DIR))"

# Compile the optional reference program with the same official Lean runtime
# that opens the restored files. Keep generated C and its executable temporary.
test-imports-corpus: test-imports
	@set -eu; : "$${FULL_CORPUS:?set FULL_CORPUS}" "$${RESTORED_ROOT:?set RESTORED_ROOT}"; \
	tmp=$$(mktemp -d); trap 'rm -rf -- "$$tmp"' EXIT; \
	prefix=$$("$(LEAN)" --print-prefix); \
	test "$$("$(LEAN)" --githash)" = 6caaee842e9495688c1567e78c0e68dbb96942aa; \
	"$(LEAN)" --c="$$tmp/ImportOracle.c" ImportOracle.lean; \
	"$$prefix/bin/leanc" -leanshared -O2 -o "$$tmp/import-oracle" "$$tmp/ImportOracle.c" -lleanshared; \
	export LD_LIBRARY_PATH="$$prefix/lib/lean$${LD_LIBRARY_PATH:+:$$LD_LIBRARY_PATH}"; \
	printf '%s\n' 'import runtime Lean.Elab.Term' 'import Lean.Data.Json' > "$$tmp/RuntimeDep.lean"; \
	(cd "$$tmp" && "$$prefix/bin/lean" -o RuntimeDep.olean RuntimeDep.lean); \
	"$$tmp/import-oracle" "$$tmp/RuntimeDep.olean" > "$$tmp/official"; \
	printf 'import\tInit.olean\nruntime-only\tLean/Elab/Term.olean\nimport\tLean/Data/Json.olean\n' | cmp - "$$tmp/official"; \
	"$(abspath $(BUILD_DIR))/mathlib-olean" --imports "$$tmp/RuntimeDep.olean" | cmp - "$$tmp/official"; \
	python3 import-corpus-test.py "$(abspath $(BUILD_DIR))" "$$tmp/import-oracle" "$$FULL_CORPUS" "$$RESTORED_ROOT"

.PHONY: test-cache-closure
test-cache: test-cache-closure
test-cache-closure: $(BUILD_DIR)/test-cache-snapshot.so
	python3 -B cache-closure-test.py
	python3 -B cache-manifest-test.py
	python3 -B test_cache_snapshot.py "$<"

$(BUILD_DIR)/test-cache-snapshot.so: $(BUILD_DIR)/cache_snapshot.o $(BUILD_DIR)/sha256.o
	$(LD) -shared -Bsymbolic $(LDFLAGS) -o "$@" $^

.PHONY: test-native-closure-oracle
test-native-closure-oracle: $(BUILD_DIR)/mathlib-ltar
	bash cache-closure-oracle.sh "$<" "$(FULL_CORPUS)" "$(LEAN)"
	python3 -B native-closure-test.py "$<" "$(FULL_CORPUS)" "$(LEAN)"

$(BUILD_DIR)/cache_manifest.o: catalog-full-corpus.tsv cache-dependencies.tsv
include sha256.mk
