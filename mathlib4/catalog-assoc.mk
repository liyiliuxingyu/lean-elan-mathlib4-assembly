# SPDX-License-Identifier: Apache-2.0
# Opt-in module associativity retains the same page-rounded image budget.
.PHONY: test-catalog-assoc
test: test-catalog-assoc
test-catalog-assoc: $(BUILD_DIR)/mathlib-catalog $(BUILD_DIR)/mathlib-ltar $(BUILD_DIR)/catalog-test-pipe
	@AS="$(AS)" ASFLAGS="$(ASFLAGS)" OBJCOPY="$(OBJCOPY)" \
	    $(SHELL) catalog-assoc-test.sh "$(abspath $(BUILD_DIR))"
