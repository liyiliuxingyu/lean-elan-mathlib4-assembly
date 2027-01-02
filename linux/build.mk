BUILD_DIR ?= build
LEAN ?= lean
output := $(abspath $(BUILD_DIR))
runtime := $(output)/lean4
elan_out := $(output)/elan
mathlib_out := $(output)/mathlib4
runtime_objects := $(runtime)/nat-compare.o $(runtime)/name-basic.o $(runtime)/hash.o $(runtime)/utf8.o \
	$(runtime)/utf8-extra.o $(runtime)/utf8-libcxx.o $(runtime)/kernel-data.o $(runtime)/expr-data.o $(runtime)/expr-app.o $(runtime)/expr-shift.o $(runtime)/expr-replace.o $(runtime)/expr-beta.o $(runtime)/expr-shape.o $(runtime)/expr-recognize.o $(runtime)/expr-head-beta.o $(runtime)/expr-binders.o $(runtime)/level-traverse.o $(runtime)/level-compare.o
runtime_objects += $(runtime)/mix-hash.o $(runtime)/expr-construct.o $(runtime)/level-construct.o $(runtime)/array-core.o
# Standalone ownership is all-or-nothing. Do not put the Linux allocator or
# its private Nat limb storage into the interposable ABI archive.
standalone_objects := $(runtime)/core-check.o $(filter-out $(runtime)/utf8-libcxx.o,$(runtime_objects)) \
	$(runtime)/standalone-memory.o $(runtime)/nat-arith.o $(runtime)/closure.o $(runtime)/string-core.o
standalone := $(runtime)/liblean-asm-standalone.a
runtime_tests := $(runtime)/hash-test $(runtime)/utf8-test $(runtime)/utf8-extra-test $(runtime)/kernel-data-test

.DELETE_ON_ERROR:
.PHONY: all elan mathlib4 test test-lean
all: $(runtime)/liblean-asm-runtime.a $(standalone) elan mathlib4

.PHONY: test-exported
all: $(runtime)/lean-math-check $(runtime)/lean-object $(runtime)/lean-assemble $(runtime)/lean-pack
test: test-exported test-linux-object test-linux-assembler test-linux-pack
.PHONY: test-linux-object test-linux-assembler test-linux-pack
test-linux-object: $(runtime)/lean-object
	python3 -B tests/export/linux_object_check.py "$<"
test-linux-assembler: $(runtime)/lean-assemble $(runtime)/lean-object
	python3 -B tests/export/linux_assembler_check.py "$<" "$(runtime)/lean-object"
	python3 -B tests/export/elf_listing_check.py "$(runtime)/lean-object" "$<"
	python3 -B tests/export/image_check.py "$(runtime)/lean-object" "$<"
test-linux-pack: $(runtime)/lean-pack
	python3 -B tests/export/pack_check.py "$<"
test-exported: $(runtime)/lean-math-check
	"$<"

$(runtime)/lean-object.o: linux/lean-object.s linux/recover-elf.inc linux/recover-symbols.inc \
    linux/recover-sections.inc linux/listing.inc lean4/listing-x64.inc \
    lean4/recover-text.inc lean4/recover-x64.inc lean4/amd64-decode.inc lean4/amd64-decode-ext.inc \
    lean4/amd64-encode.inc lean4/amd64-forms.inc lean4/amd64-literals.inc lean4/amd64-x87.inc \
    lean4/amd64-extended.inc lean4/amd64-evex.inc lean4/amd64-encode-ext.inc lean4/amd64-render.inc lean4/image-dump.inc \
    lean4/image-common.inc lean4/image-inline.inc lean4/image-layout.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-object: $(runtime)/lean-object.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) -o "$@" $^

$(runtime)/lean-assemble.o: linux/lean-assemble.s linux/elf-assemble.inc linux/elf-directives.inc \
    linux/elf-fixups.inc linux/elf-layout.inc lean4/amd64-forms.inc lean4/amd64-literals.inc lean4/amd64-x87.inc \
    lean4/amd64-extended.inc lean4/amd64-evex.inc lean4/amd64-encode-ext.inc lean4/amd64-encode.inc \
    lean4/asm-names.inc lean4/asm-strings.inc lean4/image-build.inc lean4/image-common.inc \
    lean4/image-inline.inc lean4/image-layout.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-assemble: $(runtime)/lean-assemble.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) -o "$@" $^

