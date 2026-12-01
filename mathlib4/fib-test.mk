# Exact small and multiple-limb Fibonacci regression, with no Lean dependency.
.PHONY: test-fib test-fib-mathlib
test: test-fib

fib_cases := \
    '0 0 1' \
    '1 1 1' \
    '2 1 2' \
    '3 2 3' \
    '4 3 5' \
    '5 5 8' \
    '6 8 13' \
    '7 13 21' \
    '8 21 34' \
    '9 34 55' \
    '10 55 89' \
    '11 89 144' \
    '12 144 233' \
    '13 233 377' \
    '14 377 610' \
    '15 610 987' \
    '16 987 1597' \
    '17 1597 2584' \
    '18 2584 4181' \
    '19 4181 6765' \
    '20 6765 10946' \
    '32 2178309 3524578' \
    '46 1836311903 2971215073' \
    '47 2971215073 4807526976' \
    '92 7540113804746346429 12200160415121876738' \
    '93 12200160415121876738 19740274219868223167' \
    '94 19740274219868223167 31940434634990099905' \
    '95 31940434634990099905 51680708854858323072' \
    '96 51680708854858323072 83621143489848422977' \
    '97 83621143489848422977 135301852344706746049' \
    '98 135301852344706746049 218922995834555169026' \
    '99 218922995834555169026 354224848179261915075' \
    '100 354224848179261915075 573147844013817084101' \
    '127 155576970220531065681649693 251728825683549488150424261' \
    '128 251728825683549488150424261 407305795904080553832073954' \
    '255 87571595343018854458033386304178158174356588264390370 141693817714056513234709965875411919657707794958199867' \
    '256 141693817714056513234709965875411919657707794958199867 229265413057075367692743352179590077832064383222590237' \
    '511 27745922289305716855338470916082815029348872029647830861914852073402148308000613611082094085891168867554589 44893845313309942978077298160660626646181883623886239791269694466661322268805744081870933775586567858979269' \
    '512 44893845313309942978077298160660626646181883623886239791269694466661322268805744081870933775586567858979269 72639767602615659833415769076743441675530755653534070653184546540063470576806357692953027861477736726533858' \
    '1000 43466557686937456435688527675040625802564660517371780402481729089536555417949051890403879840079255169295922593080322634775209689623239873322471161642996440906533187938298969649928516003704476137795166849228875 70330367711422815821835254877183549770181269836358732742604905087154537118196933579742249494562611733487750449241765991088186363265450223647106012053374121273867339111198139373125598767690091902245245323403501'

test-fib: $(BUILD_DIR)/mathlib-pairing
	@set -eu; work=$$(mktemp -d); trap 'rm -rf -- "$$work"' EXIT; \
	reader="$(BUILD_DIR)/mathlib-pairing"; \
	printf '%s\n' $(fib_cases) > "$$work/cases"; \
	while read -r n a b; do \
	    "$$reader" fib "$$n" > "$$work/out"; printf '%s\n' "$$a" > "$$work/expected"; \
	    cmp "$$work/expected" "$$work/out"; \
	    "$$reader" fibpair "$$n" > "$$work/out"; printf '%s %s\n' "$$a" "$$b" > "$$work/expected"; \
	    cmp "$$work/expected" "$$work/out"; \
	done < "$$work/cases"; \
	zeroes=$$(awk 'BEGIN {for(i=0;i<20000;i++)printf "0"}'); \
	for n in 0 94 1000; do \
	    "$$reader" fib "$$zeroes$$n" > "$$work/out"; \
	    awk -v n="$$n" '$$1 == n {print $$2}' "$$work/cases" > "$$work/expected"; \
	    cmp "$$work/expected" "$$work/out"; \
	    "$$reader" fibpair "$$zeroes$$n" > "$$work/out"; \
	    awk -v n="$$n" '$$1 == n {print $$2, $$3}' "$$work/cases" > "$$work/expected"; \
	    cmp "$$work/expected" "$$work/out"; \
	done; \
	reject() { status=0; "$$reader" "$$@" > "$$work/out" 2> "$$work/error" || status=$$?; \
	    test "$$status" -eq 2; test ! -s "$$work/out"; test -s "$$work/error"; }; \
	reject fib; reject fibpair; reject fibonacci 1; reject fibpairs 1; \
	reject fib 1 2; reject fibpair 1 2; reject fib ''; reject fibpair ''; \
	reject fib '+1'; reject fib '-1'; reject fib ' 1'; reject fib '1 '; \
	reject fibpair '0x1'; reject fibpair '1.0'; reject fibpair '1_000'; \
	reject fib '18446744073709551616'; reject fibpair '18446744073709551616'; \
	reject fib '18446744073709551615'; reject fibpair '18446744073709551615'; \
	reject fib "$$zeroes"18446744073709551616; reject fibpair "$$zeroes"18446744073709551615; \
	reject fibpair '18446744073709551616x'; \
	for op in fib fibpair; do status=0; \
	    "$$reader" "$$op" 0 > /dev/full 2> "$$work/error" || status=$$?; \
	    test "$$status" -eq 2; test -s "$$work/error"; \
	done; \
	if (ulimit -v 16384) 2>/dev/null; then \
	    for op in fib fibpair; do status=0; \
	        (ulimit -v 16384; exec "$$reader" "$$op" 12000000) \
	            > "$$work/out" 2> "$$work/error" || status=$$?; \
	        test "$$status" -eq 2; test ! -s "$$work/out"; test -s "$$work/error"; \
	    done; \
	fi; \
	printf '%s\n' 'Nat.fastFib value regression passed (40 exact vectors, leading zeroes, invalid indices and output errors)'

test-fib-mathlib: $(BUILD_DIR)/mathlib-pairing
	sh fib-oracle.sh "$(LEAN)" "$(BUILD_DIR)/mathlib-pairing"
