# SPDX-License-Identifier: MIT OR Apache-2.0
"""Compare installed-channel GC selection against the pinned official executable."""
from pathlib import Path
import random
import subprocess
import sys
import tempfile


def release_sets():
    cases = [
        [],
        ['v4.9.0', 'v4.20.0', 'v4.21.0-rc.2', 'v4.21.0-rc.12', 'nightly-2025-9-9', 'nightly-2025-12-01'],
        ['vv1.10.0', 'v01.99.99', '2', 'v1.9.9', 'nightly-'],
        ['v0.0.0', '0.0.0-rc', 'v0.0.0-01', 'v0.0.0-1', 'v0.0.0-rc.0'],
        ['v1.2.3-zz--', 'v1.2.3--', 'v1.2.3-1.00', 'v1.2.3-0.10', 'v1.2.3-0.9', 'v1.2.3---x'],
        ['v1.2.3-' + suffix for suffix in ('18446744073709551616', '18446744073709551617',
                                          '9', '184467440737095516160')],
        ['v18446744073709551615.1.20', 'v18446744073709551616.1.90', 'v9.9.9',
         'v9999999999999999999999999999999999999999999.0.0'],
        ['nightly', 'nightly-a', 'nightly-az', 'nightly-a0', 'nightly-2'],
    ]
    all_tags = [tag for tags in cases for tag in tags]
    rng = random.Random(117)
    cases.extend(rng.sample(all_tags, rng.randrange(1, len(all_tags))) for _ in range(18))
    return cases


def check(manager, oracle):
    count = 0
    pairs = [
        ('stable', 'beta'), ('beta', 'stable'), ('nightly', 'example/upstream:stable'),
        ('example/upstream:beta', 'foo/foo-nightly:nightly'),
        ('leanprover/lean4:beta', 'leanprover/lean4-nightly:beta'), ('custom', 'nightly'),
        ('leanprover/lean4:nightly', ''), ('nightly', 'nightly'), ('other/repo:beta', 'other/repo:stable'),
    ]
    for index, tags in enumerate(release_sets()):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            home = root / 'home'
            tools = home / 'toolchains'
            tools.mkdir(parents=True)
            for i, tag in enumerate(tags):
                origin = ('other--proj', 'leanprover--lean4', 'third--repo')[i % 3]
                (tools / (origin + '---' + tag)).mkdir(exist_ok=True)
                if index % 2 and i % 3 == 0:
                    (tools / ('duplicate--project---' + tag)).mkdir(exist_ok=True)
            (tools / 'custom').symlink_to(root)
            if index % 3 == 2:
                (tools / 'nightly').symlink_to(root)
            for default, env_value in pairs:
                (home / 'settings.toml').write_text(
                    f'version = "12"\ndefault_toolchain = "{default}"\n[overrides]\n')
                env = dict(HOME=scratch, ELAN_HOME=str(home), ELAN_TOOLCHAIN=env_value, PATH='/no-tools')
                results = []
                for exe in (manager, oracle):
                    proc = subprocess.run([exe, 'toolchain', 'gc', '--json'], cwd=root,
                                          env=env, capture_output=True, timeout=10)
                    results.append((proc.returncode, proc.stdout, proc.stderr))
                assert results[0] == results[1], (tags, default, env_value, results)
                count += 1
    print(f'elan gc: {count} installed-channel comparisons matched Elan 4.2.4')


if __name__ == '__main__':
    check(Path(sys.argv[1]).absolute(), Path(sys.argv[2]).absolute())
