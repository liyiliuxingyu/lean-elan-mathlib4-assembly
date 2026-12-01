# Raw-image batch term output preserves the canonical single-term payload.
.PHONY: test-olean-terms
test: test-olean-terms
test-olean-terms: $(BUILD_DIR)/mathlib-olean $(BUILD_DIR)/olean_graph_fixture.o
	@set -eu; \
	scratch=$$(mktemp -d); trap 'rm -rf -- "$$scratch"' EXIT; \
	reader="$(BUILD_DIR)/mathlib-olean"; \
	$(OBJCOPY) -O binary -j .graph_term "$(BUILD_DIR)/olean_graph_fixture.o" "$$scratch/Term.olean"; \
	$(OBJCOPY) -O binary -j .graph_leaf "$(BUILD_DIR)/olean_graph_fixture.o" "$$scratch/Axiom.olean"; \
	"$$reader" --term "$$scratch/Term.olean" cacheTestTerm > "$$scratch/one"; \
	printf 'theorem\tcacheTestTerm\n' > "$$scratch/expected"; cat "$$scratch/one" >> "$$scratch/expected"; \
	"$$reader" --terms "$$scratch/Term.olean" cacheTestTerm > "$$scratch/output"; \
	cmp "$$scratch/expected" "$$scratch/output"; \
	set --; i=0; : > "$$scratch/expected"; while test "$$i" -lt 20; do \
	    set -- "$$@" cacheTestTerm missing; \
	    printf 'theorem\tcacheTestTerm\n' >> "$$scratch/expected"; cat "$$scratch/one" >> "$$scratch/expected"; \
	    printf 'missing\tmissing\n' >> "$$scratch/expected"; i=$$((i+1)); \
	done; status=0; "$$reader" --terms "$$scratch/Term.olean" "$$@" > "$$scratch/output" || status=$$?; \
	test "$$status" -eq 1; cmp "$$scratch/expected" "$$scratch/output"; \
	status=0; "$$reader" --terms "$$scratch/Term.olean" missing cacheTestTerm > "$$scratch/output" || status=$$?; \
	test "$$status" -eq 1; printf 'missing\tmissing\ntheorem\tcacheTestTerm\n' > "$$scratch/expected"; \
	cat "$$scratch/one" >> "$$scratch/expected"; cmp "$$scratch/expected" "$$scratch/output"; \
	status=0; "$$reader" --terms "$$scratch/Axiom.olean" missing cacheTestLeaf > "$$scratch/output" 2> "$$scratch/error" || status=$$?; \
	test "$$status" -eq 2; printf 'missing\tmissing\n' > "$$scratch/expected"; \
	cmp "$$scratch/expected" "$$scratch/output"; grep -Fq 'requires a theorem' "$$scratch/error"; \
	status=0; "$$reader" --terms "$$scratch/Term.olean" cacheTestTerm bad..name > "$$scratch/output" 2> "$$scratch/error" || status=$$?; \
	test "$$status" -eq 2; printf 'theorem\tcacheTestTerm\n' > "$$scratch/expected"; cat "$$scratch/one" >> "$$scratch/expected"; \
	cmp "$$scratch/expected" "$$scratch/output"; grep -Fq 'invalid qualified name' "$$scratch/error"; \
	status=0; "$$reader" --terms "$$scratch/Term.olean" > "$$scratch/output" 2> "$$scratch/error" || status=$$?; \
	test "$$status" -eq 2; test ! -s "$$scratch/output"; grep -Fq 'usage:' "$$scratch/error"; \
	status=0; "$$reader" --terms "$$scratch/Term.olean" cacheTestTerm > /dev/full 2> "$$scratch/error" || status=$$?; \
	test "$$status" -eq 2; grep -Fq 'failed to write' "$$scratch/error"; \
	printf '%s\n' 'raw olean batch terms tests passed'
