# SPDX-License-Identifier: Apache-2.0
"""Exercise the standalone checker on real compacted Lean theorem images."""
from collections import Counter
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile


def executable(path):
    exe = shutil.which(path)
    if exe is None:
        raise FileNotFoundError(path)
    return Path(exe).resolve()


binary, leantar = map(executable, sys.argv[1:3])
work = Path(sys.argv[3]).resolve()
lean = executable(sys.argv[4])
counts = Counter()
cases = []
BAD_REFERENCE = "dependency rejected while reconstructing expression"


def check(status, *args):
    cases.append((status, args))


def run_case(status, args):
    # No sidecar .olean, trace or Lean installation in the working directory.
    # The checker must obtain the declaration from the supplied archive alone.
    if args and args[0].endswith(".ltar"):
        with tempfile.TemporaryDirectory(dir=work) as isolated:
            shutil.copyfile(work / args[0], Path(isolated) / args[0])
            p = subprocess.run([binary, *args], cwd=isolated, env={"PATH": ""},
                               capture_output=True, timeout=5)
            assert list(Path(isolated).iterdir()) == [Path(isolated) / args[0]]
    else:
        p = subprocess.run([binary, *args], cwd=work, env={"PATH": ""},
                           capture_output=True, timeout=5)
    if status == BAD_REFERENCE:
        if b"unsupported or malformed term" not in p.stderr:
            raise RuntimeError(f"{args} did not reject a dependency at reconstruction: {p.stderr!r}")
        status = 1
    codes = status if isinstance(status, tuple) else (status,)
    if p.returncode not in codes or p.stdout or (not p.returncode and p.stderr):
        raise RuntimeError(f"{args} expected {codes}, got {p.returncode}, "
                           f"stdout={p.stdout!r}, stderr={p.stderr!r}")
    counts[p.returncode] += 1


def compress(stem, archive, modern=True):
    # Numeric traces generate LTAR, JSON traces generate Lake's LTR2.
    trace = f"{stem}.trace"
    (work / trace).write_text('{"log":[],"depHash":"12345"}' if modern else '12345')
    subprocess.run([leantar, archive, trace, f"{stem}.olean"], cwd=work, check=True)
    header = (work / archive).read_bytes()[:4]
    assert header == (b"LTR2" if modern else b"LTAR")


compress("CacheCases", "CacheCases.ltar", modern=False)
compress("CacheCases", "Modern.ltar")
keep = "CacheCore.keep"
for path in ("CacheCases.olean", "CacheCases.ltar", "Modern.ltar"):
    for tag in ("keep", "first", "apply", "compose", "localStep", "betaArg", "dependent",
                "higher", "abstractLevel", "twoLevels", "usesPrior", "usesNested",
                "usesTwice", "usesLevel", "usesNumeric", "usesPerm", "usesEqual"):
        check(0, path, "CacheCore." + tag)
    for tag in ("usesTrue", "notTheorem", "missing"):
        check(1, path, "CacheCore." + tag)
    for bad_name in ("", "CacheCore..keep", ".CacheCore.keep", "CacheCore.keep."):
        check(2, path, bad_name)

check(2)
check(2, "CacheCases.olean")
check(2, "CacheCases.olean", keep, keep)
check(2, "CacheCases.olean/nonexistent", keep)

# Independently locate the roots through the v4.19.0 ModuleData arrays.
# Read only the known-good generated image. Never import a changed image
# into the official Lean process.
raw = (work / "CacheCases.olean").read_bytes()


def word(at):
    return struct.unpack_from("<Q", raw, at)[0]


base = word(80)


def ptr(at):
    value = word(at) - base
    assert 96 <= value < len(raw) and value % 8 == 0
    return value


decl_names = {}
definitions = {}


