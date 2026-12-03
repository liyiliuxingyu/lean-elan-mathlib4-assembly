# SPDX-License-Identifier: MIT OR Apache-2.0
"""Test gzip release installation through Elan and its lean proxy."""
import io
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import zlib


def gzip_member(data, level=6, strategy=zlib.Z_DEFAULT_STRATEGY, optional=False):
    compressor = zlib.compressobj(level, zlib.DEFLATED, -15, strategy=strategy)
    body = compressor.compress(data) + compressor.flush()
    flags = 31 if optional else 0
    header = bytearray(b'\x1f\x8b\x08') + bytes([flags]) + bytes(6)
    if optional:
        header += struct.pack('<H', 5) + b'field' + b'compiler.tar\0' + b'archive test\0'
        header += struct.pack('<H', zlib.crc32(header) & 0xffff)
    trailer = struct.pack('<II', zlib.crc32(data), len(data) & 0xffffffff)
    return bytes(header) + body + trailer


def tar_fixture(contents):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode='w') as tar:
        for name, data, mode in [
            ('release/bin/lean', b'#!/bin/sh\nprintf "lean %s\\n" "$1"\n', 0o755),
            ('release/lib/payload', contents, 0o644),
        ]:
            item = tarfile.TarInfo(name)
            item.mode = mode
            item.size = len(data)
            tar.addfile(item, io.BytesIO(data))
    return stream.getvalue()


def test_fixture(manager, root, env, archives):
    version = '4.19.0'
    name = 'leanprover--lean4---v4.19.0'
    package = archives / (name + '.tar.gz')
    installed = Path(env['ELAN_HOME']) / 'toolchains' / name
    payload = (bytes(range(197)) * 1537) + bytes(8192) + (b'Lean ' * 12513)
    tar = tar_fixture(payload)
    stored = gzip_member(tar, level=0)
    fixed = gzip_member(tar, strategy=zlib.Z_FIXED)
    dynamic = gzip_member(tar)
    assert [(member[10] >> 1) & 3 for member in (stored, fixed, dynamic)] == [0, 1, 2]
    # Boundaries include an empty member and split both a header and a tar file.
    joined = (gzip_member(b'', optional=True) + gzip_member(tar[:13], optional=True)
              + gzip_member(tar[13:8199]) + gzip_member(tar[8199:]))
    # A legal dynamic block containing only an end code has no distance alphabet.
    empty_raw = bytes.fromhex('05c0010500000000a0ffaf03')
    empty_member = dynamic[:10] + empty_raw + bytes(8)
    samples = [stored, fixed, dynamic, joined, empty_member + dynamic]
    if shutil.which('gzip'):
        samples.append(subprocess.run(['gzip', '-nc'], input=tar, check=True, capture_output=True).stdout)

    def install(success):
        result = subprocess.run([manager, 'toolchain', 'install', version], cwd=root, env=env,
                                capture_output=True, timeout=20)
        assert (result.returncode == 0) == success, (result.stdout, result.stderr)
        assert list((Path(env['ELAN_HOME']) / 'tmp').iterdir()) == []
        if success:
            assert (installed / 'lib/payload').read_bytes() == payload
            assert subprocess.check_output([manager.with_name('lean'), '+' + version, 'probe'],
                                           cwd=root, env=env) == b'lean probe\n'
            subprocess.run([manager, 'uninstall', version], env=env, cwd=root,
                           check=True, capture_output=True)
        else:
            assert not installed.exists()

    for contents in samples:
        package.write_bytes(contents)
        install(True)

    # With an uncompressed fallback also present, the selected gzip must
    # validate completely before publishing any member of the tar.
    (archives / (name + '.tar')).write_bytes(tar)
    optional = gzip_member(tar, optional=True)
    header_crc = optional.index(b'archive test\0') + len(b'archive test\0')
    damaged_header = bytearray(optional)
    damaged_header[header_crc] ^= 1
    damaged_crc = bytearray(dynamic)
    damaged_crc[-8] ^= 1
    damaged_size = bytearray(dynamic)
    damaged_size[-4] ^= 1
    for contents in (bytes(damaged_header), bytes(damaged_crc), bytes(damaged_size),
                     dynamic[:-1], joined[:-4], dynamic + b'x', b'\x1f\x8b\x08\xe0' + bytes(31),
                     b'\x1f\x8b\x08\x04' + bytes(6) + b'\xff\xff' + bytes(8),
                     b'\x1f\x8b\x08\x08' + bytes(6) + b'a' * 19,
                     dynamic[:10] + b'\x07' + bytes(8)):
        package.write_bytes(contents)
        install(False)
    package.write_bytes(dynamic)
    install(True)
    print('elan gzip installation, proxy and failure cleanup passed')


if __name__ == '__main__':
    manager = Path(sys.argv[1]).absolute()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        archives = root / 'archive'
        archives.mkdir()
        env = dict(HOME=temp, ELAN_HOME=str(root / 'home'), ELAN_DIST_ARCHIVE_DIR=str(archives),
                   PATH='/no-external-tools')
        test_fixture(manager, root, env, archives)
