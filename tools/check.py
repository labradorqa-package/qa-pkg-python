"""스캔 결과를 expected.json 과 대조한다. 다른 점이 있으면 종료 코드 1.
사용: python3 tools/check.py <libraryOutput.json | *_scanOutput.zip> [--no-dev]
--no-dev: 개발용 의존성을 제외하고 스캔한 결과를 대조할 때"""
import json
import re
import sys
import zipfile
from pathlib import Path

NO_DEV = '--no-dev' in sys.argv
ROOT = Path(__file__).resolve().parent.parent
src = Path(sys.argv[1])
if src.suffix == '.zip':
    with zipfile.ZipFile(src) as z:
        out = json.loads(z.read(next(n for n in z.namelist() if n.endswith('libraryOutput.json'))))
else:
    out = json.loads(src.read_text())


def norm(name):
    """파이썬 이름은 대소문자와 - _ . 를 구분하지 않는다. Java 이름(group:artifact)은 그대로 둔다."""
    return name if ':' in name else re.sub(r'[-_.]+', '-', name).lower()


def full(d):
    return norm(f"{d['groupId']}:{d['artifactId']}" if d.get('groupId') else d['artifactId'])


expected = json.loads((ROOT / 'expected.json').read_text())['folders']
actual = {}
for f in out['dependencies']:
    if '/' not in f['file']:
        continue
    folder = actual.setdefault(f['file'].split('/')[0], {})
    for d in f['dependencies']:
        k = (full(d), d.get('version'))
        row = ('direct' if d['depth'] == 1 else 'transitive', 'dev' if d.get('scope') in ('dev', 'test') else 'prod')
        old = folder.get(k)
        # 여러 모듈 · 설정에서 나오면 직접, 운영용을 우선한다
        folder[k] = row if not old else ('direct' if 'direct' in (row[0], old[0]) else 'transitive', 'prod' if 'prod' in (row[1], old[1]) else 'dev')

bad = 0
for folder in sorted(set(expected) | set(actual)):
    spec = expected.get(folder, {})
    want = {norm(p['name']): p for p in spec.get('packages', []) if not (NO_DEV and p['scope'] == 'dev')}
    have = {k: v for k, v in actual.get(folder, {}).items() if k[0] not in spec.get('optional', [])}
    diffs, matched = [], set()
    for name, p in sorted(want.items()):
        hit = [k for k in have if k[0] == name and (p['version'] is None or k[1] == p['version'])]
        if not hit:
            diffs.append(f"빠짐 {name}@{p['version']}")
            continue
        matched.update(hit)
        for label, w, h in zip(('직접/하위', '개발용'), (p['relation'], p['scope']), have[hit[0]]):
            if w != h:
                diffs.append(f'{name} {label}: 정답 {w}, 결과 {h}')
    diffs += [f'더 나옴 {n}@{v}' for n, v in sorted(have.keys() - matched, key=str)]
    bad += len(diffs)
    print(f"{'일치' if not diffs else '다름'}  {folder}  (정답 {len(want)}개, 버전 일치 {len(matched)}개)")
    for d in diffs:
        print('      -', d)
sys.exit(1 if bad else 0)