$(runtime)/lean-pack.o: linux/lean-pack.s linux/elf-assemble.inc linux/elf-directives.inc \
    linux/elf-fixups.inc linux/elf-layout.inc lean4/amd64-forms.inc lean4/amd64-literals.inc lean4/amd64-x87.inc \
    lean4/amd64-extended.inc lean4/amd64-evex.inc lean4/amd64-encode-ext.inc lean4/amd64-encode.inc \
    lean4/asm-names.inc lean4/asm-strings.inc lean4/pack-modules.inc lean4/pack-index.inc \
    lean4/pack-catalog.inc lean4/pack-manifest.inc lean4/image-build.inc lean4/image-common.inc \
    lean4/image-inline.inc lean4/image-layout.inc lean4/pack-images.inc lean4/pack-profiles.inc \
    lean4/pack-elan.inc lean4/pack-coff-index.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/pack-sha256.o: mathlib4/sha256.s | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-pack: $(runtime)/lean-pack.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) -o "$@" $^

$(runtime)/lean-math.o: linux/lean-math.s | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/export-leaf.o: tests/export/leaf.s | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-math-check: $(runtime)/export-leaf.o $(runtime)/lean-math.o
	$(LD) -m elf_x86_64 -static --no-undefined -e export_entry $(LDFLAGS) -o "$@" $^

$(runtime):
	mkdir -p "$@"

$(runtime)/%.o: lean4/%.s | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"

$(runtime)/liblean-asm-runtime.a: $(runtime_objects)
$(standalone): $(standalone_objects)
$(standalone) $(runtime)/liblean-asm-runtime.a: Makefile linux/build.mk
	rm -f "$@.tmp"
	$(AR) rcs "$@.tmp" $(filter %.o,$^)
	mv "$@.tmp" "$@"

$(runtime)/hash-test: $(runtime)/hash-test.o $(runtime)/hash.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

$(runtime)/utf8-test: $(runtime)/utf8-test.o $(runtime)/utf8.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

$(runtime)/utf8-extra-test: $(runtime)/utf8-extra-test.o $(runtime)/utf8-extra.o $(runtime)/utf8.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

$(runtime)/kernel-data-test: $(runtime)/kernel-data-test.o $(runtime)/kernel-data.o
	$(LD) -m elf_x86_64 $(LDFLAGS) -o "$@" $^

elan:
	$(MAKE) -C elan BUILD_DIR="$(elan_out)" all

mathlib4:
	$(MAKE) -C mathlib4 BUILD_DIR="$(mathlib_out)" all

test: all $(runtime_tests)
	"$(runtime)/hash-test"
	"$(runtime)/utf8-test"
	"$(runtime)/utf8-extra-test"
	"$(runtime)/kernel-data-test"
	$(MAKE) -C elan BUILD_DIR="$(elan_out)" test
	$(MAKE) -C mathlib4 BUILD_DIR="$(mathlib_out)" test

test-lean: mathlib4
	$(MAKE) -C mathlib4 BUILD_DIR="$(mathlib_out)" LEAN="$(LEAN)" test-lean

include lean4/oracle.mk

.PHONY: test-upstream
test-upstream: test-lean test-kernel-oracle

include lean4/expr-app.mk

include lean4/expr-shift.mk
include lean4/expr-instantiate.mk

include lean4/expr-shape.mk

include lean4/expr-recognize.mk

include lean4/expr-binders.mk
include lean4/expr-head-beta.mk
include lean4/expr-data.mk

include lean4/level-traverse.mk
include lean4/level-compare.mk

include lean4/name-basic.mk
include lean4/nat-compare.mk
include lean4/uint64-compiler.mk

.PHONY: test-c-extern
test-c-extern: c-extern
	@test -n "$(EXTERN_DIR)" -a -n "$(EXTERN_OUT)" || { echo 'Set EXTERN_DIR and EXTERN_OUT' >&2; exit 2; }
	python3 -B tests/uint64/scalar/check_extern.py "$(runtime)/lean-c-extern" --ir "$(EXTERN_DIR)" --out "$(EXTERN_OUT)"

