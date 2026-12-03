# SPDX-License-Identifier: Apache-2.0
"""Compare streamed queries to argv, and restored members to known fixture bytes."""
import hashlib
import resource
from pathlib import Path
import struct
import subprocess
import sys
import tempfile


reader, objcopy, payload_object, legacy_object = sys.argv[1:]
reader = Path(reader).resolve()


def invoke(*args, data=b"", status=0):
    args = [reader, *args]
    result = subprocess.run(args, input=data, capture_output=True)
    assert result.returncode == status, (args[:4], result.returncode, result.stderr)
    if status == 2:
        assert result.stderr and not result.stdout, (args, result.stdout)
    return result.stdout


def hash_member(path, number):
    return path.encode() + b"\0\x02" + struct.pack("<Q", number)


def archive(*members):
    return b"LTR2" + bytes(8) + b"".join(members)


def test_stream(module):
    names = ["cacheStageSix", "«cacheStageSix»", "absent", "cacheStageSix"]
    data = b"".join(name.encode() + b"\0" for name in names)
    for operation in ("--lookup", "--terms", "--replay", "--decide-prop"):
        args = ["--stdin0", operation, module]
        expected = invoke(operation, module, *names, status=1)
        assert invoke(*args, data=data, status=1) == expected
        assert not invoke(*args)
        result = subprocess.run([reader, *args], input=data + b"no delimiter", capture_output=True)
        assert result.returncode == 2 and result.stdout == expected and b"final NUL" in result.stderr
    args = ["--stdin0", "--lookup", module]
    query = b"a" * 150000
    assert invoke(*args, data=query + b"\0cacheStageSix\0", status=1) == (
        b"missing\t" + query + b"\ntheorem\tcacheStageSix\n")
    invoke(*args, data=b"\0", status=2)
    invoke(*args, "unexpected", status=2)
    invoke("--stdin0", "--term", module, status=2)
    invoke("--stdin0", "--replay", module.with_name("missing.ltar"), status=2)


def test_restore(root, module, legacy):
    # Independent file bytes for both supported headers, all four encodings,
    # empty output, embedded control bytes, multi-frame streams and nested paths.
    more = root / "extra.ltar"
    more.write_bytes(archive(hash_member("./.lake/./build/value.hash", 21)))
    dest = root / "output"
    invoke("--restore", dest, module, legacy, more)
    expected = {
        "tiny.trace": b'{"log":[],"depHash":"18446744073709551615"}',
        "tiny.bin": bytes([0, 10, 255, 92, 0]),
        "concatenated.bin": b"onetwo", "empty-frames.bin": b"", "skip-only.bin": b"",
        "a": b"18446744073709551615", "t": b"17", ".lake/build/value.hash": b"21",
    }
    files = {str(p.relative_to(dest)): p.read_bytes() for p in dest.rglob("*") if p.is_file()}
    module_bytes = files.pop("lib/Tiny.olean")
    assert hashlib.sha256(module_bytes).hexdigest() == "c0c49f7bc79f357261bf26c501cd2bc13e7df353749ad4d48300c427f3c9fcd3"
    assert files == expected
    invoke("--restore", dest, more, status=2)
    alias = root / "destination-link"
    alias.symlink_to(dest, target_is_directory=True)
    invoke("--restore", alias, more, status=2)
    assert (alias / "tiny.bin").read_bytes() == expected["tiny.bin"]

    dest = root / "unpublished"
    bad = root / "bad.ltar"
    bad.touch()
    initial = set(root.iterdir())
    for invalid in [
        archive(hash_member("../escaped", 5)), archive(hash_member(str(root / "escaped"), 5)),
        archive(hash_member(".lake/../escaped", 5)), archive(hash_member("dir/", 5)),
        archive(hash_member("./lib/./Tiny.olean", 6)), archive(hash_member("tiny.bin/subdir", 8)),
        archive(hash_member("lib", 9)), archive(hash_member("valid", 3)) + b"truncated",
        archive(hash_member("valid", 3)) + b"bad.bin\0\x00" + struct.pack("<Q", 3) + b"bad",
    ]:
        bad.write_bytes(invalid)
        invoke("--restore", dest, module, bad, status=2)
        assert set(root.iterdir()) == initial, invalid
    invoke("--restore", dest, module, root / "no-file.ltar", status=2)
    assert set(root.iterdir()) == initial
    # Failure during writing or a deep directory walk must remove the stage.
    for limit, max_value, contents in [
        (resource.RLIMIT_FSIZE, 5, archive(hash_member("long-value", 123456))),
        (resource.RLIMIT_NOFILE, 15, archive(hash_member("d/" * 60 + "value", 1)) + b"truncated"),
    ]:
        bad.write_bytes(contents)
        result = subprocess.run([reader, "--restore", dest, bad], capture_output=True,
                                preexec_fn=lambda: resource.setrlimit(limit, (max_value, max_value)))
        assert result.returncode == 2 and result.stderr
        assert set(root.iterdir()) == initial
    # Two independent publications must yield one complete directory.
    children = [subprocess.Popen([reader, "--restore", dest, module], stderr=subprocess.PIPE)
                for _ in range(2)]
    for child in children:
        child.communicate()
    assert sorted(child.returncode for child in children) == [0, 2]
    assert (dest / "lib/Tiny.olean").read_bytes() == module_bytes
    assert set(root.iterdir()) == initial | {dest}


with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    module, legacy = root / "module.ltar", root / "legacy.ltar"
    for target, section, obj in [(module, ".ltar_payload", payload_object),
                                 (legacy, ".ltar_v1", legacy_object)]:
        subprocess.run([objcopy, "-O", "binary", "-j", section, obj, target], check=True)
    test_stream(module)
    test_restore(root, module, legacy)
    print("LTAR streamed queries, restored member bytes and atomic publication passed")
