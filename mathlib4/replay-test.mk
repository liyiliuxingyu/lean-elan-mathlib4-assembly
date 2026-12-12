# Offline checks against independently assembled Lean 4.19 expression graphs.
$(BUILD_DIR)/replay-test: $(BUILD_DIR)/replay_test.o $(BUILD_DIR)/replay.o $(BUILD_DIR)/replay_statement.o $(BUILD_DIR)/prop_decide.o \
        $(BUILD_DIR)/olean_term_data.o $(cache_reader)
	$(LD) $(LDFLAGS) -o "$@" $^

$(BUILD_DIR)/replay.o: replay-defeq20.inc replay-signatures20.inc replay-rules11-logic.inc replay-rules11-eq.inc replay-equality20.inc replay-rules11-iff-init.inc \
        replay-rules12-or.inc replay-rules12-signatures.inc replay-prop14.inc replay-signatures18.inc
$(BUILD_DIR)/replay_test.o: olean_layout.inc replay-rules11-logic-fixture.inc replay-rules11-logic-cases.inc \
        replay-rules11-eq-fixture.inc replay-rules11-eq-cases.inc statement11-fixture.inc statement11-cases.inc statement18-fixture.inc statement18-cases.inc \
        replay-rules11-iff-init-fixture.inc replay-rules11-iff-init-cases.inc \
        replay-rules12-fixture.inc replay-rules12-cases.inc replay-prop14-fixture.inc replay-prop14-cases.inc

$(BUILD_DIR)/replay_test.o: replay-logic18-fixture.inc replay-logic18-cases.inc
$(BUILD_DIR)/replay_test.o: replay-logic20-fixture.inc replay-logic20-cases.inc
$(BUILD_DIR)/replay_test.o: statement20-fixture.inc statement20-cases.inc

$(BUILD_DIR)/replay_test.o: replay-logic21-fixture.inc replay-logic21-cases.inc statement21-fixture.inc statement21-cases.inc
$(BUILD_DIR)/replay.o: replay-signatures21.inc replay-defeq21.inc replay-truth21.inc
$(BUILD_DIR)/replay_statement.o: statement21.inc

.PHONY: test-replay
test: test-replay
test-replay: $(BUILD_DIR)/replay-test
	"$(BUILD_DIR)/replay-test"
	@printf '%s\n' 'proof replay and closed-statement regression tests passed'

.PHONY: test-replay-cli
test-replay: test-replay-cli
test-replay-cli: $(BUILD_DIR)/mathlib-olean $(BUILD_DIR)/mathlib-ltar $(BUILD_DIR)/mathlib-catalog $(BUILD_DIR)/ltar_payload_fixture.o
	@set -eu; tmp=$$(mktemp -d); trap 'rm -rf -- "$$tmp"' EXIT; bin="$(abspath $(BUILD_DIR))"; \
	$(OBJCOPY) -O binary -j .ltar_payload "$(BUILD_DIR)/ltar_payload_fixture.o" "$$tmp/good.ltar"; \
	cd "$$tmp"; \
	LC_ALL=C sed 's/intro/intrX/g' good.ltar > unknown.ltar; \
	for sample in good unknown; do \
	    "$$bin/mathlib-ltar" --cat "$$sample.ltar" lib/Tiny.olean > "$$sample.olean"; \
	    "$$bin/mathlib-catalog" build "$$sample.idx" "$$sample.ltar"; \
	done; \
	check() { status=0; "$$@" > out 2> err || status=$$?; test "$$status" -eq "$$expect"; cmp want out; }; \
	for cmd in olean ltar catalog; do \
	    case "$$cmd" in catalog) flag=replay; ext=idx;; *) flag=--replay; ext="$$cmd";; esac; \
	    reader="$$bin/mathlib-$$cmd"; \
	    printf 'verified-closed\tcacheStageSix\n' > want; expect=0; \
	    check "$$reader" "$$flag" "good.$$ext" cacheStageSix; test ! -s err; \
	    printf 'missing\tabsent\nverified-closed\tcacheStageSix\nmissing\tabsent\n' > want; expect=1; \
	    check "$$reader" "$$flag" "good.$$ext" absent cacheStageSix absent; test ! -s err; \
	    printf 'unverified\tcacheStageSix\n' > want; \
	    check "$$reader" "$$flag" "unknown.$$ext" cacheStageSix; test ! -s err; \
	    : > want; expect=2; \
	    check "$$reader" "$$flag" "good.$$ext" 'bad..name'; test -s err; \
	    check "$$reader" "$$flag" "good.$$ext"; test -s err; \
	done; \
	printf '%s\n' 'three replay commands matched verified, missing, unverified and error cases'