.PHONY: c-leaf leaf-fields
c-leaf: $(runtime)/lean-c-leaf
$(runtime)/leaf.o: lean4/lean-c-leaf.s lean4/leaf-parse.inc lean4/leaf-instructions.inc lean4/leaf-object.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-c-leaf: $(runtime)/leaf.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^
leaf-fields: c-leaf fieldview elf-link
	mkdir "$(runtime)/leaf-check"
	$(runtime)/lean-fieldview dump "$(runtime)/leaf.o" "$(runtime)/leaf-check/Leaf.s"
	$(runtime)/lean-fieldview build "$(runtime)/leaf-check/Leaf.s" "$(runtime)/leaf-check/Again.o"
	cmp "$(runtime)/leaf.o" "$(runtime)/leaf-check/Again.o"
	$(runtime)/lean-link-elf --expect "$$(sha256sum "$(runtime)/lean-c-leaf" | cut -c1-64)" _start "$(runtime)/leaf-check/Linked" "$(runtime)/leaf-check/Again.o"
	cmp "$(runtime)/lean-c-leaf" "$(runtime)/leaf-check/Linked"

.PHONY: c-call call-fields
c-call: $(runtime)/lean-c-call
$(runtime)/call.o: lean4/lean-c-call.s lean4/call-parse.inc lean4/call-instructions.inc lean4/call-object.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-c-call: $(runtime)/call.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^
call-fields: c-call fieldview elf-link
	mkdir "$(runtime)/call-check"
	$(runtime)/lean-fieldview dump "$(runtime)/call.o" "$(runtime)/call-check/Call.s"
	$(runtime)/lean-fieldview build "$(runtime)/call-check/Call.s" "$(runtime)/call-check/Again.o"
	cmp "$(runtime)/call.o" "$(runtime)/call-check/Again.o"
	$(runtime)/lean-link-elf --expect "$$(sha256sum "$(runtime)/lean-c-call" | cut -c1-64)" _start "$(runtime)/call-check/Linked" "$(runtime)/call-check/Again.o"
	cmp "$(runtime)/lean-c-call" "$(runtime)/call-check/Linked"

.PHONY: c-make make-fields
c-make: $(runtime)/lean-c-make
$(runtime)/make.o: lean4/lean-c-make.s lean4/make-parse.inc lean4/make-code.inc lean4/c-driver.inc lean4/c-syntax.inc lean4/c-patterns.inc lean4/c-native.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-c-make: $(runtime)/make.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^
make-fields: c-make fieldview elf-link
	mkdir "$(runtime)/make-check"
	$(runtime)/lean-fieldview dump "$(runtime)/make.o" "$(runtime)/make-check/Make.s"
	$(runtime)/lean-fieldview build "$(runtime)/make-check/Make.s" "$(runtime)/make-check/Again.o"
	cmp "$(runtime)/make.o" "$(runtime)/make-check/Again.o"
	$(runtime)/lean-link-elf --expect "$$(sha256sum "$(runtime)/lean-c-make" | cut -c1-64)" _start "$(runtime)/make-check/Linked" "$(runtime)/make-check/Again.o"
	cmp "$(runtime)/lean-c-make" "$(runtime)/make-check/Linked"

.PHONY: c-init init-fields
c-init: $(runtime)/lean-c-init
$(runtime)/c-init.o: lean4/lean-c-init.s lean4/init-parse.inc lean4/init-code.inc lean4/init-symbols.inc lean4/c-driver.inc lean4/init-object.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-c-init: $(runtime)/c-init.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^
init-fields: c-init fieldview elf-link
	mkdir "$(runtime)/init-check"
	$(runtime)/lean-fieldview dump "$(runtime)/c-init.o" "$(runtime)/init-check/Init.s"
	$(runtime)/lean-fieldview build "$(runtime)/init-check/Init.s" "$(runtime)/init-check/Again.o"
	cmp "$(runtime)/c-init.o" "$(runtime)/init-check/Again.o"
	$(runtime)/lean-link-elf --expect "$$(sha256sum "$(runtime)/lean-c-init" | cut -c1-64)" _start "$(runtime)/init-check/Linked" "$(runtime)/init-check/Again.o"
	cmp "$(runtime)/lean-c-init" "$(runtime)/init-check/Linked"

