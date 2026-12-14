# SPDX-License-Identifier: Apache-2.0
"""Shared de Bruijn terms, expectations and cases with one deliberate error."""
from itertools import product


def s(n):
    return f"S{n}"


def b(n):
    return f"B{n}"


def app(f, x):
    return f"A {f} {x}"


def lam(t, body, info=0):
    return f"L{info} {t} {body}"


def pi(t, body, info=0):
    return f"P{info} {t} {body}"


def let(t, value, body):
    return f"Z {t} {value} {body}"


def meta(x):
    return f"M {x}"


def case(label, term, expected, check=1, infer=1):
    print(label, infer, check, term, expected, sep="|")


x, y, z = b(0), b(1), b(2)
prop, type0 = s(0), s(1)
for u in range(6):
    t, tt = s(u), s(u + 1)
    ident = lam(t, x)
    arrow = pi(t, t)
    fn = lam(t, lam(x, x))
    fn_ty = pi(t, pi(x, y))
    case(f"sort-{u}", t, tt)
    case(f"no-cumulativity-{u}", t, s(u + 2), 0)
    case(f"polymorphic-id-{u}", fn, fn_ty)
    case(f"poly-universe-{u}", fn_ty, s(u + 1 if u else 0))
    case(f"polymorphic-id-wrong-{u}", fn, pi(t, pi(x, t)), 0)
    case(f"beta-under-pi-{u}", fn, pi(t, pi(app(ident, x), y)))
    case(f"zeta-under-pi-{u}", fn, pi(t, pi(let(t, x, x), y)))
    case(f"instantiate-{u}", app(lam(tt, lam(x, x)), t), arrow)
    case(f"let-domain-{u}", let(tt, t, lam(x, x)), arrow)
    case(f"let-expected-{u}", ident, let(tt, t, pi(x, y)))
    case(f"let-value-mismatch-{u}", let(t, t, prop), type0, 0, 0)
    case(f"let-shadow-{u}", let(tt, t, let(tt, x, lam(y, x))), arrow)
    case(f"bad-app-{u}", app(ident, t), t, 0, 0)
    case(f"wrong-argument-{u}", app(fn, t), arrow, 0, 0)
    case(f"impredicative-{u}", pi(t, pi(prop, x)), prop)
    case(f"metadata-{u}", meta(meta(fn)), meta(fn_ty))
    case(f"metadata-mismatch-{u}", meta(ident), meta(fn_ty), 0)
    case(f"deep-beta-{u}", app(lam(tt, app(lam(tt, x), x)), t), tt)
    case(f"dependent-pi-{u}", pi(t, x), s(u + 1 if u else 0))

for i, j in product(range(6), repeat=2):
    t = pi(s(i), s(j))
    case(f"max-{i}-{j}", t, s(max(i, j) + 1))
    case(f"max-wrong-{i}-{j}", t, s(max(i, j)), 0)
for i, j in product(range(4), repeat=2):
    # Nonzero binder info also gives a non-anonymous numeric name.
    case(f"binder-{i}-{j}", lam(type0, x, i), pi(type0, type0, j))

family = pi(type0, type0)
case("family", lam(family, lam(type0, lam(app(y, x), x))),
     pi(family, pi(type0, pi(app(y, x), app(z, y)))))
case("apply", lam(type0, lam(type0, lam(pi(y, y), lam(z, app(y, x))))),
     pi(type0, pi(type0, pi(pi(y, y), pi(z, z)))))
case("lift-over-binder", lam(type0, lam(x, lam(y, y))), pi(type0, pi(x, pi(y, z))))
case("beta-domain", lam(app(lam(type0, x), prop), x), pi(prop, prop))
case("beta-expected", prop, app(lam(s(2), x), type0))
case("beta-function", lam(app(lam(type0, x), pi(prop, prop)), app(x, pi(prop, x))),
     pi(pi(prop, prop), prop))
case("zeta-function", lam(let(type0, pi(prop, prop), x), app(x, pi(prop, x))),
     pi(pi(prop, prop), prop))
case("zeta-expected", prop, let(s(2), type0, x))
case("eta-free-app", app(lam(family, app(x, prop)), lam(type0, x)), type0)
case("let-under-lambda", lam(type0, let(type0, x, lam(x, x))), pi(type0, pi(x, y)))
for n in (2, 4, 8, 16, 32):
    term, ty = b(n - 1), type0
    for _ in range(n):
        term, ty = lam(type0, term), pi(type0, ty)
    case(f"depth-{n}", term, ty)
    case(f"wrong-depth-{n}", term, pi(type0, ty), 0)

identity = lam(type0, x)
for name, term in [
    ("free", x), ("free-high", b(41)), ("binder-escape", lam(type0, y)),
    ("free-domain", lam(x, x)), ("free-pi", pi(type0, y)),
    ("free-let", let(type0, prop, y)), ("free-let-value", let(type0, x, prop)),
    ("self-app", lam(type0, app(x, x))), ("app-sort", app(type0, prop)),
    ("app-bad-arg", app(lam(type0, prop), app(prop, prop))),
    ("bad-domain", lam(identity, x)), ("bad-pi-domain", pi(identity, x)),
    ("bad-pi-body", pi(type0, identity)), ("bad-annotation", let(identity, prop, x)),
    ("bad-let-body", let(type0, prop, app(x, x))),
    ("bad-meta", meta(app(type0, type0))), ("bad-lambda-body", lam(type0, app(x, prop))),
    ("let-capture", let(type0, prop, lam(x, z))),
]:
    case(name, term, type0, 0, 0)
for name, expected in [
    ("open-expected", x), ("expected-non-type", identity),
    ("expected-ill-typed", app(type0, prop)),
    ("expected-discarded-bad-arg", app(lam(type0, type0), type0)),
    ("expected-wrong-let-value", let(type0, type0, type0)),
]:
    case(name, prop, expected, 0)

# Whether two distinct local variables are interchangeable depends on
# whether they inhabit a proposition or an ordinary data type.
for i in range(4):
    for j in range(3):
        for a, bidx in ((2, 2), (1, 3)):
            doms = [s(i), x, y, pi(z, s(j)), app(x, b(a))]
            tm, ty = x, app(y, b(bidx))
            for domain in reversed(doms):
                tm, ty = lam(domain, tm), pi(domain, ty)
            case(f"proof-vs-data-{i}-{j}-{a}", tm, ty, int(i == 0))

for i, j in product(range(3), repeat=2):
    space = pi(s(i), s(j))
    pred = pi(space, prop)
    eta = lam(s(i), app(b(3), x))
    for direction in (0, 1):
        supplied = lam(s(i), app(z, x)) if direction else y
        wanted = z if direction else eta
        term = lam(space, lam(pred, lam(app(x, supplied), x)))
        case(f"eta-{i}-{j}-{direction}", term,
             pi(space, pi(pred, pi(app(x, supplied), app(y, wanted)))))
    # Replacing the head function is not an eta expansion.
    case(f"bad-eta-{i}-{j}",
         lam(space, lam(space, lam(pred, lam(app(x, z), x)))),
         pi(space, pi(space, pi(pred, pi(app(x, z), app(y, eta))))), 0)
