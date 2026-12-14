# The two parsers have their own token tables and name pools. Only prefix
# fully linked frontend groups, never the native ABI of the core archive.
.PHONY: lean-assembly test-lean-assembly
all: lean-assembly
lean-assembly: $(runtime)/lean
test: test-lean-assembly

$(runtime)/auto-main.o: lean/frontend/main.s lean/frontend/defs.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend --defsym CORE_CHECK=1 --defsym LEAN_COMMAND=1 -o "$@" "$<"

$(runtime)/prop-main.o: lean/frontend/main.s lean/frontend/defs.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I lean/frontend --defsym PROP_BUFFER=1 -o "$@" "$<"

# Let the frontend Makefile maintain its dependencies. Avoid a stale cached
# combination when the recursive make has rebuilt just one parser object.
$(runtime)/prop-bundle.o: $(runtime)/prop-main.o frontend
	$(LD) -r $(LDFLAGS) -o "$@.tmp" "$<" $(addprefix $(runtime)/frontend/,lexer.o parser.o types.o implicit.o prelude.o checker.o)
	$(OBJCOPY) --prefix-symbols=prop_ "$@.tmp" "$@"
	rm -f "$@.tmp"

$(runtime)/u64-bundle.o: $(runtime)/u64-main.o $(runtime)/u64-lexer.o $(runtime)/uint64-compiler.o
	$(LD) -r $(LDFLAGS) -o "$@.tmp" $^
	$(OBJCOPY) --prefix-symbols=u64_ "$@.tmp" "$@"
	rm -f "$@.tmp"

$(runtime)/lean: $(runtime)/lean-command.o $(runtime)/auto-main.o $(core_front)/lexer.o $(core_front)/core.o $(runtime)/prop-bundle.o $(runtime)/u64-bundle.o $(standalone)
	$(LD) -m elf_x86_64 -static --no-undefined $(LDFLAGS) -o "$@" $^

test-lean-assembly: $(runtime)/lean
	sh tests/frontend/check.sh "$<"
	sh tests/frontend/core.sh "$<"
	@set -eu; \
	test -z "$$(nm -u "$<")"; \
	if readelf -lW "$<" | grep -Eq 'INTERP|DYNAMIC'; then exit 1; fi; \
	"$<" --version | grep -F 'partial Lean 4.19.0 port'; \
	"$<" --help | grep -q -- '--compile-u64'; \
	printf '%s\n' '/- a leading comment -/ theorem fromPipe (p : Prop) (h : p) : p := h' | "$<" -; \
	"$<" tests/frontend/core/accept.lean; \
	rc=0; "$<" --unknown 2>/dev/null || rc=$$?; test "$$rc" = 2; \
	rc=0; "$<" --compile-u64x 2>/dev/null || rc=$$?; test "$$rc" = 2; \
	"$<" --compile-u64 < tests/uint64/modules/let-branch.lean > "$(runtime)/command-output.s"; \
	$(AS) --64 $(ASFLAGS) -o "$(runtime)/command-output.o" "$(runtime)/command-output.s"
