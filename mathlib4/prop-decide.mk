# SPDX-License-Identifier: Apache-2.0
$(BUILD_DIR)/prop_decide.o $(BUILD_DIR)/prop_decide_test.o: olean_layout.inc
$(BUILD_DIR)/prop-decide-test: $(BUILD_DIR)/prop_decide_test.o $(BUILD_DIR)/prop_decide.o $(BUILD_DIR)/olean_term_data.o $(cache_reader)
	$(LD) $(LDFLAGS) -o "$@" $^
.PHONY: test-prop-decide
test: test-prop-decide
test-prop-decide: $(BUILD_DIR)/prop-decide-test
	"$(BUILD_DIR)/prop-decide-test"
	@printf '%s\n' 'bounded classical propositional statement tests passed'

.PHONY: test-prop-decide-oracle
test-prop-decide-oracle: $(BUILD_DIR)/mathlib-olean
	@LEAN="$(LEAN)" $(SHELL) prop-decide-oracle.sh "$(abspath $(BUILD_DIR))/mathlib-olean"
