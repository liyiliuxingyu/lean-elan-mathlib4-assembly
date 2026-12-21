# SPDX-License-Identifier: Apache-2.0
# Private environment shared by the standalone core and cache reifier.
# Header is a qword count followed by records. Keys are canonical Expr.const
# objects owned by the ordinary, prevalidated constant environment.
.equ REC_TYPE,0
.equ REC_CTOR,8
.equ REC_PARAMS,16
.equ REC_FIELDS,24
.equ REC_MAP,32                       # reverse parameter ordinal per field
.equ REC_VIEW,48                      # module-local cache identity only
.equ REC_NAME,56
.equ REC_CTOR_NAME,64
.equ REC_ARROW,72                     # domain reverse ordinal + 1, zero for a parameter
.equ REC_BYTES,96
.equ REC_LIMIT,128
.equ REC_ARITY,16

# One indexed reflexivity family at a concrete (possibly rigid) level.
# The published types own the level and the regular environment owns the
# constant keys. The rule table borrows these objects until final cleanup.
.equ IX_VIEW,0
.equ IX_NAME,8
.equ IX_CONAME,16
.equ IX_LEVEL,24
.equ IX_TYPE,32
.equ IX_CTOR,40
.equ IX_BYTES,48
.equ IX_LIMIT,128
.equ J_FN,0
.equ J_FAMILY,8
.equ J_NAME,16
.equ J_LEVEL,24
.equ J_BYTES,32
.equ J_LIMIT,128
