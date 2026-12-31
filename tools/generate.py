#!/usr/bin/env python3
"""시드 파일 생성기. 정확한 버전으로 lock 을 만든 뒤, 매니페스트만 범위(>=)로 바꾼다.
lock 은 낮은 버전 그대로라 'lock 을 읽었는가'가 결과 버전으로 드러난다. 사용: python3 tools/generate.py [폴더명]"""
import json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMON = {'requests': '2.19.1', 'typing_extensions': '4.12.2'}
DEV = {'Pygments': '2.7.3'}
PY = '>=3.9,<4.0'
V = {'poetry-classic': '0.4.4', 'poetry-pep621': '0.4.3', 'uv': '0.4.2', 'pdm': '0.4.1', 'pipenv': '0.4.0',
     'pip-requirements': '0.3.1', 'pip-include': '0.3.0', 'poetry-nolock': '0.2.4', 'pipenv-nolock': '0.2.3'}
LOCK = {'poetry-classic': 'poetry.lock', 'poetry-pep621': 'poetry.lock', 'uv': 'uv.lock', 'pdm': 'pdm.lock', 'pipenv': 'Pipfile.lock'}


def run(d, *c):
    env = dict(os.environ, PIPENV_IGNORE_VIRTUALENVS='1', PIPENV_VENV_IN_PROJECT='1', POETRY_VIRTUALENVS_CREATE='false', PDM_CHECK_UPDATE='0')
    env.pop('VIRTUAL_ENV', None)
    r = subprocess.run(c, cwd=d, env=env, capture_output=True, text=True, timeout=170)
    return r.returncode, (r.stdout + r.stderr)[-700:]


def manifest(n, op):
    deps = {'sqlparse': V[n], **COMMON}
    if n.startswith('poetry-classic') or n == 'poetry-nolock':
        q = lambda m: '\n'.join(f'{k} = "{op}{v}"' for k, v in m.items())
        return 'pyproject.toml', f'''[tool.poetry]
name = "qa-pkg-python-{n}"
version = "1.0.0"
description = "IVAS QA fixture"
authors = []
package-mode = false

[tool.poetry.dependencies]
python = "{PY}"
{q(deps)}

[tool.poetry.group.dev.dependencies]
{q(DEV)}
'''
    if n in ('poetry-pep621', 'uv', 'pdm'):
        a = lambda m: ''.join(f'    "{k}{op}{v}",\n' for k, v in m.items())
        t = {'poetry-pep621': '\n[tool.poetry]\npackage-mode = false\n', 'uv': '\n[tool.uv]\npackage = false\n', 'pdm': '\n[tool.pdm]\ndistribution = false\n'}[n]
        return 'pyproject.toml', f'''[project]
name = "qa-pkg-python-{n}"
version = "1.0.0"
description = "IVAS QA fixture"
requires-python = "{PY}"
dependencies = [
{a(deps)}]

[dependency-groups]
dev = [
{a(DEV)}]
{t}'''
    q = lambda m: '\n'.join(f'{k} = "{op}{v}"' for k, v in m.items())
    return 'Pipfile', f'''[[source]]
url = "https://pypi.org/simple"
verify_ssl = true
name = "pypi"

[packages]
{q(deps)}

[dev-packages]
{q(DEV)}
'''


def main():
    for n in V:
        if sys.argv[1:] and n not in sys.argv[1:]:
            continue
        d = ROOT / n
        d.mkdir(exist_ok=True)
        if n == 'pip-requirements':
            (d / 'requirements.txt').write_text(''.join(f'{k}=={v}\n' for k, v in {'sqlparse': V[n], **COMMON}.items())); print(n, 'ok'); continue
        if n == 'pip-include':
            (d / 'requirements.txt').write_text('-r base.txt\n-c constraints.txt\nsqlparse\n')
            (d / 'base.txt').write_text(''.join(f'{k}=={v}\n' for k, v in COMMON.items()))
            (d / 'constraints.txt').write_text(f'sqlparse=={V[n]}\n'); print(n, 'ok'); continue
        f, exact = manifest(n, '==')
        if n not in LOCK:
            (d / f).write_text(exact); print(n, 'no lock'); continue
        lock = d / LOCK[n]
        lock.unlink(missing_ok=True)
        (d / f).write_text(exact)
        gen = {'poetry.lock': ('poetry', 'lock'), 'uv.lock': ('uv', 'lock'), 'pdm.lock': ('uvx', 'pdm', 'lock'), 'Pipfile.lock': ('pipenv', 'lock')}[LOCK[n]]
        c, o = run(d, *gen)
        if c or not lock.exists():
            print(n, 'GENERATE FAILED', o); continue
        names = lambda s: sorted(re.findall(r'^name = "([^"]+)"\nversion = "([^"]+)"', s, re.M)) if n != 'pipenv' else sorted(
            (k, v['version']) for g in ('default', 'develop') for k, v in json.loads(s)[g].items())
        before = names(lock.read_text())
        (d / f).write_text(manifest(n, '>=')[1])
        if n == 'pipenv':
            h = subprocess.run([PIPENV_PY, '-c', 'from pipenv.project import Project;print(Project().calculate_pipfile_hash())'], cwd=d, capture_output=True, text=True)
            j = json.loads(lock.read_text()); j['_meta']['hash']['sha256'] = h.stdout.strip() or sys.exit(h.stderr); lock.write_text(json.dumps(j, indent=4) + '\n')
            c, o = run(d, 'pipenv', 'verify')
        else:
            c, o = run(d, *gen, *(('--update-reuse',) if n == 'pdm' else ()))
            c, o = (c, o) if c else run(d, *{'poetry.lock': ('poetry', 'check', '--lock'), 'uv.lock': ('uv', 'lock', '--check'), 'pdm.lock': ('uvx', 'pdm', 'lock', '--check')}[LOCK[n]])
        print(n, 'lock check', 'OK' if c == 0 else 'FAILED ' + o, '| 버전 유지', names(lock.read_text()) == before, before)


PIPENV_PY = subprocess.run("head -1 $(command -v pipenv) | sed 's/^#!//'", shell=True, capture_output=True, text=True).stdout.strip()
main()