.PHONY: c-mix mix-fields
c-mix: $(runtime)/lean-c-mix
$(runtime)/mix.o: lean4/lean-c-mix.s lean4/mix-parse.inc lean4/mix-code.inc lean4/c-driver.inc lean4/c-syntax.inc lean4/call-instructions.inc lean4/call-object.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-c-mix: $(runtime)/mix.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^
mix-fields: c-mix fieldview elf-link
	mkdir "$(runtime)/mix-check"
	$(runtime)/lean-fieldview dump "$(runtime)/mix.o" "$(runtime)/mix-check/Mix.s"
	$(runtime)/lean-fieldview build "$(runtime)/mix-check/Mix.s" "$(runtime)/mix-check/Again.o"
	cmp "$(runtime)/mix.o" "$(runtime)/mix-check/Again.o"
	$(runtime)/lean-link-elf --expect "$$(sha256sum "$(runtime)/lean-c-mix" | cut -c1-64)" _start "$(runtime)/mix-check/Linked" "$(runtime)/mix-check/Again.o"
	cmp "$(runtime)/lean-c-mix" "$(runtime)/mix-check/Linked"

.PHONY: c-apply apply-fields
c-apply: $(runtime)/lean-c-apply
$(runtime)/apply.o: lean4/lean-c-apply.s lean4/apply-parse.inc lean4/apply-code.inc lean4/apply-object.inc lean4/c-driver.inc lean4/c-syntax.inc lean4/call-instructions.inc lean4/call-object.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-c-apply: $(runtime)/apply.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^
apply-fields: c-apply fieldview elf-link
	mkdir "$(runtime)/apply-check"
	$(runtime)/lean-fieldview dump "$(runtime)/apply.o" "$(runtime)/apply-check/Apply.s"
	$(runtime)/lean-fieldview build "$(runtime)/apply-check/Apply.s" "$(runtime)/apply-check/Again.o"
	cmp "$(runtime)/apply.o" "$(runtime)/apply-check/Again.o"
	$(runtime)/lean-link-elf --expect "$$(sha256sum "$(runtime)/lean-c-apply" | cut -c1-64)" _start "$(runtime)/apply-check/Linked" "$(runtime)/apply-check/Again.o"
	cmp "$(runtime)/lean-c-apply" "$(runtime)/apply-check/Linked"

.PHONY: c-extern
c-extern: $(runtime)/lean-c-extern
$(runtime)/c-extern.o: lean4/lean-c-extern.s lean4/c-extern-layout.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-c-extern: $(runtime)/c-extern.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^

.PHONY: fixed test-fixed
fixed: $(runtime)/lean-fixed

test-fixed: $(runtime)/lean-fixed
	python3 -B tests/export/fixed_check.py "$<"
fixed_parts := $(wildcard lean4/pack-*.inc lean4/image-*.inc lean4/amd64-*.inc)
$(runtime)/fixed.o: linux/lean-pack.s $(fixed_parts) | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym PACK_FIXED=1 -o "$@" "$<"
$(runtime)/lean-fixed: $(runtime)/fixed.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^

.PHONY: elf-link elf-inputs elf-kit test-elf-link
elf-inputs: all edges axioms span scalar-images scalar-link elf-link \
            c-u64 c-scalar c-flow c-tags c-ctz c-chars c-closed c-pair
elf-kit: elf-inputs
	test -n "$(ELF_OUT)" || { echo 'Set ELF_OUT to a new output directory' >&2; exit 2; }
	python3 -B linux/elf_build.py --build "$(output)" --out "$(ELF_OUT)"
test-elf-link: elf-kit
	python3 -B tests/elf/check.py "$(runtime)/lean-link-elf"
	sh "$(ELF_OUT)/Linux.sh"

elf-link: $(runtime)/lean-link-elf
elf_link_parts := $(addprefix linux/elf-link-,input.inc group.inc archive.inc library.inc merge.inc frame.inc symbols.inc layout.inc relocs.inc output.inc)
$(runtime)/link-elf.o: linux/lean-link-elf.s $(elf_link_parts) | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-link-elf: $(runtime)/link-elf.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^

