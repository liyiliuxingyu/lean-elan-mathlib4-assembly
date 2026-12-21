archive_reader := $(BUILD_DIR)/ltar_directory.o $(BUILD_DIR)/catalog_archive.o \
   $(BUILD_DIR)/ltar_zstd_stream.o $(BUILD_DIR)/ltar-utf8.o $(cache_reader) \
   $(lgz_objects) $(zstd_objects) $(BUILD_DIR)/zstd_dict.o
catalog_objects := $(addprefix $(BUILD_DIR)/,catalog_cli.o catalog_build.o catalog_index.o \
   catalog_save.o catalog_memory.o catalog_key.o catalog_input.o)
all: $(BUILD_DIR)/mathlib-catalog

$(BUILD_DIR)/mathlib-catalog: $(catalog_objects) $(archive_reader) $(cache_term)
	$(LD) $(LDFLAGS) -o "$@" $^

$(BUILD_DIR)/catalog_cli.o $(BUILD_DIR)/catalog_build.o $(BUILD_DIR)/catalog_memory.o \
$(BUILD_DIR)/catalog_index.o $(BUILD_DIR)/catalog_save.o $(BUILD_DIR)/catalog_input.o: catalog_layout.inc

$(BUILD_DIR)/catalog_cli.o $(BUILD_DIR)/catalog_key.o $(BUILD_DIR)/catalog_archive.o \
$(BUILD_DIR)/catalog_build.o $(BUILD_DIR)/catalog_key_test.o $(BUILD_DIR)/catalog_archive_test.o: olean_layout.inc

$(BUILD_DIR)/catalog-key-test: $(BUILD_DIR)/catalog_key_test.o $(BUILD_DIR)/catalog_key.o $(cache_reader)
	$(LD) $(LDFLAGS) -o "$@" $^

$(BUILD_DIR)/catalog-archive-test: $(BUILD_DIR)/catalog_archive_test.o $(archive_reader)
	$(LD) $(LDFLAGS) -o "$@" $^

.PHONY: test-catalog
test: test-catalog
test-catalog: $(BUILD_DIR)/mathlib-catalog $(BUILD_DIR)/catalog-key-test $(BUILD_DIR)/mathlib-ltar $(BUILD_DIR)/ltar_payload_fixture.o
	"$(BUILD_DIR)/catalog-key-test"
	@set -eu; dir=$$(mktemp -d); trap 'rm -rf -- "$$dir"' EXIT; \
	catcli="$(abspath $(BUILD_DIR))/mathlib-catalog"; ltar="$(abspath $(BUILD_DIR))/mathlib-ltar"; \
	$(OBJCOPY) -O binary -j .ltar_payload "$(BUILD_DIR)/ltar_payload_fixture.o" "$$dir/first"; \
	cd "$$dir"; cp first second; \
	"$$catcli" build index first second; \
	"$$catcli" stats index > out; printf 'archives\t2\ndeclarations\t2\nunqueryable\t0\n' | cmp - out; \
	"$$catcli" lookup index '«cacheStageSix»' cacheStageSix > out; \
	printf 'theorem\t%s\t%s/first\n' '«cacheStageSix»' "$$dir" cacheStageSix "$$dir" | cmp - out; \
	"$$ltar" --term first cacheStageSix > proof; "$$catcli" term index cacheStageSix > out; cmp proof out; \
	fail() { expect=$$1; shift; status=0; "$$catcli" "$$@" >out 2>err || status=$$?; test "$$status" -eq "$$expect"; }; \
	status=0; "$$ltar" --terms first cacheStageSix absent cacheStageSix > direct || status=$$?; test "$$status" -eq 1; \
	fail 2 terms index; \
	fail 1 terms index cacheStageSix absent cacheStageSix; cmp direct out; \
	{ printf 'theorem\tcacheStageSix\n'; cat proof; printf 'missing\tabsent\ntheorem\tcacheStageSix\n'; cat proof; } | cmp - out; \
	status=0; "$$catcli" terms index cacheStageSix > /dev/full 2>err || status=$$?; test "$$status" -eq 2; \
	fail 1 lookup index absent cacheStageSix absent; \
	printf 'missing\tabsent\ntheorem\tcacheStageSix\t%s/first\nmissing\tabsent\n' "$$dir" | cmp - out; \
	cp index original; fail 2 build index first missing-file; cmp original index; test -s err; \
	"$$catcli" build index second first; "$$catcli" lookup index cacheStageSix > out; \
	printf 'theorem\tcacheStageSix\t%s/second\n' "$$dir" | cmp - out; \
	printf '\000changed-comment\000' >> second; fail 2 term index cacheStageSix; test ! -s out; grep -q 'differs' err; \
	rm second; "$$catcli" lookup index cacheStageSix > out; fail 2 term index cacheStageSix; test ! -s out; \
	printf 'keep' > other; fail 2 build other first; printf 'keep' | cmp - other; \
	ln -s original pointer; fail 2 build pointer first; test -L pointer; \
	cp original truncated; truncate -s -1 truncated; fail 2 lookup truncated x; test ! -s out; \
	cp original damaged; printf '\377\377\377\377\377\377\377\377' | dd of=damaged bs=1 seek=24 conv=notrunc status=none; fail 2 stats damaged; \
	long=$$(awk 'BEGIN { for(i=0; i<19000; ++i) printf "a" }'); \
	fail 1 lookup index "$$long" cacheStageSix "$$long"; \
	printf 'missing\t%s\ntheorem\tcacheStageSix\t%s/second\nmissing\t%s\n' "$$long" "$$dir" "$$long" | cmp - out; \
	fail 2 lookup index 'bad..name'; test ! -s out; \
	status=0; "$$catcli" lookup index cacheStageSix > /dev/full 2>err || status=$$?; test "$$status" -eq 2; \
	printf '%s\n' 'catalog snapshot, precedence, atomic rebuild, stale proof and query tests passed'