def slots():
    module = ptr(88)
    names, constants = ptr(module + 16), ptr(module + 24)
    assert word(names + 8) == word(constants + 8)
    for i in range(word(names + 8)):
        name = ptr(names + 24 + 8*i)
        start = ptr(name + 16) + 32
        leaf = raw[start:raw.index(0, start)].decode()
        decl_names[leaf] = name
        info = ptr(constants + 24 + 8*i)
        if raw[info + 7] == 1:
            definitions[leaf] = ptr(info + 8)
        if raw[info + 7] == 2:
            theorem = ptr(info + 8)
            decl = ptr(theorem + 8)
            assert ptr(decl + 8) == name
            yield leaf, (decl + 24, theorem + 16)


roots = dict(slots())
type_slot, proof_slot = roots["keep"]
ty, proof = ptr(type_slot), ptr(proof_slot)
assert raw[ty + 7] == 7 and raw[proof + 7] == 6
other_type, other_proof = roots["higher"]
assert ptr(other_type) < type_slot and ptr(other_proof) < proof_slot


def mutate(stem, expected, edits, archive=False, theorem=keep):
    image = bytearray(raw)
    for offset, replacement in edits:
        assert image[offset:offset + len(replacement)] != replacement
        image[offset:offset + len(replacement)] = replacement
    (work / f"{stem}.olean").write_bytes(image)
    check(expected, f"{stem}.olean", theorem)
    if archive:
        compress(stem, f"{stem}.ltar")
        check(expected, f"{stem}.ltar", theorem)


def redirect(slot, target):
    return slot, struct.pack("<Q", base + target)


# Both replacements are well-formed closed trees, but belong to a different
# theorem. Replacing both together must pass; replacing either must fail.
change_type = redirect(type_slot, ptr(other_type))
change_proof = redirect(proof_slot, ptr(other_proof))
mutate("WrongType", 1, [change_type], archive=True)
mutate("WrongProof", 1, [change_proof], archive=True)
mutate("Paired", 0, [change_type, change_proof], archive=True)

# Unlike checking a root by itself, an ill-typed imported proof must be
# rejected while reifying its constant. Do not trust the declared type alone.
for stem in ("WrongType", "WrongProof"):
    for suffix in ("olean", "ltar"):
        for child in ("usesPrior", "usesNested", "usesTwice"):
            check(BAD_REFERENCE, f"{stem}.{suffix}", "CacheCore." + child)
        check(0, f"{stem}.{suffix}", "CacheCore.usesLevel")


def referenced_constant(caller, callee):
    term = ptr(roots[caller][1])
    while raw[term + 7] == 6:          # lambda body
        term = ptr(term + 24)
    while raw[term + 7] == 5:          # application head
        term = ptr(term + 8)
    assert raw[term + 7] == 4 and ptr(term + 8) == decl_names[callee]
    return term


prior = referenced_constant("usesPrior", "keep")
referenced_constant("usesNested", "usesPrior")
twice = referenced_constant("usesTwice", "usesNested")
poly = referenced_constant("usesLevel", "abstractLevel")
numeric = referenced_constant("usesNumeric", "abstractLevel")
assert word(prior + 16) == word(twice + 16) == 1
assert raw[ptr(ptr(poly + 16) + 8) + 7] == 4
assert raw[ptr(ptr(numeric + 16) + 8) + 7] == 1
# The module name table, theorem record and reference can all point at
# the same malformed Name. Check payloads and prefixes as well as identity.
name_table = ptr(ptr(88) + 16)
name_slots = {ptr(name_table + 24 + 8*i): name_table + 24 + 8*i
              for i in range(word(name_table + 8))}
keep_name = decl_names["keep"]
mutate("DuplicateLocalName", BAD_REFERENCE,
       [redirect(name_slots[decl_names["higher"]], keep_name)],
       theorem="CacheCore.usesPrior")
mutate("InvalidLocalPrefix", (1, 2), [redirect(keep_name + 8, keep_name)],
       theorem="CacheCore.usesPrior")
mutate("InvalidLocalPayload", (1, 2), [redirect(keep_name + 16, ty)],
       theorem="CacheCore.usesPrior")
