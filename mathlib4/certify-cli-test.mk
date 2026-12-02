# SPDX-License-Identifier: Apache-2.0
# The implementation emits a complete certificate, so failed single-name
# requests must never leave a TSV status or an incomplete source on stdout.
.PHONY: test-certify-cli
test: test-certify-cli
test-certify-cli: $(BUILD_DIR)/mathlib-olean $(BUILD_DIR)/mathlib-ltar $(BUILD_DIR)/mathlib-catalog $(BUILD_DIR)/ltar_payload_fixture.o
	@set -eu; tmp=$$(mktemp -d); trap 'rm -rf -- "$$tmp"' EXIT; bin="$(abspath $(BUILD_DIR))"; \
	$(OBJCOPY) -O binary -j .ltar_payload "$(BUILD_DIR)/ltar_payload_fixture.o" "$$tmp/good.ltar"; \
	LC_ALL=C sed 's/True/Nope/g' "$$tmp/good.ltar" > "$$tmp/unsupported.ltar"; \
	LC_ALL=C sed 's/\o042\o006\o006/\o002\o006\o006/' "$$tmp/good.ltar" > "$$tmp/axiom.ltar"; \
	for sample in good unsupported axiom; do \
	    "$$bin/mathlib-ltar" --cat "$$tmp/$$sample.ltar" lib/Tiny.olean > "$$tmp/$$sample.olean"; \
	    "$$bin/mathlib-catalog" build "$$tmp/$$sample.idx" "$$tmp/$$sample.ltar"; \
	done; \
	check() { expect=$$1; shift; status=0; "$$@" > "$$tmp/out" 2> "$$tmp/err" || status=$$?; \
	    test "$$status" -eq "$$expect"; }; \
	for format in olean ltar catalog; do \
	    case "$$format" in catalog) flag=certify-prop; ext=idx;; *) flag=--certify-prop; ext="$$format";; esac; \
	    reader="$$bin/mathlib-$$format"; \
	    check 0 "$$reader" "$$flag" "$$tmp/good.$$ext" cacheStageSix; \
	    test ! -s "$$tmp/err"; test -s "$$tmp/out"; \
	    grep -q '^import Init$$' "$$tmp/out"; grep -q '^theorem cacheCertificate : True :=' "$$tmp/out"; \
	    if test "$$format" = olean; then cp "$$tmp/out" "$$tmp/expected.lean"; \
	    else cmp "$$tmp/expected.lean" "$$tmp/out"; fi; \
	    check 1 "$$reader" "$$flag" "$$tmp/good.$$ext" absent; test ! -s "$$tmp/out"; test ! -s "$$tmp/err"; \
	    check 1 "$$reader" "$$flag" "$$tmp/unsupported.$$ext" cacheStageSix; test ! -s "$$tmp/out"; test ! -s "$$tmp/err"; \
	    check 2 "$$reader" "$$flag" "$$tmp/axiom.$$ext" cacheStageSix; test ! -s "$$tmp/out"; test -s "$$tmp/err"; \
	    check 2 "$$reader" "$$flag" "$$tmp/good.$$ext" 'bad..name'; test ! -s "$$tmp/out"; test -s "$$tmp/err"; \
	    check 2 "$$reader" "$$flag" "$$tmp/good.$$ext"; test ! -s "$$tmp/out"; test -s "$$tmp/err"; \
	    check 2 "$$reader" "$$flag" "$$tmp/good.$$ext" cacheStageSix cacheStageSix; test ! -s "$$tmp/out"; test -s "$$tmp/err"; \
	    check 2 "$$reader" "$$flag" "$$tmp/missing.$$ext" cacheStageSix; test ! -s "$$tmp/out"; test -s "$$tmp/err"; \
	    status=0; "$$reader" "$$flag" "$$tmp/good.$$ext" cacheStageSix > /dev/full 2> "$$tmp/err" || status=$$?; \
	    test "$$status" -eq 2; test -s "$$tmp/err"; \
	done; \
	printf '%s\n' 'three certificate CLIs matched success, empty rejection, arity and I/O cases'
