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
.equ REC_BYTES,80
.equ REC_LIMIT,128
.equ REC_ARITY,16
