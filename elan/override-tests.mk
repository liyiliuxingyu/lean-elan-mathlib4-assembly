.PHONY: test-override test-override-oracle
test: test-override

test-override: $(BUILD_DIR)/elan
	@sh test_override.sh "$(abspath $(BUILD_DIR))/elan"

test-override-oracle: $(BUILD_DIR)/elan
	@set -eu; ref=$$(command -v "$(ELAN_ORACLE)"); \
	case "$$ref" in /*) ;; *) ref="$$PWD/$$ref";; esac; \
	sh test_override.sh "$(abspath $(BUILD_DIR))/elan" "$$ref"
