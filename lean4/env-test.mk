.PHONY: test-core-env
test: test-core-env

$(runtime)/env-test: $(runtime)/env-test.o $(standalone)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^

test-core-env: $(runtime)/env-test
	@set -eu; \
	test -z "$$(nm -u "$<")"; \
	"$<"; \
	echo 'Closed Lean environments: 1,000 identity, scope, bounds and reference-count cycles passed'