.PHONY: reloc test-reloc
reloc: $(runtime)/lean-reloc
test-reloc: reloc
	python3 -B tests/reloc/check.py "$(runtime)/lean-reloc"
reloc_parts := lean4/reloc-records.inc linux/pie-io.inc $(wildcard lean4/amd64-*.inc lean4/image-*.inc)
$(runtime)/reloc.o: linux/lean-reloc.s $(reloc_parts) | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-reloc: $(runtime)/reloc.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^

.PHONY: slice test-slice
test-slice: $(runtime)/lean-slice
	python3 -B tests/slice/check.py "$<"
slice: $(runtime)/lean-slice
slice_parts := lean4/function-range.inc lean4/image-layout.inc linux/pie-io.inc $(wildcard lean4/amd64-*.inc)
$(runtime)/slice.o: linux/lean-slice.s $(slice_parts) | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-slice: $(runtime)/slice.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $<

.PHONY: pie-link test-pie
test-pie: pie-link fixed scalar-images
	python3 -B tests/pie/check.py --linker "$(runtime)/lean-link-pie" \
		--assembler "$(runtime)/lean-assemble-scalar" --builder "$(runtime)/lean-fixed" \
		$(if $(PIE_KIT),--kit "$(PIE_KIT)",)
pie-link: $(runtime)/lean-link-pie
pie_parts := $(addprefix linux/pie-,input.inc io.inc rela.inc)
$(runtime)/link-pie.o: linux/lean-link-pie.s $(pie_parts) | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-link-pie: $(runtime)/link-pie.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^

.PHONY: edges
edges: $(runtime)/lean-edges
edges_inputs := $(addprefix lean4/edges-,imports.inc direct.inc collect.inc write.inc)
edges_reader := $(addprefix mathlib4/v5_,versions.inc regions.inc records.inc stream.inc expr.inc)
$(runtime)/edges.o: lean4/lean-edges.s $(edges_inputs) $(edges_reader) mathlib4/catalog_layout.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -I mathlib4 -o "$@" "$<"
$(runtime)/lean-edges: $(runtime)/edges.o $(runtime)/v5-catalog_memory.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^

.PHONY: axioms
axioms: $(runtime)/lean-axioms
$(runtime)/axioms.o: lean4/lean-axioms.s lean4/axioms-graph.inc lean4/axioms-query.inc lean4/axioms-io.inc lean4/axioms-routes.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-axioms: $(runtime)/axioms.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^

.PHONY: span
span: $(runtime)/lean-span
$(runtime)/span.o: lean4/lean-span.s lean4/span-coff.inc lean4/span-elf.inc lean4/span-output.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-span: $(runtime)/span.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^

.PHONY: frontend test-frontend test-frontend-oracle test-assembly-toolchain
all: frontend
test: test-frontend
test-upstream: test-frontend-oracle

frontend:
	$(MAKE) -C lean/frontend BUILD_DIR="$(output)/lean4/frontend" all

test-frontend: frontend
	$(MAKE) -C lean/frontend BUILD_DIR="$(output)/lean4/frontend" test

test-frontend-oracle: frontend
	$(MAKE) -C lean/frontend BUILD_DIR="$(output)/lean4/frontend" LEAN="$(LEAN)" test-upstream

test: test-assembly-toolchain
test-assembly-toolchain: elan frontend
	sh tests/frontend/assembly-toolchain.sh "$(elan_out)/elan" "$(output)/lean4/frontend/lean-check"

.PHONY: test-installed-assembly-toolchain
test: test-installed-assembly-toolchain
test-installed-assembly-toolchain: elan frontend $(runtime)/lean-u64-compile $(runtime)/lean
	sh tests/frontend/installed-toolchain.sh "$(elan_out)/elan" "$(output)/lean4/frontend/lean-check" "$(runtime)/lean-u64-compile" "$(runtime)/lean"

include lean4/core-check.mk
include lean4/env-test.mk
include lean4/standalone-memory.mk
include lean4/closure.mk
include lean4/string-core.mk
include lean4/array-core.mk
include lean4/nat-arith.mk
include lean4/level-construct.mk

