# SPDX-License-Identifier: Apache-2.0
.PHONY: test-graph-write
test: test-graph-write
test-graph-write: $(BUILD_DIR)/olean_term.o $(BUILD_DIR)/olean_term_data.o $(cache_reader)
	@set -eu; dir=$$(mktemp -d); trap 'rm -rf -- "$$dir"' EXIT; \
	for fault in 0 1 2; do \
	    $(AS) --64 -I . $(ASFLAGS) --defsym GRAPH_FAULT=$$fault \
	        -o "$$dir/fixture.o" graph_write_fixture.s; \
	    $(LD) $(LDFLAGS) -o "$$dir/test" "$$dir/fixture.o" \
	        "$(BUILD_DIR)/olean_term.o" "$(BUILD_DIR)/olean_term_data.o" $(cache_reader); \
	    $(OBJCOPY) -O binary -j .graph_write_expected "$$dir/fixture.o" "$$dir/expected"; \
	    $(OBJCOPY) -O binary -j .graph_write_prefix "$$dir/fixture.o" "$$dir/prefix"; \
	    want=0; sample=expected; \
	    if test "$$fault" -ne 0; then want=255; sample=prefix; fi; \
	    status=0; "$$dir/test" > "$$dir/out" || status=$$?; test "$$status" -eq "$$want"; \
	    cmp "$$dir/$$sample" "$$dir/out"; \
	    "$$dir/test" | cat > "$$dir/pipe-out"; cmp "$$dir/$$sample" "$$dir/pipe-out"; \
	    status=0; "$$dir/test" > /dev/full || status=$$?; test "$$status" -eq 254; \
	done; \
	printf '%s\n' 'graph output buffer, oversized row, late error prefix and write failure tests passed'