$(BUILD_DIR)/catalog-test-pipe: $(BUILD_DIR)/catalog_test_pipe.o
	$(LD) $(LDFLAGS) -o "$@" $^

.PHONY: test-catalog-lru
test-catalog: test-catalog-lru
test-catalog-lru: $(BUILD_DIR)/mathlib-catalog $(BUILD_DIR)/mathlib-ltar $(BUILD_DIR)/catalog-test-pipe
	@set -eu; dir=$$(mktemp -d); trap 'rm -rf -- "$$dir"' EXIT; suffix=65; \
	for module in A B C D E F; do \
	    set --; case "$$module" in \
	        D) set -- --defsym LTAR_FIXTURE_PADDING=$$((64 * 1024 * 1024 - 6144));; \
	        E) set -- --defsym LTAR_FIXTURE_PADDING=$$((64 * 1024 * 1024 - 3072));; \
	        F) set -- --defsym LTAR_FIXTURE_PADDING=$$((64 * 1024 * 1024));; \
	    esac; \
	    $(AS) --64 $(ASFLAGS) --defsym LTAR_FIXTURE_SUFFIX=$$suffix "$$@" \
	        -o "$$dir/fixture.o" ltar_payload_fixture.s; \
	    $(OBJCOPY) -O binary -j .ltar_payload "$$dir/fixture.o" "$$dir/$$module"; \
	    suffix=$$((suffix + 1)); \
	done; \
	$(SHELL) test_catalog_lru.sh "$(abspath $(BUILD_DIR))" "$$dir"

.PHONY: test-catalog-ordinal
test-catalog: test-catalog-ordinal
test-catalog-ordinal: $(BUILD_DIR)/mathlib-catalog
	@set -eu; dir=$$(mktemp -d); trap 'rm -rf -- "$$dir"' EXIT; \
	$(AS) --64 $(ASFLAGS) --defsym LTAR_FIXTURE_ORDINAL=1 -o "$$dir/ordinal.o" ltar_payload_fixture.s; \
	$(OBJCOPY) -O binary -j .ltar_payload "$$dir/ordinal.o" "$$dir/input.ltar"; \
	$(SHELL) catalog-ordinal-test.sh "$(abspath $(BUILD_DIR))/mathlib-catalog" "$$dir/input.ltar"

.PHONY: test-catalog-input
test-catalog: test-catalog-input
test-catalog-input: $(BUILD_DIR)/mathlib-catalog
	@set -eu; dir=$$(mktemp -d); trap 'rm -rf -- "$$dir"' EXIT; \
	for pair in 'A 65' 'B 66'; do set -- $$pair; \
	    $(AS) --64 $(ASFLAGS) --defsym LTAR_FIXTURE_SUFFIX=$$2 -o "$$dir/fixture.o" ltar_payload_fixture.s; \
	    $(OBJCOPY) -O binary -j .ltar_payload "$$dir/fixture.o" "$$dir/$$1"; \
	done; $(SHELL) catalog-input-test.sh "$(abspath $(BUILD_DIR))/mathlib-catalog" "$$dir"

# Expose the existing reader to the standalone Lean kernel without pulling
# in catalog or replay commands and their entry points.
$(BUILD_DIR)/lean-cache-reader.o: $(archive_reader) $(BUILD_DIR)/olean_term_data.o $(BUILD_DIR)/olean_search_path.o
	$(LD) -r $(LDFLAGS) -o "$@" $^
.PHONY: lean-cache-reader
lean-cache-reader: $(BUILD_DIR)/lean-cache-reader.o