for label, name in (("SelfRef", decl_names["usesPrior"]),
                    ("RefCycle", decl_names["usesNested"]),
                    ("MissingRef", ptr(decl_names["keep"] + 8))):
    # MissingRef points to the existing namespace Name, not a declaration.
    assert name < prior
    mutate(label, BAD_REFERENCE, [redirect(prior + 8, name)],
           archive=True, theorem="CacheCore.usesPrior")
# A checked safe definition can now replace the previous proof of the same
# type. The same definition remains inadmissible as a root theorem above.
definition = definitions["notTheorem"]
assert decl_names["notTheorem"] < prior
ref_def = redirect(prior + 8, decl_names["notTheorem"])
mutate("RefDefinition", 0, [ref_def], archive=True, theorem="CacheCore.usesPrior")
# Supplying the declared proposition itself as its proof must still fail.
decl_type = ptr(ptr(definition + 8) + 24)
mutate("BadDefinition", BAD_REFERENCE, [ref_def, redirect(definition + 16, decl_type)],
       archive=True, theorem="CacheCore.usesPrior")
mutate("UnsafeDefinition", BAD_REFERENCE, [ref_def, (definition + 40, b"\x02")],
       archive=True, theorem="CacheCore.usesPrior")
mutate("MissingArgument", BAD_REFERENCE, [(poly + 16, struct.pack("<Q", 1))],
       archive=True, theorem="CacheCore.usesLevel")
mutate("MissingNumericArgument", BAD_REFERENCE, [(numeric + 16, struct.pack("<Q", 1))],
       archive=True, theorem="CacheCore.usesNumeric")
mutate("ExtraArgument", BAD_REFERENCE, [redirect(twice + 16, ptr(numeric + 16))],
       archive=True, theorem="CacheCore.usesTwice")
mutate("WrongSpecialization", 1, [(ptr(numeric + 16) + 8, struct.pack("<Q", 1))],
       archive=True, theorem="CacheCore.usesNumeric")

# The two domain levels are distinct parameters, not interchangeable
# metavariables. Only change the proof's first lambda domain, not the type.
two = "CacheCore.twoLevels"
two_type_slot, two_proof_slot = roots["twoLevels"]
params_slot = two_type_slot - 8
first_param = ptr(params_slot)
second_param = ptr(first_param + 16)
assert word(second_param + 16) == 1
fn = ptr(two_proof_slot)
domain_u, domain_v = ptr(fn + 16), ptr(ptr(fn + 24) + 16)
assert raw[fn + 7] == 6 and domain_u != domain_v
for domain, entry in ((domain_u, first_param), (domain_v, second_param)):
    level = ptr(domain + 8)
    assert raw[domain + 7] == 3 and raw[level + 7] == 4
    assert ptr(level + 8) == ptr(entry + 8)
mutate("WrongUniverse", 1, [redirect(fn + 16, domain_v)], archive=True, theorem=two)
# Both arguments are 1 in this caller. Checking only after specialization
# would mask the deliberate u-v mixup in the generic dependency.
equal_levels = ptr(referenced_constant("usesEqual", "twoLevels") + 16)
assert ptr(equal_levels + 8) == ptr(ptr(equal_levels + 16) + 8)
for suffix in ("olean", "ltar"):
    check(BAD_REFERENCE, f"WrongUniverse.{suffix}", "CacheCore.usesEqual")

args_vu = ptr(referenced_constant("usesPerm", "twoLevels") + 16)
arg_v, arg_u = args_vu + 8, ptr(args_vu + 16) + 8
assert ptr(arg_v) == ptr(domain_v + 8) and ptr(arg_u) == ptr(domain_u + 8)
mutate("SwappedArguments", 1, [redirect(arg_v, ptr(arg_u)), redirect(arg_u, ptr(arg_v))],
       archive=True, theorem="CacheCore.usesPerm")
