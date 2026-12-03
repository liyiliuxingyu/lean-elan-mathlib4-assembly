# SPDX-License-Identifier: MIT OR Apache-2.0
"""Verify one complete fixed Lean release against GNU tar and its original compiler."""
from collections import Counter
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile


releases = {
    '34c6e65d90f6b9161b2b5acdfb24baf8f3d59ec20d5090ba9688bf8a9b0765aa':
        ('leanprover-community/lean:v3.51.1', 'lean-3.51.1-linux', '.tar.gz'),
    '6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe':
        ('leanprover/lean4:v4.19.0', 'lean-4.19.0-linux', '.tar.zst'),
}


def digest(path):
    checksum = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            checksum.update(block)
    return checksum.hexdigest()


if __name__ == '__main__':
    manager = Path(sys.argv[1]).absolute()
    package = Path(sys.argv[2]).resolve()
    desc, root_name, extension = releases[digest(package)]
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        archives = root / 'archives'
        archives.mkdir()
        encoded = desc.replace('/', '--').replace(':', '---')
        (archives / (encoded + extension)).symlink_to(package)
        env = dict(HOME=scratch, ELAN_HOME=str(root / 'home'), ELAN_DIST_ARCHIVE_DIR=str(archives),
                   PATH='/no-external-tools')
        subprocess.run([manager, 'toolchain', 'install', desc], cwd=root, env=env, check=True)
        installed = root / 'home/toolchains' / encoded

        subprocess.run(['tar', '--same-permissions', '-xf', package, '-C', root], check=True)
        reference = root / root_name
        paths = {p.relative_to(reference) for p in reference.rglob('*')}
        assert paths == {p.relative_to(installed) for p in installed.rglob('*')}
        kinds = Counter()
        for path in paths:
            original, copy = reference / path, installed / path
            expected, actual = original.lstat(), copy.lstat()
            assert stat.S_IFMT(expected.st_mode) == stat.S_IFMT(actual.st_mode), path
            if stat.S_ISREG(expected.st_mode):
                assert stat.S_IMODE(expected.st_mode) == stat.S_IMODE(actual.st_mode), path
                assert expected.st_size == actual.st_size and digest(original) == digest(copy), path
                kinds['files'] += 1
            elif stat.S_ISLNK(expected.st_mode):
                assert os.readlink(original) == os.readlink(copy), path
                kinds['symlinks'] += 1
            else:
                assert stat.S_ISDIR(expected.st_mode), path
                kinds['directories'] += 1

        (root / 'lean-toolchain').write_text(desc + '\n')
        proxy = manager.with_name('lean')
        version = subprocess.check_output([proxy, '--version'], cwd=root, env=env)
        assert desc.rsplit(':v', 1)[1].encode() in version, version
        source, output = root / 'PortTest.lean', root / 'PortTest.olean'
        if extension == '.tar.gz':
            source.write_text('theorem port_identity (n : nat) : n = n := rfl\n')
            args = ['--make', source.name]
        else:
            source.write_text('import Std\ntheorem port_add (a b : Nat) : a + b = b + a := Nat.add_comm a b\n')
            args = ['-o', output.name, source.name]
        subprocess.run([reference / 'bin/lean', *args], cwd=root, env=env, check=True)
        expected = output.read_bytes()
        output.unlink()
        subprocess.run([proxy, *args], cwd=root, env=env, check=True)
        assert expected and output.read_bytes() == expected
        subprocess.run([manager, 'uninstall', desc], cwd=root, env=env, check=True)
        assert not installed.exists()
        print(f"{desc} matched {kinds['files']} files, {kinds['directories']} directories, "
              f"{kinds['symlinks']} symlinks; both compilers wrote the same {len(expected)} bytes")
