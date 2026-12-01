.PHONY: test-show test-show-oracle
test: test-show

test-show: $(BUILD_DIR)/elan
	@sh test_show.sh "$(abspath $(BUILD_DIR))/elan"

test-show-oracle: $(BUILD_DIR)/elan
	@set -eu; ref=$$(command -v "$(ELAN_ORACLE)"); \
	case "$$ref" in /*) ;; *) ref="$$PWD/$$ref";; esac; \
	sh test_show.sh "$(abspath $(BUILD_DIR))/elan" "$$ref"

.PHONY: test-show-terminal-oracle
test-show-terminal-oracle: $(BUILD_DIR)/elan
	@set -eu; ref=$$(command -v "$(ELAN_ORACLE)"); \
	case "$$ref" in /*) ;; *) ref="$$PWD/$$ref";; esac; \
	sh test_show_terminal.sh "$(abspath $(BUILD_DIR))/elan" "$$ref"