include lean/frontend/core.mk

include lean4/lean-command.mk

include lean4/cache-check.mk

.PHONY: package
package: all
	sh linux/package.sh "$(output)"

.PHONY: repack test-repack
repack: $(runtime)/lean-repack
test-repack: repack reloc
	python3 -B tests/export/repack_check.py "$(runtime)/lean-repack" "$(runtime)/lean-reloc"
$(runtime)/repack.o: linux/lean-pack.s $(fixed_parts) lean4/reloc-records.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym PACK_FIXED=1 --defsym RELOC_TEXT=1 -o "$@" "$<"
$(runtime)/lean-repack: $(runtime)/repack.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^

.PHONY: reloc-z test-reloc-z
reloc-z: $(runtime)/lean-reloc-z
test-reloc-z: reloc-z
	python3 -B tests/reloc/check.py "$(runtime)/lean-reloc-z"
	python3 -B tests/reloc/compressed.py "$(runtime)/lean-reloc-z"
$(runtime)/reloc-z.o: linux/lean-reloc.s $(reloc_parts) lean4/elf-compressed.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym RELOC_Z=1 -o "$@" "$<"
$(runtime)/reloc-inflate.o: elan/inflate.s | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-reloc-z: $(runtime)/reloc-z.o $(runtime)/reloc-inflate.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^

.PHONY: library
library: $(runtime)/lean-library
$(runtime)/library.o: linux/lean-reloc.s $(reloc_parts) lean4/library-command.inc windows/link-inputs.s | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym RELOC_LIBRARY=1 -o "$@" "$<"
$(runtime)/lean-library: $(runtime)/library.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^
.PHONY: test-library
test-library: library
	python3 -B tests/libraries/check_library.py "$(runtime)/lean-library"

.PHONY: symbol
symbol: $(runtime)/lean-symbol
$(runtime)/symbol.o: linux/lean-reloc.s $(reloc_parts) lean4/elf-compressed.inc lean4/symbol-records.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym RELOC_Z=1 --defsym SYMBOL_TEXT=1 -o "$@" "$<"
$(runtime)/lean-symbol: $(runtime)/symbol.o $(runtime)/reloc-inflate.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^
.PHONY: test-symbol
test-symbol: symbol
	python3 -B tests/symbols/check_symbols.py "$(runtime)/lean-symbol"

.PHONY: table
table: $(runtime)/lean-table
$(runtime)/table.o: linux/lean-reloc.s $(reloc_parts) lean4/elf-compressed.inc lean4/symbol-records.inc lean4/table-records.inc lean4/table-stream.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym RELOC_Z=1 --defsym SYMBOL_TEXT=1 --defsym TABLE_TEXT=1 -o "$@" "$<"
$(runtime)/lean-table: $(runtime)/table.o $(runtime)/reloc-inflate.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^
.PHONY: test-table
test-table: table
	python3 -B tests/tables/check_tables.py "$(runtime)/lean-table"

.PHONY: fields test-fields
fields: $(runtime)/lean-fields
$(runtime)/fields.o: linux/lean-reloc.s $(reloc_parts) lean4/elf-compressed.inc lean4/symbol-records.inc lean4/table-records.inc lean4/table-stream.inc lean4/payload-records.inc lean4/payload-rows.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym RELOC_Z=1 --defsym SYMBOL_TEXT=1 --defsym TABLE_TEXT=1 --defsym PAYLOAD_TEXT=1 -o "$@" "$<"
$(runtime)/lean-fields: $(runtime)/fields.o $(runtime)/reloc-inflate.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^
test-fields: fields
	python3 -B tests/payload/check_fields.py "$(runtime)/lean-fields"

