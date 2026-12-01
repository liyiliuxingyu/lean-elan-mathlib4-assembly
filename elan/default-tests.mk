.PHONY: test-default test-default-oracle
test: test-default

test-default: $(BUILD_DIR)/elan
	@sh test_default.sh "$(abspath $(BUILD_DIR))/elan"

test-default-oracle: $(BUILD_DIR)/elan
	@set -eu; ref=$$(command -v "$(ELAN_ORACLE)"); \
	case "$$ref" in /*) ;; *) ref="$$PWD/$$ref";; esac; \
	sh test_default.sh "$(abspath $(BUILD_DIR))/elan" "$$ref"