mutate("NoLevelParams", 1, [(params_slot, struct.pack("<Q", 1))], archive=True, theorem=two)
mutate("MissingLevel", 1, [redirect(params_slot, second_param)], archive=True, theorem=two)
mutate("ParamCycle", (1, 2), [redirect(first_param + 16, first_param)], theorem=two)
mutate("DuplicateParam", 2, [redirect(first_param + 8, ptr(second_param + 8))], theorem=two)

# Both declarations are valid in Lean. Only the first meets the local bound.
with (work / "Cap.lean").open("w") as cap:
    print("set_option autoImplicit false", file=cap)
    for n in (64, 65):
        levels = [f"u{i}" for i in range(n)]
        domains = " ".join(f"(_a{i} : Sort {u})" for i, u in enumerate(levels))
        print(f"theorem cap{n}.{{{','.join(levels)}}} {domains} (p : Prop) (h : p) : p := h",
              file=cap)
    # The root counts as the first active declaration.
    print("theorem chain1 (p : Prop) (h : p) : p := h", file=cap)
    for n in range(2, 34):
        print(f"theorem chain{n} (p : Prop) (h : p) : p := chain{n-1} p h", file=cap)
subprocess.run([lean, "-j1", "-o", "Cap.olean", "Cap.lean"], cwd=work, check=True)
compress("Cap", "Cap.ltar")
for path in ("Cap.olean", "Cap.ltar"):
    check(0, path, "cap64")
    check(1, path, "cap65")
    check(0, path, "chain32")
    check(BAD_REFERENCE, path, "chain33")
# Sort 0 : Sort 1 holds, but Sort 1 is not a proposition.
prop = ptr(ty + 16)
type0 = ptr(ptr(roots["dependent"][0]) + 16)
assert raw[prop + 7] == raw[type0 + 7] == 3 and word(prop + 8) == 1
assert raw[ptr(type0 + 8) + 7] == 1
mutate("NotProp", 1, [redirect(type_slot, type0), redirect(proof_slot, prop)])

# Change the inner bound variable from h to p in fun p h => h.
body_slot = ptr(proof + 24) + 24
bvar0 = ptr(body_slot)
bvar1 = ptr(ptr(ty + 24) + 24)
assert word(bvar0 + 8) == 1 and word(bvar1 + 8) == 3
mutate("WrongBody", 1, [redirect(body_slot, bvar1)])
# The checker reconstructs the cached Expr.Data, ignoring old bits and names.
mutate("FreshMetadata", 0, [(proof + 32, b"\xff"*8), (proof + 8, struct.pack("<Q", 1))])

# A bad expression can be classified as unsupported or malformed. Neither an
# ownership error, a hang nor termination by signal counts as rejection.
bad = (1, 2)
mutate("Cycle", bad, [redirect(body_slot, proof)])
mutate("Outside", bad, [redirect(body_slot, len(raw) + 8)])
mutate("BadIndex", bad, [(bvar0 + 8, struct.pack("<Q", 0x1fffff))])
mutate("BadBinder", bad, [(proof + 40, b"\x04")])
mutate("BadFieldCount", bad, [(proof + 6, b"\x02")])
let_node = ptr(roots["localStep"][1])
while raw[let_node + 7] == 6:
    let_node = ptr(let_node + 24)
assert raw[let_node + 7] == 8
mutate("BadLet", bad, [(let_node + 48, b"\x02")], theorem="CacheCore.localStep")
mutate("WrongCommit", 2, [(40, b"0")])
mutate("WrongFormat", 2, [(5, b"\x03")])
mutate("WrongABI", 2, [(6, b"\x00")])
for path in ("CacheCases.olean", "CacheCases.ltar", "Modern.ltar"):
    source = (work / path).read_bytes()
    for n in (0, 3, 95, len(source)//2, len(source)-1):
        truncated = f"Cut-{n}-" + path
        (work / truncated).write_bytes(source[:n])
        check(2, truncated, keep)
for expected, arguments in cases:
    run_case(expected, arguments)
print(f"lean-cache-check: {sum(counts.values())} invocations, {counts[0]} accepted, "
      f"{counts[1]} rejected or unsupported, {counts[2]} invalid inputs")
