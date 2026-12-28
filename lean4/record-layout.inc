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
.equ REC_REFLECT,88                   # optional checked BR_* pair with dependent field
.equ REC_POLY,96                      # optional verified IX_* projection family
.equ REC_BYTES,104
.equ REC_LIMIT,128
.equ REC_ARITY,16

# A family at a concrete (possibly rigid) level, or a nullary data type.
# IX_LEVEL is null only for monomorphic data. Lean level zero is tagged 1.
# The published types own the level and the regular environment owns the
# constant keys. The rule table borrows these objects until final cleanup.
.equ IX_VIEW,0
.equ IX_NAME,8
.equ IX_CONAME,16
.equ IX_LEVEL,24
.equ IX_TYPE,32
.equ IX_CTOR,40
.equ IX_INDICES,48                    # tagged Nat, zero for a witness family
.equ IX_PARAMS,56                     # tagged Nat, up to three parameters for records
.equ IX_RELNAME,64                    # checked external type in a field
.equ IX_REL,72                        # canonical constant at IX_LEVEL
.equ IX_DOMAIN,80                     # field type, open over the record parameters
.equ IX_LEVEL2,88                     # optional second concrete level
.equ IX_FORM,96                       # nonzero for records and polymorphic alternatives
.equ BX_PLIFT,1
.equ BX_ULIFT,2
.equ BX_PULIFT,3
.equ BX_PROD,4
.equ BX_PPROD,5
.equ BX_SIGMA,6                       # field 1 of dependent pairs has type B (z.0)
.equ BX_PSIGMA,7
.equ BX_SUBTYPE,8
.equ BX_DEFAULT,9                     # A : Sort u, field A
.equ BX_VALUE,10                      # A : Type u, field A
.equ BX_UNARY,11
.equ BX_BINARY,12
.equ BX_PREDICATE,13
.equ BX_RELATION,14
.equ BX_MEASURE,15                    # A -> checked monomorphic data
.equ BX_COMPARE,16                    # A -> A -> checked monomorphic data
.equ BX_CONTAINER,17                  # checked unary data family applied to A
.equ BX_HAS,18                        # B -> A -> Prop
.equ BX_TEST,19                       # A -> B -> Prop
.equ BX_ACT,20                        # A -> B -> B
.equ BX_POW,21                        # A -> B -> A
.equ BX_MAP,22                        # A -> B, Type parameters
.equ BX_MEMBER,23                     # as BX_HAS, annotated A
.equ BX_COE,24                        # A -> B, Sort parameters, annotated A
.equ BX_COE_OUT,25                    # as BX_COE, annotated B
.equ BX_MAP_SORT,26                   # A -> B, Sort parameters
.ifdef CACHE_V5
.equ BX_SORT_MEASURE,27               # A : Sort u, field A -> closed data
.equ BX_TAGGED,28                     # A : Type u, k : closed data, field A
.equ BX_HET,29                        # A, B, C : Type _, field A -> B -> C
.equ BX_HET_OUT,30                    # same, with an identity marker on C
.equ IX_LEVEL3,104                    # only BX_HET and BX_HET_OUT, disjoint from VX_*
.endif
.equ VX_OPTION,32
.equ VX_LIST,33
.equ VX_SUM,34
.equ VX_PSUM,35
.ifdef CACHE_V5
# V5 record extensions. Keep the older alternatives' numbers unchanged.
.equ BX_FROM_DATA,36                  # D -> A
.equ BX_RIGHT_DATA,37                 # A -> D -> A
.equ BX_LEFT_DATA,38                  # D -> A -> A
.endif
.equ IX_ALTNAME,104                   # second constructor for VX_* only
.equ IX_ALT,112
.equ IX_FIELDS,120                    # tagged constructor field count for records
.equ IX_BYTES,128
.equ IX_LIMIT,128
.equ J_FN,0
.equ J_FAMILY,8                       # IX_*, BR_* or nullary REC_* descriptor
.equ J_NAME,16
.equ J_LEVEL,24
.equ J_ARITY,32                       # 0 (no rule), or 3 through 7
.equ J_KIND,40                        # zero for reflexive and nullary families
.equ J_SUM,1
.equ J_WITNESS,2
.equ J_REFLECT,3
.equ J_NULLARY,4                      # data, distinct from singleton propositions
.equ J_CLASS,5                        # single proof field, independent motive level
.equ J_PRODUCT,6                      # one or two independent data fields
.equ J_VARIANT,7                      # two alternatives with one or two levels
.equ J_BYTES,48
.equ J_LIMIT,128

# Families with disjoint constructors. The serialized keys and rebuilt constants
# occupy parallel groups. A third constructor is exclusive to enumerations.
.equ BR_VIEW,0
.equ BR_NAME,8
.equ BR_LEFT_NAME,16
.equ BR_RIGHT_NAME,24
.equ BR_THIRD_NAME,32
.equ BR_TYPE,40
.equ BR_LEFT,48
.equ BR_RIGHT,56
.equ BR_THIRD,64
.equ BR_PARAMS,72                     # tagged count, 0 through 2 parameters
.equ BR_DATA_NAME,80                  # external constants, bound only after checking
.equ BR_PRED_NAME,88
.equ BR_DATA,96
.equ BR_PRED,104
.equ BR_RECURSIVE,112                 # Peano data or indexed proofs over it
.equ BR_SHAPE,120                     # zero for earlier two-way and decision rules
.equ BR_ENUM,1                        # three nullary constructors
.equ BR_PAYLOAD,2                     # two constructors, one common external field
.equ BR_ORDER,3                       # fixed first parameter, varying Peano index
.equ BR_BOUND,4                       # n : D, fields x : D and proof of F x n
.equ BR_BYTES,128
.equ BR_LIMIT,128
