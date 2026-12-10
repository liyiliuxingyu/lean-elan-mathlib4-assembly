.PHONY: test-sha256
test: test-sha256

$(BUILD_DIR)/test-sha256.so: $(BUILD_DIR)/sha256.o
	$(LD) -shared $(LDFLAGS) -o "$@" "$<"

test-sha256: $(BUILD_DIR)/test-sha256.so
	python3 test_sha256.py "$<"
