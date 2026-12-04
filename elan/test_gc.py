# SPDX-License-Identifier: MIT OR Apache-2.0
"""Exercise Elan GC against independent expectations, optionally against 4.2.4."""
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

manager = Path(sys.argv[1]).absolute()
oracle = Path(sys.argv[2]).absolute() if len(sys.argv) > 2 else None
prefix = 'leanprover/lean4:v'


def encode(name):
    return name.replace('/', '--').replace(':', '---')


def tree(path):
    if not path.exists():
        return []
    rows = []
    for child in sorted(path.rglob('*')):
        mode = child.lstat().st_mode
        value = (os.readlink(child) if stat.S_ISLNK(mode) else
                 child.read_bytes() if stat.S_ISREG(mode) else None)
        rows.append((str(child.relative_to(path)), stat.S_IFMT(mode), value))
    return rows


with tempfile.TemporaryDirectory() as scratch:
    base = Path(scratch)
    home = base / 'home'
    projects = base / 'projects'
    projects.mkdir()
    tools = home / 'toolchains'
    custom = base / 'external'
    (custom / 'bin').mkdir(parents=True)
    (custom / 'bin/lean').write_bytes(b'external compiler')
    project = projects / '引号"和\\反斜线\t\x01'
    project.mkdir()
    (project / 'lean-toolchain').write_text('4.19.0\n')
    missing = projects / 'missing'
    bad = projects / 'invalid'
    bad.mkdir()
    (bad / 'lean-toolchain').write_text('invalid/name\n')

    ordinary = 'plain'
    unused_remote = prefix + '4.16.0'
    remote_link = 'example/repo:unused'
    used = [
        (str(project), prefix + '4.19.0'), (str(project), prefix + '4.19.0'),
        ('default toolchain', prefix + '4.18.0'), ('ELAN_TOOLCHAIN', prefix + '4.17.0'),
        (str(missing) + ' (override)', prefix + '4.20.0'),
    ]
    candidates = [ordinary, unused_remote, remote_link]
    env = dict(HOME=str(base), ELAN_HOME=str(home), ELAN_TOOLCHAIN='4.17.0', PATH='/no-tools')

    def seed(scenario):
        if home.is_dir():
            shutil.rmtree(home)
        if scenario == 'empty':
            return
        tools.mkdir(parents=True)
        for name in [ordinary, unused_remote] + [row[1] for row in used]:
            directory = tools / encode(name)
            directory.mkdir(exist_ok=True)
            (directory / 'payload').write_bytes(b'data')
        (tools / 'linked').symlink_to(custom)
        (tools / 'dangling').symlink_to('absent')
        (tools / encode(remote_link)).symlink_to(custom)
        (tools / encode(str(custom))).mkdir()     # a decoded absolute path
        (tools / 'ordinary-file').write_bytes(b'keep')
        (home / 'settings.toml').write_text(
            'version = "12"\ndefault_toolchain = "4.18.0"\n[overrides]\n'
            + json.dumps(str(missing)) + ' = "' + prefix + '4.20.0"\n')
        (home / 'known-projects').write_text('\n'.join(map(str, [project, missing, bad, project])))
        if scenario == 'channels':
            (home / 'settings.toml').write_text('version = "12"\ndefault_toolchain = "stable"\n[overrides]\n')
            (home / 'known-projects').unlink()
            (tools / encode(prefix + '4.21.0-rc1')).mkdir()
            (tools / encode('leanprover/lean4-nightly:nightly-2026-05-04')).mkdir()
        if scenario == 'bad_settings':
            (home / 'settings.toml').write_text('version = "123"\n')
        settings = home / 'settings.toml'
        if scenario in ('settings_dir', 'settings_fifo', 'settings_dangling'):
            settings.unlink()
            if scenario == 'settings_dir':
                settings.mkdir()
            elif scenario == 'settings_fifo':
                os.mkfifo(settings)
            else:
                settings.symlink_to('missing-settings')
        if scenario == 'bad_registry':
            (home / 'known-projects').write_bytes(b'\xff')
        if scenario == 'bad_install_name':
            (tools / 'invalid~').mkdir()

    def invoke(exe, scenario, flags, environment=None):
        seed(scenario)
        run_env = dict(env)
        if scenario == 'empty':
            del run_env['ELAN_TOOLCHAIN']
        if environment:
            run_env.update(environment)
        result = subprocess.run([exe, 'toolchain', 'gc', *flags], cwd=projects,
                                capture_output=True, env=run_env, timeout=10)
        return (result.returncode, result.stdout, result.stderr, tree(home))

    cases = 0
    def check(scenario, flags, status=0, environment=None):
        global cases
        left = invoke(manager, scenario, flags, environment)
        assert left[0] == status, (scenario, flags, left[:3])
        if oracle:
            right = invoke(oracle, scenario, flags, environment)
            assert left == right, (scenario, flags, left[:3], right[:3], left[3] == right[3])
        cases += 1
        return left[1], left[2]

    for flags in ([], ['--json'], ['--delete'], ['--delete', '--json'], ['--']):
        out, err = check('empty', flags)
        assert not err
        if '--json' in flags:
            assert json.loads(out) == dict(unused_toolchains=[], used_toolchains=[])
        else:
            expected = 'No unused toolchains found\n'
            if '--delete' not in flags:
                expected += 'Known projects:\n'
            assert out.decode() == expected

    for flags in (['--json'], ['--json', '--delete'], ['--delete', '--json']):
        out, err = check('mixed', flags)
        result = json.loads(out)
        assert not err and sorted(result['unused_toolchains']) == sorted(candidates), result
        assert result['used_toolchains'] == [dict(user=u, toolchain=t) for u, t in used], result
        assert all((tools / encode(n)).exists() for n in candidates)
    out, err = check('mixed', [])
    assert not err and 'Known projects:\n' in out.decode()
    out, err = check('mixed', ['--delete'])
    assert not out
    assert all(not os.path.lexists(tools / encode(n)) for n in candidates)
    assert all((tools / encode(t) / 'payload').exists() for _, t in used)
    assert (tools / 'linked').is_symlink() and (tools / 'dangling').is_symlink()
    assert (custom / 'bin/lean').read_bytes() == b'external compiler'

    stable = prefix + '4.20.0'
    beta = prefix + '4.21.0-rc1'
    nightly = 'leanprover/lean4-nightly:nightly-2026-05-04'
    for channel, expected in [('stable', stable), ('beta', beta), ('nightly', nightly),
                              ('example/upstream:stable', stable)]:
        out, err = check('channels', ['--json'], environment={'ELAN_TOOLCHAIN': channel})
        report = json.loads(out)
        assert not err and report['used_toolchains'] == [
            dict(user='default toolchain', toolchain=stable),
            dict(user='ELAN_TOOLCHAIN', toolchain=expected)], (channel, report)
        assert expected not in report['unused_toolchains']
    for flags in (['-h'], ['--help'], ['--json', '--help']):
        assert b'Garbage-collect' in check('empty', flags)[0]
    for flags in (['--unknown'], ['unexpected'], ['--', '--json'], ['--delete', 'unexpected'],
                  ['--json', '--json'], ['--json', '--delete', '--delete']):
        assert b'USAGE:' in check('empty', flags, 1)[1]
    check('bad_install_name', ['--delete'], 1)
    failures = ('bad_registry', 'bad_settings', 'settings_dir', 'settings_fifo', 'settings_dangling')
    for scenario in failures:
        status, out, err, _ = invoke(manager, scenario, ['--delete'])
        assert status == 1 and not out and err
        assert all((tools / encode(n)).exists() for n in candidates)

    def project_lifecycle(exe):
        seed('empty')
        fresh = projects / 'fresh'
        fresh.mkdir(exist_ok=True)
        (fresh / 'lean-toolchain').write_text('4.19.0\n')
        active = tools / encode(prefix + '4.19.0')
        (active / 'bin').mkdir(parents=True)
        (active / 'bin/lean').write_text('compiler payload')
        unused = tools / encode(prefix + '4.15.0')
        unused.mkdir()
        cli_env = dict(env)
        del cli_env['ELAN_TOOLCHAIN']

        def command(*args):
            result = subprocess.run([exe, *args], cwd=fresh, env=cli_env, check=True,
                                    capture_output=True, timeout=10)
            return result.stdout, result.stderr

        selected = command('which', 'lean')
        assert (home / 'known-projects').read_text() == str(fresh)
        report = command('toolchain', 'gc', '--json')
        assert json.loads(report[0]) == dict(
            unused_toolchains=[prefix + '4.15.0'],
            used_toolchains=[dict(user=str(fresh), toolchain=prefix + '4.19.0')])
        deletion = command('toolchain', 'gc', '--delete')
        assert (active / 'bin/lean').is_file() and not unused.exists()
        return selected, report, deletion, tree(home)

    lifecycle = project_lifecycle(manager)
    if oracle:
        assert lifecycle == project_lifecycle(oracle)
    cases += 3
    print(f'elan gc passed {cases} command cases and {len(failures)} failure-preservation checks'
          + (' with official 4.2.4 comparisons' if oracle else ''))
