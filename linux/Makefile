# SPDX-License-Identifier: Apache-2.0
# Keep all path and BUILD_DIR semantics relative to the repository root.
targets := $(if $(MAKECMDGOALS),$(sort $(MAKECMDGOALS)),all)
.PHONY: $(targets) platform-dispatch
$(targets): platform-dispatch
	@:
platform-dispatch:
	+$(MAKE) -C .. $(MAKECMDGOALS)
