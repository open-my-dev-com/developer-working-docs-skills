# 기여 안내

<a href="CONTRIBUTING.md">English</a> · 한국어 · <a href="CONTRIBUTING.ja.md">日本語</a>

이 저장소의 스킬을 고치거나 추가하는 사람을 위한 문서입니다. 저장소 구조, 스킬 점검, 릴리스, 스킬 추가 절차를 담습니다.

## 저장소 구조

```text
.
├── skills/               스킬 원본. 스킬마다 폴더 하나
├── agents/               Claude Code용 검토 에이전트 (언어 검토, 구현 가능성 검토)
├── hooks/                훅 설정과 수정 후 검사 스크립트
├── evals/                스킬 점검 케이스
├── tools/                유지보수 스크립트 (라벨 검사와 번역 적용)
├── docs/images/          README에 쓰는 이미지와 생성 스크립트
└── .claude-plugin/, .codex-plugin/, .agents/plugins/, .antigravity-plugin/
                          도구별 플러그인 매니페스트
```

스킬 폴더 하나의 구성은 다음과 같습니다. 문서를 만들지 않는 스킬은 `labels/`와 `assets/`가 없습니다.

```text
skills/write-requirements-spec-html/
├── SKILL.md              절차와 규칙
├── scripts/              원본 JSON을 검사하고 HTML과 Markdown으로 렌더링
├── labels/               언어별 문구
├── references/           필요할 때만 읽는 참고 자료 (있는 경우)
└── assets/example/       예시 원본과 렌더링 결과
```

저장소 최상위가 모든 도구에서 `dev-docs` 플러그인이고, 각 도구는 `skills/`를 그 플러그인의 스킬로 읽습니다.

## 스킬 점검

`evals/`에는 `claude plugin eval`(Claude Code)용 케이스가 있습니다. 사용자가 입력할 만한 요청과 그 결과를 채점하는 기준으로 이루어지며, 근거가 없을 때 스킬이 지어내지 않는지와 요청이 담당 스킬에 도달하는지를 확인합니다. 스킬을 고친 뒤 실행합니다. 실행에는 본인의 모델 사용량이 쓰입니다.

```bash
claude plugin validate .                               # 플러그인 구조 검증
claude plugin eval .                                   # 모든 케이스
claude plugin eval . --case api-without-basis --runs 1 --ablation none
claude plugin eval . --tag writes --scaffold --allow-tools Write Edit Bash   # 문서를 실제로 쓰는 케이스
claude plugin eval . --tag fixture --scaffold --allow-tools Bash             # 준비된 파일에서 시작하는 케이스
python3 tools/labels.py check                          # 언어 파일의 빠진 문구와 자리표시자
python3 tools/escape_test.py
python3 tools/smoke.py                           # 원본에 넣은 악의적인 문자열이 HTML에서 마크업이 되지 않는지
python3 tools/descriptions.py                          # 스킬의 frontmatter (YAML로 읽히는지, 설명이 영어만으로 1024자 이내인지)
```

## 릴리스

변경은 `develop` 브랜치에 모았다가 한 버전으로 묶어 `main`에 올립니다. PR은 `develop`을 대상으로 열고, 그 변경으로 잘못될 수 있는 것과 확인한 것, 확인하지 못한 것을 짧게 적습니다. `CHANGELOG.md`와 업그레이드 안내에는 `## Next` 아래에 적습니다. `develop`에 병합해도 릴리스는 나가지 않습니다. `develop`을 `main`에 병합할 때 `## Next`에 버전 번호를 붙이고 매니페스트의 버전을 한 번 올리며, 그 병합이 릴리스입니다. 기다릴 수 없는 수리만 `main`에 바로 올립니다.

이미 설치한 사용자는 플러그인의 버전이 바뀌어야 새 내용을 받습니다. 사용자에게 전달할 변경을 `main`에 병합할 때는 버전을 함께 올립니다.

```bash
python3 tools/version.py            # 현재 버전. 세 매니페스트가 같은지 확인
python3 tools/version.py 0.3.0      # 세 매니페스트의 버전을 함께 변경
```

| 올리는 자리 | 경우 |
|---|---|
| 셋째 (0.2.0 → 0.2.1) | 오류 수정, 문구 수정. 만들어 둔 문서에 영향이 없습니다 |
| 둘째 (0.2.0 → 0.3.0) | 스킬 추가, 원본 형식에 항목 추가. 만들어 둔 문서는 그대로 렌더링됩니다 |
| 첫째 (0.x → 1.0.0) | 만들어 둔 문서의 원본을 고쳐야 하는 변경 |

버전마다 `skills/upgrade-dev-docs/references/upgrade-notes.md`에도 절을 씁니다. 이미 문서가 있는 프로젝트에서 그 버전 때문에 해야 할 일을 적습니다(없으면 "Nothing to do"). `upgrade.py look`가 그런 프로젝트의 에이전트에게 이 내용을 보여 주고, 절이 없으면 `tools/version.py`가 실패합니다.

바뀐 내용은 `CHANGELOG.md`에 버전별로 적고, 병합한 커밋에 `v0.3.0` 형식의 태그를 붙입니다.

## 스킬 추가

1. `skills/<스킬명>/SKILL.md`를 만듭니다. 폴더명과 `name` 값은 같게 하고, 소문자, 숫자, 하이픈만 씁니다.
2. 여러 도구에서 쓸 수 있게 합니다. frontmatter에는 표준 필드인 `name`과 `description`을 쓰고, 스킬 안의 파일은 스킬 폴더 기준 상대 경로로 가리키며, 특정 도구에만 있는 기능에 의존하지 않습니다.
3. 모든 README(`README.md`, `README.ko.md`, `README.ja.md`)의 스킬 표에 한 줄을 추가합니다.
4. 플러그인 설명에 반영해야 하면 도구별 매니페스트를 고칩니다.
5. 저장소 최상위에서 `claude plugin validate .`로 검증합니다.
6. [릴리스](#릴리스)의 기준에 따라 버전을 올리고 `CHANGELOG.md`에 적습니다.

## 기여한 내용의 라이선스

기여한 내용은 이 저장소의 라이선스인 Apache License 2.0으로 제공됩니다([LICENSE](LICENSE)).
