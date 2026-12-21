#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the native, unassisted proof reader with official Lean 4.19 fixtures.

Prepare once with the pinned compiler. All checks below run with the executable
search path cleared, without a compiler, standard library or Internet access.
Prepared inputs can also be moved from a Windows build to Linux and vice versa.
"""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
import os
import shutil
import struct
import subprocess

HERE = Path(__file__).resolve().parent
PIN = b'6caaee842e9495688c1567e78c0e68dbb96942aa'
AUTO = '--lean-path'


def require(cond, *details):
    if not cond:
        raise AssertionError(details)


def prepare(lean, folder):
    folder.mkdir(exist_ok=True, parents=True)
    require(not any(folder.iterdir()), "Select an empty fixture directory")
    lib = lean.parent.parent / 'lib/lean'
    env = dict(os.environ, LEAN_PATH=os.pathsep.join(map(str, (folder, lib))),
               LEAN_SYSROOT=str(lean.parent.parent), TEMP=str(folder), TMP=str(folder),
               HOME=str(folder), ELAN_HOME=str(folder/'isolated'))
    require(subprocess.check_output([lean, '--githash'], cwd=folder, env=env,
                                     timeout=60).strip() == PIN, 'Lean version mismatch')

    def build(stem, code=None):
        source = folder/(stem+'.lean')
        if code is None:
            original = stem if stem.startswith('Record') else 'cache'+stem.removeprefix('Cache')
            shutil.copyfile(HERE/(original+'.lean'), source)
        else:
            source.write_bytes(code.encode())
        subprocess.run([lean, '-j1', '-o', stem+'.olean', stem+'.lean'], env=env,
                       cwd=folder, check=True, timeout=90)

    for stem in ('RecordTests', 'RecordForward', 'CacheImportLeaf', 'CacheImportMiddle',
                 'CacheImportRoot', 'CycleX', 'CycleA', 'CycleB', 'CycleRoot',
                 'CacheCollisionA', 'CacheCollisionB', 'CacheCollisionRoot'):
        build(stem)
    (folder/'Wide').mkdir()
    stems = [f'Wide/M{i:02}' for i in range(70)]

    def wide(stem):
        build(stem, f'prelude\ntheorem leaf{stem[-2:]} (p : Prop) (h : p) : p := h\n')

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(wide, stems))
    imports = ''.join('import '+stem.replace('/', '.')+'\n' for stem in stems)
    build('WideTop', 'prelude\n'+imports+'theorem wide (p : Prop) (h : p) : p := leaf69 p h\n')
    build('WideOuter', 'prelude\nimport WideTop\ntheorem outer (p : Prop) (h : p) : p := wide p h\n')
    print('Prepared official Lean 4.19 fixtures, including a 72-module graph.', flush=True)


class Fixture:
    """Locate fields only in the specific trusted module generated for this test."""
    def __init__(self, path):
        self.data = path.read_bytes()
        self.base = self.word(80)
        root = self.ptr(88)
        keys, vals = self.ptr(root+16), self.ptr(root+24)
        self.infos = {}
        for i in range(self.word(keys+8)):
            key = self.name(self.ptr(keys+24+8*i))
            self.infos[key] = self.ptr(vals+24+8*i)

    def word(self, off):
        return struct.unpack_from('<Q', self.data, off)[0]

    def ptr(self, off):
        value = self.word(off)-self.base
        require(96 <= value < len(self.data) and value % 8 == 0, off)
        return value

    def name(self, pos):
        raw = self.word(pos+16)
        if raw & 1:
            part = str(raw >> 1)
        else:
            start = self.ptr(pos+16)+32
            part = self.data[start:self.data.index(0, start)].decode()
        prefix = '' if self.word(pos+8) == 1 else self.name(self.ptr(pos+8))+'.'
        return prefix + part

    def val(self, key):
        return self.ptr(self.infos['RecordTests.'+key]+8)

    def const(self, key):
        return self.ptr(self.val(key)+8)

    def body(self, key):
        return self.ptr(self.val(key)+16)

    def pi(self, key):
        return self.ptr(self.const(key)+24)

    def descend(self, pos, count):
        for _ in range(count):
            require(self.data[pos+7] in (6, 7), pos)
            pos = self.ptr(pos+24)
        return pos


def verify(checker, source, work):
    cases = work/'cache 测试'
    shutil.copytree(source, cases)
    env = dict(os.environ, PATH='', HOME=str(work), ELAN_HOME=str(work/'isolated'))
    env.pop('LEAN_PATH', None)
    totals = [0, 0, 0]

    def check(stem, theorem, rc=0, args=(), path=None):
        file = cases/(stem+'.olean')
        local = env.copy()
        if path is not None:
            local['LEAN_PATH'] = os.pathsep.join(map(str, path))
        p = subprocess.run([checker, file, theorem, *args], env=local, cwd=work,
                           input=b'', capture_output=True, timeout=60)
        require(p.returncode == rc and not p.stdout and bool(p.stderr) == bool(rc),
                stem, theorem, args, p.returncode, p.stdout[:120], p.stderr[:180])
        require(not p.stderr or p.stderr.startswith(b'lean-cache-check: '), p.stderr)
        totals[rc] += 1

    def auto(stem, theorem, rc=0, path=None):
        check(stem, theorem, rc, (AUTO,), [cases] if path is None else path)

    for test in ('make', 'get', 'beta', 'via', 'pair', 'left', 'right', 'swap', 'last',
                 'unfold', 'fold', 'useIdent', 'Wrap.witness', 'Conj.first',
                 'Conj.second', 'Swap.fst', 'Swap.snd', 'Swap.again'):
        check('RecordTests', 'RecordTests.'+test)
    for name in ('unsupported', 'viaAxiom', 'Wrap', 'Wrap.mk', 'keep', 'Alias'):
        check('RecordTests', 'RecordTests.'+name, 1)
    for name in ('throughRecord', 'throughDefinition', 'throughConstructor', 'throughUniverse'):
        check('RecordForward', name, 1, path=[cases])  # explicit mode is hermetic
        check('RecordForward', name, args=['RecordTests='+str(cases/'RecordTests.olean')])
        auto('RecordForward', name)

    target = 'CacheImportRoot.transitive'
    for suffix in ('direct', 'transitive', 'transitiveLevel'):
        auto('CacheImportRoot', 'CacheImportRoot.'+suffix)
    check('CacheImportRoot', target, 2, (AUTO,))
    auto('CacheImportRoot', target, 2, [work/'absent'])
    auto('CacheImportRoot', target, path=[work/'absent', cases])
    auto('WideOuter', 'outer')
    auto('WideTop', 'wide')
    shadow = work/'earlier'
    (shadow/'Wide').mkdir(parents=True)
    auto('WideTop', 'wide', 2, [shadow, cases])
    auto('WideTop', 'wide', path=[cases, shadow])
    (shadow/'CacheImportLeaf.olean').write_bytes(b'bad')
    auto('CacheImportRoot', target, 2, [shadow, cases])
    auto('CacheImportRoot', target, path=[cases, shadow])
    leaf = cases/'CacheImportLeaf.olean'
    leaf.rename(cases/'Injected.olean')
    auto('CacheImportRoot', target, 2)
    auto('CycleRoot', 'CycleRoot.use')
    for a, b in (('A', 'B'), ('B', 'A')):
        path = cases/f'Cycle{a}.olean'
        original = path.read_bytes()
        require(b'CycleX' in original)
        path.write_bytes(original.replace(b'CycleX', ('Cycle'+b).encode()))
    auto('CycleRoot', 'CycleRoot.use', 2)
    auto('CacheCollisionRoot', 'CollisionRoot.use')
    path = cases/'CacheCollisionB.olean'
    path.write_bytes(path.read_bytes().replace(b'ClashB', b'ClashA'))
    auto('CacheCollisionRoot', 'CollisionRoot.use', 1)

    module = cases/'RecordTests.olean'
    f = Fixture(module)
    proj = f.descend(f.body('Conj.first'), 3)
    require(f.data[proj+7] == 11 and f.word(proj+16) == 1)
    ctor = f.val('Conj.mk')
    ind = f.val('Conj')
    field = f.descend(f.pi('Conj.mk'), 2)
    result = f.descend(field, 2)
    require(f.data[result+7] == 5)

    def corrupt(at, value, test='Conj.first', size=8):
        changed = bytearray(f.data)
        changed[at:at+size] = value.to_bytes(size, 'little')
        require(changed != f.data, 'ineffective mutation', test, at)
        module.write_bytes(changed)
        check('RecordTests', 'RecordTests.'+test, 1)

    # Projection, stored structure, constructor, parameter and field invariants.
    corrupt(proj+16, 3)                 # a valid index, but wrong target type
    corrupt(proj+16, 5)                 # out of bounds
    corrupt(proj+16, 0)                 # not a boxed Nat
    corrupt(proj+8, f.word(f.const('Swap')+8))
    corrupt(proj+8, f.word(f.const('Alias')+8))
    corrupt(proj+24, f.base+proj)
    corrupt(ind+16, 3)                  # wrong number of parameters
    corrupt(ind+24, 3)                  # index
    corrupt(ind+32, 1)                  # broken mutual block
    corrupt(ind+40, f.word(f.val('Swap')+40))
    corrupt(ind+48, 3)                  # nested
    for offset in (56, 57, 58):
        corrupt(ind+offset, 1, size=1)
    corrupt(ctor+16, f.word(f.const('Swap')+8))
    corrupt(ctor+24, 3)
    corrupt(ctor+32, 3)
    corrupt(ctor+40, 1)
    corrupt(ctor+48, 1, size=1)
    corrupt(f.const('Conj.mk')+8, f.word(f.const('Wrap.mk')+8))
    corrupt(field+16, f.word(f.descend(field, 1)+24))
    corrupt(result+16, f.word(f.ptr(result+8)+16))
    corrupt(f.val('Alias')+40, 0, 'unfold', 1)
    corrupt(f.val('Alias')+40, 2, 'unfold', 1)
    corrupt(f.val('Alias')+16, f.word(f.val('keep')+16), 'unfold')
    corrupt(f.val('Alias')+16, f.word(f.val('Hidden')+16), 'unfold')
    corrupt(f.const('Alias')+24, f.word(f.const('keep')+24), 'unfold')
    corrupt(f.val('ident')+16, 1, 'useIdent')
    module.write_bytes(f.data)
    print(f'Native cache: {sum(totals)} cases, {totals[0]} accepted, '
          f'{totals[1]} unsupported or rejected, {totals[2]} input errors')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('checker', type=Path)
    origin = parser.add_mutually_exclusive_group(required=True)
    origin.add_argument('--lean', type=Path, help='official 4.19.0 binary')
    origin.add_argument('--prepared', type=Path, help='fixtures previously made with --save')
    parser.add_argument('--save', type=Path, help='new or empty directory for generated fixtures')
    parser.add_argument('--scratch', type=Path)
    opts = parser.parse_args()
    if opts.save and not opts.lean:
        parser.error('--save requires --lean')
    with TemporaryDirectory(dir=opts.scratch) as tmp:
        base = Path(tmp).resolve()
        if opts.lean:
            fixtures = opts.save.resolve() if opts.save else base/'fixtures'
            prepare(opts.lean.resolve(), fixtures)
        else:
            fixtures = opts.prepared.resolve()
        verify(opts.checker.resolve(), fixtures, base)