.PHONY: test-replay-rules11-oracle test-replay-rules12-oracle test-replay-rules14-oracle
.PHONY: test-replay-rules18-oracle
.PHONY: test-replay-rules21-oracle
test-replay-rules21-oracle: test-replay-rules11-oracle
.PHONY: test-replay-rules20-oracle
test-replay-rules20-oracle: test-replay-rules11-oracle
test-replay-rules18-oracle: test-replay-rules11-oracle
test-replay-rules14-oracle: test-replay-rules11-oracle
test-replay-rules12-oracle: test-replay-rules11-oracle
test-replay-rules11-oracle: $(BUILD_DIR)/mathlib-olean
	@LEAN="$(LEAN)" $(SHELL) replay-rules11-oracle.sh "$(abspath $(BUILD_DIR))/mathlib-olean"

.PHONY: test-replay-cache-module-oracle
test-lean: test-replay-cache-module-oracle
test-replay-cache-module-oracle: $(BUILD_DIR)/mathlib-olean
	@LEAN="$(LEAN)" $(SHELL) replay-cache-module-test.sh "$(abspath $(BUILD_DIR))/mathlib-olean"

# Pinned LTARs only. Compare the single-process native traversal to raw
# replay, official declaration ordinals and kernel checks in fresh Init.
# The kernel target also retries every proof that needs external constants.
# Supplying just the classical rows as the reference yields the full list.
.PHONY: test-replay-closure-full test-replay-closure-kernel test-recheck-dependencies
test-replay-closure-full test-replay-closure-kernel: $(BUILD_DIR)/mathlib-ltar $(BUILD_DIR)/mathlib-olean
	@set -eu; test -d "$(FULL_CORPUS)"; \
	tmp=$$(mktemp -d); trap 'rm -rf -- "$$tmp"' EXIT; \
	libdir=$$("$(LEAN)" --print-libdir); status=0; \
	"$<" --replay-module "$(FULL_CORPUS)" "$$libdir" Mathlib > "$$tmp/rows" || status=$$?; \
	test "$$status" -eq 1; \
	previous=proof-results.tsv; \
	if test "$@" = test-replay-closure-kernel; then \
	    previous="$$tmp/classical"; \
	    awk -F '\t' '$$2=="classical-tautology"' proof-results.tsv > "$$previous"; \
	fi; \
	python3 replay-closure-oracle.py --lean "$(LEAN)" --leantar "$(LEANTAR)" \
	    --archives "$(FULL_CORPUS)" --rows "$$tmp/rows" --output "$$tmp/results" \
	    --olean "$(BUILD_DIR)/mathlib-olean" --jobs "$(or $(FULL_JOBS),3)" \
	    --previous "$$previous" > "$$tmp/all"; \
	cmp proof-results.tsv "$$tmp/results"; \
	printf '%s\n' 'pinned closure, raw replay, official ordinals and recorded proof ledger match'; \
	if test "$@" = test-replay-closure-full; then exit 0; fi; \
	python3 replay-closure-oracle.py --lean "$(LEAN)" --archives "$(FULL_CORPUS)" \
	    --ltar "$<" --changes "$$tmp/all" --batch-size "$(or $(KERNEL_MODULE_BATCH),64)" > "$$tmp/checked"; \
	awk -F '\t' '$$5=="deferred"{print $$1 "\t" $$4 "\taccepted"}' "$$tmp/all" > "$$tmp/requested"; \
	LC_ALL=C sort "$$tmp/requested" | cmp - "$$tmp/checked"; \
	printf 'official kernel rechecked %s stored proofs (%s using external imports)\n' \
	  "$$(wc -l < "$$tmp/all")" "$$(wc -l < "$$tmp/checked")"
test-recheck-dependencies: $(BUILD_DIR)/mathlib-ltar
	@bash recheck-dependencies-test.sh "$<" "$(FULL_CORPUS)" "$(LEAN)"
