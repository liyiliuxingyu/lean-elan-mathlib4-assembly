.PHONY: test-uninstall test-uninstall-oracle
test: test-uninstall

test-uninstall: $(BUILD_DIR)/elan
	@sh test_uninstall.sh "$(abspath $(BUILD_DIR))/elan"

test-uninstall-oracle: $(BUILD_DIR)/elan
	@set -eu; ref=$$(command -v "$(ELAN_ORACLE)"); \
	case "$$ref" in /*) ;; *) ref="$$PWD/$$ref";; esac; \
	sh test_uninstall.sh "$(abspath $(BUILD_DIR))/elan" "$$ref"
