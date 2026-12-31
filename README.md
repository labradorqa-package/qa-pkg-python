# qa-pkg-python

Python 패키지 매니저별로 분석 결과가 맞는지 확인하는 시드입니다. 일부러 취약한 버전을 넣었으니 실제 서비스에 쓰지 마세요.

| 폴더 | 읽어야 하는 파일 | sqlparse 버전 |
| --- | --- | --- |
| poetry-classic | poetry.lock (`[tool.poetry]` 방식) | 0.4.4 |
| poetry-pep621 | poetry.lock (`[project]` 방식) | 0.4.3 |
| uv | uv.lock | 0.4.2 |
| pdm | pdm.lock | 0.4.1 |
| pipenv | Pipfile.lock | 0.4.0 |
| pip-requirements | requirements.txt | 0.3.1 |
| pip-include | requirements.txt 가 base.txt 와 constraints.txt 를 불러옴 | 0.3.0 |
| poetry-nolock | 잠금 파일 없음, 결과가 비어야 함 | - |
| pipenv-nolock | 잠금 파일 없음, 결과가 비어야 함 | - |

sqlparse 버전이 폴더마다 달라서 결과만 보고 어느 폴더에서 나왔는지 알 수 있습니다. 잠금 파일이 있는 폴더는 설정 파일에 `>=` 범위를, 잠금 파일에 낮은 버전을 적었습니다. 결과 버전이 표보다 높으면 잠금 파일을 읽지 않은 것입니다.

공통으로 requests 2.19.1(취약)과 그 하위 패키지 urllib3 1.23(취약), idna 2.7(취약), chardet 3.0.4, certifi 가 나오고, 이름에 밑줄이 있는 typing_extensions 4.12.2 도 나와야 합니다. 개발용 패키지는 Pygments 2.7.3(취약)이고 pip 폴더에는 없습니다.

전체 정답은 `expected.json` 에 있습니다. 취약 여부는 2026-12-31 OSV 조회 기준입니다.

    python3 tools/check.py <스캔 결과 zip 또는 libraryOutput.json> [--no-dev]
    python3 tools/generate.py [폴더명]