field_parts := lean4/symbol-records.inc lean4/table-records.inc lean4/payload-records.inc lean4/payload-rows.inc
.PHONY: fieldpack fieldlib field-link
fieldpack: $(runtime)/lean-fieldpack
fieldlib: $(runtime)/lean-fieldlib
field-link: fieldpack fieldlib
$(runtime)/fieldpack.o: linux/lean-pack.s $(fixed_parts) lean4/reloc-records.inc $(field_parts) | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym PACK_FIXED=1 --defsym RELOC_TEXT=1 --defsym PAYLOAD_TEXT=1 -o "$@" "$<"
$(runtime)/lean-fieldpack: $(runtime)/fieldpack.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^
$(runtime)/fieldlib.o: linux/lean-reloc.s $(reloc_parts) $(field_parts) lean4/elf-compressed.inc lean4/table-stream.inc lean4/library-command.inc windows/link-inputs.s | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym RELOC_LIBRARY=1 --defsym RELOC_Z=1 --defsym SYMBOL_TEXT=1 --defsym TABLE_TEXT=1 --defsym PAYLOAD_TEXT=1 -o "$@" "$<"
$(runtime)/lean-fieldlib: $(runtime)/fieldlib.o $(runtime)/reloc-inflate.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^
.PHONY: test-field-link
test-field-link: field-link
	python3 -B tests/fieldlink/check_link.py "$(runtime)/lean-fieldpack" "$(runtime)/lean-fieldlib"

.PHONY: fieldview test-fieldview
fieldview: $(runtime)/lean-fieldview
$(runtime)/fieldview.o: linux/lean-reloc.s $(reloc_parts) lean4/elf-compressed.inc lean4/symbol-records.inc lean4/table-records.inc lean4/table-stream.inc lean4/field-view.inc lean4/payload-records.inc lean4/payload-rows.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym RELOC_Z=1 --defsym SYMBOL_TEXT=1 --defsym TABLE_TEXT=1 --defsym PAYLOAD_TEXT=1 --defsym FIELD_VIEW=1 -o "$@" "$<"
$(runtime)/lean-fieldview: $(runtime)/fieldview.o $(runtime)/reloc-inflate.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^
.PHONY: front-fieldview
front-fieldview: $(runtime)/front/lean-fieldview
$(runtime)/front-view.o: linux/lean-reloc.s $(reloc_parts) lean4/elf-compressed.inc lean4/symbol-records.inc lean4/table-records.inc lean4/table-stream.inc lean4/field-view.inc lean4/payload-records.inc lean4/payload-rows.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym RELOC_Z=1 --defsym SYMBOL_TEXT=1 --defsym TABLE_TEXT=1 --defsym PAYLOAD_TEXT=1 --defsym FIELD_VIEW=1 --defsym FRONT_ELF=1 -o "$@" "$<"
$(runtime)/front/lean-fieldview: $(runtime)/front-view.o $(runtime)/reloc-inflate.o $(runtime)/pack-sha256.o
	mkdir -p "$(@D)"
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^
test-fieldview: fieldview
	python3 -B tests/fieldview/check_view.py "$(runtime)/lean-fieldview"

.PHONY: gui-tools
gui-tools: $(runtime)/lean-dialog $(runtime)/lean-gui-link
$(runtime)/dialog-tool.o: windows/lean-dialog.s windows/dialog-tree.inc windows/dialog-parse.inc linux/pie-io.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-dialog: $(runtime)/dialog-tool.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^
$(runtime)/gui-link.o: windows/lean-link.s windows/link-input.inc windows/link-symbols.inc \
        windows/link-layout.inc windows/link-fixups.inc windows/link-resources.inc windows/dialog-tree.inc \
        linux/pe-host.inc linux/pie-io.inc | $(runtime)
	$(AS) --64 --defsym FIELD_LINK=1 --defsym GUI_LINK=1 --defsym PE_HOST_LINUX=1 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-gui-link: $(runtime)/gui-link.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^

.PHONY: test-gui-tools gui-fields
test-gui-tools: gui-tools fieldview
	python3 -B tests/gui/check_resources.py "$(runtime)/lean-dialog" "$(runtime)/lean-gui-link" "$(runtime)/lean-fieldview"
gui-fields: gui-tools fieldview
	mkdir "$(runtime)/gui-fields"
	$(runtime)/lean-fieldview dump "$(runtime)/gui-link.o" "$(runtime)/gui-fields/gui-link.s"
	$(runtime)/lean-fieldview dump "$(runtime)/dialog-tool.o" "$(runtime)/gui-fields/dialog-tool.s"

