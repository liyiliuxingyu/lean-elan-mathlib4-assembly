# SPDX-License-Identifier: Apache-2.0
# Private to the opt-in telescope checker. Entries follow the older record
# table so no old schema, projection or recursor lookup can select one.
.equ ST_TABLE,8+REC_LIMIT*REC_BYTES
.equ ST_CAP,128
.equ ST_MAX_P,8
.equ ST_MAX_F,16
.equ ST_MAX_U,8
.equ ST_DIM,ST_MAX_P+ST_MAX_F
.equ ST_TYPE,0
.equ ST_CTOR,8
.equ ST_SIGNATURE,16                 # borrowed constructor Pi type
.equ ST_KEY,24                       # first published family instance
.equ ST_VIEW,32
.equ ST_NAME,40
.equ ST_CNAME,48
.equ ST_PARAMS,56
.equ ST_FIELDS,64
.equ ST_ARITY,72
.equ ST_ARGS,80                      # retained universe arguments
.equ ST_SIZE,ST_ARGS+8*ST_MAX_U

# Only the first ST_SIZE bytes may escape the private validation frame.
.equ ST_WANT,ST_SIZE
.equ ST_PREV,ST_WANT+8
.equ ST_NUM,ST_PREV+8
.equ ST_RLEVEL,ST_NUM+8
.equ ST_RAW,ST_RLEVEL+8
.equ ST_SORT,ST_RAW+8*ST_DIM
.equ ST_LIVE,ST_SORT+8
.equ ST_DOM,ST_LIVE+8
.equ ST_FRAME,ST_DOM+8*ST_DIM
.if (ST_FRAME & 15) || (ST_SIZE & 7)
.error "structure layout is misaligned"
.endif