.PHONY: elan-elf
elan-elf: $(runtime)/lean-elan-view $(runtime)/lean-elfar $(runtime)/lean-link-elan
$(runtime)/elan-view.o: linux/lean-reloc.s $(reloc_parts) lean4/elf-compressed.inc lean4/symbol-records.inc lean4/table-records.inc lean4/table-stream.inc lean4/field-view.inc lean4/payload-records.inc lean4/payload-rows.inc lean4/amd64-elan.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) --defsym RELOC_Z=1 --defsym SYMBOL_TEXT=1 --defsym TABLE_TEXT=1 --defsym PAYLOAD_TEXT=1 --defsym FIELD_VIEW=1 --defsym ELAN_TEXT=1 -o "$@" "$<"
$(runtime)/lean-elan-view: $(runtime)/elan-view.o $(runtime)/reloc-inflate.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^

$(runtime)/elfar.o: linux/lean-elfar.s linux/pie-io.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-elfar: $(runtime)/elfar.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^

$(runtime)/elan-link.o: linux/lean-link-elan.s linux/elan-rela.inc linux/elan-dynamic.inc linux/pie-io.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-link-elan: $(runtime)/elan-link.o $(runtime)/pack-sha256.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start $(LDFLAGS) --build-id=none -s -o "$@" $^

.PHONY: test-elan-elf
test-elan-elf: elan-elf
	python3 -B tests/elanelf/check.py "$(runtime)/lean-elan-view" "$(runtime)/lean-elfar" "$(runtime)/lean-link-elan"

.PHONY: proof-scan
proof-scan: $(runtime)/lean-proof-scan
$(runtime)/proof-scan.o: lean4/lean-proof-scan.s lean4/proof-scan.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-proof-scan: $(runtime)/proof-scan.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^

.PHONY: c-global global-fields
c-global: $(runtime)/lean-c-global
$(runtime)/global.o: lean4/lean-c-global.s lean4/global-parse.inc lean4/global-code.inc lean4/global-object.inc lean4/c-driver.inc lean4/c-syntax.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-c-global: $(runtime)/global.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^
global-fields: c-global fieldview elf-link
	mkdir "$(runtime)/global-check"
	$(runtime)/lean-fieldview dump "$(runtime)/global.o" "$(runtime)/global-check/Global.s"
	$(runtime)/lean-fieldview build "$(runtime)/global-check/Global.s" "$(runtime)/global-check/Again.o"
	cmp "$(runtime)/global.o" "$(runtime)/global-check/Again.o"
	$(runtime)/lean-link-elf --expect "$$(sha256sum "$(runtime)/lean-c-global" | cut -c1-64)" _start "$(runtime)/global-check/Linked" "$(runtime)/global-check/Again.o"
	cmp "$(runtime)/lean-c-global" "$(runtime)/global-check/Linked"

.PHONY: c-body body-fields
c-body: $(runtime)/lean-c-body
$(runtime)/body.o: lean4/lean-c-body.s lean4/body-parse.inc lean4/body-ops.inc lean4/body-emit.inc lean4/body-read.inc lean4/body-object.inc lean4/c-driver.inc lean4/c-syntax.inc | $(runtime)
	$(AS) --64 $(ASFLAGS) -o "$@" "$<"
$(runtime)/lean-c-body: $(runtime)/body.o
	$(LD) -m elf_x86_64 -static --no-undefined -e _start --build-id=none -s $(LDFLAGS) -o "$@" $^
body-fields: c-body fieldview elf-link
	mkdir "$(runtime)/body-check"
	$(runtime)/lean-fieldview dump "$(runtime)/body.o" "$(runtime)/body-check/Body.s"
	$(runtime)/lean-fieldview build "$(runtime)/body-check/Body.s" "$(runtime)/body-check/Again.o"
	cmp "$(runtime)/body.o" "$(runtime)/body-check/Again.o"
	$(runtime)/lean-link-elf --expect "$$(sha256sum "$(runtime)/lean-c-body" | cut -c1-64)" _start "$(runtime)/body-check/Linked" "$(runtime)/body-check/Again.o"
	cmp "$(runtime)/lean-c-body" "$(runtime)/body-check/Linked"
